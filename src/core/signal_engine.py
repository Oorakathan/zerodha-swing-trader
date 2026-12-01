from __future__ import annotations

from datetime import datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from src.config_loader import AlertsConfig
from src.db.database import DatabaseManager
from src.db.watchlist_sync import WatchlistRecord
from src.fundamentals.screener_client import FundamentalReport
from src.llm.base import LLMRiskAssessment
from src.market.technical_engine import TechnicalReport

IST = ZoneInfo("Asia/Kolkata")

FinalSignal = Literal[
    "STRONG_BUY",
    "BUY_WATCH",
    "HOLD",
    "EXIT_WARNING",
    "HIGH_RISK_ALERT",
    "NO_BUY_RISK_BLOCK",
]


class EvaluatedDecision(BaseModel):
    symbol: str
    company_name: str
    final_signal: FinalSignal
    technical_setup: str
    fundamental_health: str
    risk_level: str
    sentiment_score: float
    close_price: float
    stop_loss: float | None
    target_price: float | None
    is_held: bool
    held_qty: int
    avg_buy_price: float
    pnl_pct: float | None
    reasons: list[str]
    llm_summary: str
    should_alert: bool
    suppressed_reason: str | None = None


def evaluate_stock_decision(
    item: WatchlistRecord,
    tech: TechnicalReport,
    fund: FundamentalReport,
    llm_risk: LLMRiskAssessment,
) -> EvaluatedDecision:
    """
    Deterministic multi-factor fusion enforcing BR-001..BR-009.
    LLM never overrides hard risk blocks or calculates price targets.
    """
    reasons: list[str] = list(tech.rationale)
    has_fundamental_red_flag = (fund.health_status == "WEAK") or bool(fund.red_flags)

    if fund.red_flags:
        reasons.extend([f"Fundamental Flag: {f}" for f in fund.red_flags])
    if llm_risk.red_flags:
        reasons.extend([f"News/Filing Flag: {f}" for f in llm_risk.red_flags])
    if llm_risk.catalysts:
        reasons.extend([f"Catalyst: {c}" for c in llm_risk.catalysts[:2]])

    pnl_pct: float | None = None
    if item.is_held and item.avg_buy_price > 0:
        pnl_pct = round(((tech.close_price - item.avg_buy_price) / item.avg_buy_price) * 100.0, 2)

    final_signal: FinalSignal = "HOLD"

    # BR-001: Hard Risk Override (Buy Blocker & Urgent Warning for Held Positions)
    if llm_risk.risk_level == "HIGH":
        if item.is_held:
            final_signal = "HIGH_RISK_ALERT"
            reasons.insert(0, "BR-001 HARD RISK ALERT: High news/filing risk detected on held stock.")
        elif tech.setup_type == "BULLISH_ENTRY":
            final_signal = "NO_BUY_RISK_BLOCK"
            reasons.insert(0, "BR-001 BUY BLOCKED: Bullish chart overridden by High news/filing risk.")
        else:
            final_signal = "HIGH_RISK_ALERT"
    elif has_fundamental_red_flag:
        if tech.setup_type == "BULLISH_ENTRY":
            final_signal = "NO_BUY_RISK_BLOCK"
            reasons.insert(0, "BR-001 BUY BLOCKED: Weak fundamental health overrides bullish setup.")
        else:
            final_signal = "HOLD"
    else:
        # Normal non-high-risk flow
        if tech.setup_type in ("EXIT_WARNING", "PROFIT_TAKE") and item.is_held:
            final_signal = "EXIT_WARNING"
        elif tech.setup_type == "BULLISH_ENTRY":
            if fund.health_status == "STRONG" and llm_risk.sentiment_score >= 0.1 and llm_risk.risk_level == "LOW":
                final_signal = "STRONG_BUY"
            else:
                final_signal = "BUY_WATCH"
        else:
            final_signal = "HOLD"

    actionable_signals = {"STRONG_BUY", "BUY_WATCH", "EXIT_WARNING", "HIGH_RISK_ALERT"}
    should_alert = final_signal in actionable_signals

    return EvaluatedDecision(
        symbol=item.symbol,
        company_name=item.company_name,
        final_signal=final_signal,
        technical_setup=tech.setup_type,
        fundamental_health=fund.health_status,
        risk_level=llm_risk.risk_level,
        sentiment_score=llm_risk.sentiment_score,
        close_price=tech.close_price,
        stop_loss=tech.stop_loss,
        target_price=tech.target_price,
        is_held=item.is_held,
        held_qty=item.held_qty,
        avg_buy_price=item.avg_buy_price,
        pnl_pct=pnl_pct,
        reasons=reasons,
        llm_summary=llm_risk.verified_summary,
        should_alert=should_alert,
    )


def apply_cooldown_and_log(
    db: DatabaseManager,
    decision: EvaluatedDecision,
    alerts_cfg: AlertsConfig,
) -> EvaluatedDecision:
    """
    Enforces BR-007 cooldown deduplication before dispatching Telegram alerts
    and writes an immutable audit row into signals_log (NFR-005).
    """
    now = datetime.now(IST)
    suppressed_reason: str | None = None
    should_send = decision.should_alert

    if should_send:
        cooldown_hours = (
            alerts_cfg.risk_cooldown_hours
            if decision.final_signal in ("HIGH_RISK_ALERT", "EXIT_WARNING")
            else alerts_cfg.buy_cooldown_hours
        )
        cutoff = now - timedelta(hours=cooldown_hours)

        with db.connect() as conn:
            last_sent = conn.execute(
                """
                SELECT close_price, created_at FROM signals_log
                WHERE symbol = ? AND final_signal = ? AND alert_sent = 1
                ORDER BY created_at DESC LIMIT 1
                """,
                (decision.symbol, decision.final_signal),
            ).fetchone()

        if last_sent:
            last_dt = datetime.fromisoformat(last_sent["created_at"])
            last_price = float(last_sent["close_price"])
            price_move_pct = (
                abs((decision.close_price - last_price) / last_price) * 100.0
                if last_price > 0
                else 0.0
            )
            if last_dt > cutoff and price_move_pct < alerts_cfg.price_move_retrigger_pct:
                should_send = False
                suppressed_reason = f"COOLDOWN_ACTIVE ({cooldown_hours}h, move {price_move_pct:.1f}%)"

    decision.should_alert = should_send
    decision.suppressed_reason = suppressed_reason

    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO signals_log (
                symbol, final_signal, technical_setup, fundamental_health,
                risk_level, sentiment_score, close_price, stop_loss, target_price,
                llm_summary, alert_sent, suppressed_reason, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (
                decision.symbol,
                decision.final_signal,
                decision.technical_setup,
                decision.fundamental_health,
                decision.risk_level,
                decision.sentiment_score,
                decision.close_price,
                decision.stop_loss,
                decision.target_price,
                decision.llm_summary,
                suppressed_reason,
                now.isoformat(),
            ),
        )

    return decision