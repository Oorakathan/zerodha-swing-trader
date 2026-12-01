from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from src.config_loader import AlertsConfig
from src.core.signal_engine import apply_cooldown_and_log, evaluate_stock_decision
from src.db.database import DatabaseManager
from src.db.watchlist_sync import WatchlistRecord
from src.fundamentals.screener_client import FundamentalReport
from src.llm.base import LLMRiskAssessment
from src.market.technical_engine import TechnicalReport

IST = ZoneInfo("Asia/Kolkata")


def _sample_tech(setup: str = "BULLISH_ENTRY", price: float = 1500.0) -> TechnicalReport:
    return TechnicalReport(
        symbol="INFY",
        timestamp_ist=datetime.now(IST),
        close_price=price,
        ema_20=1480.0,
        ema_50=1440.0,
        ema_200=1390.0,
        rsi_14=52.0,
        macd=12.0,
        macd_signal=9.0,
        adx_14=28.0,
        atr_14=25.0,
        volume_ratio=1.5,
        setup_type=setup,  # type: ignore[arg-type]
        suggested_entry=price,
        stop_loss=price - 37.5,
        target_price=price + 75.0,
        rationale=["Uptrend intact"],
    )


def test_br001_high_risk_blocks_bullish_entry_and_alerts_if_held() -> None:
    unheld_item = WatchlistRecord(
        symbol="INFY", company_name="Infosys", bse_code="500209", sector="IT",
        active=True, is_bootstrapped=True, is_held=False, held_qty=0, avg_buy_price=0.0,
    )
    held_item = unheld_item.model_copy(update={"is_held": True, "held_qty": 10, "avg_buy_price": 1400.0})
    fund = FundamentalReport(symbol="INFY", health_status="STRONG")
    high_risk = LLMRiskAssessment(
        sentiment_score=-0.8,
        risk_level="HIGH",
        red_flags=["Regulatory investigation disclosed"],
        catalysts=[],
        verified_summary="Adverse regulatory filing.",
    )

    blocked = evaluate_stock_decision(unheld_item, _sample_tech("BULLISH_ENTRY"), fund, high_risk)
    assert blocked.final_signal == "NO_BUY_RISK_BLOCK"
    assert blocked.should_alert is False

    urgent = evaluate_stock_decision(held_item, _sample_tech("BULLISH_ENTRY"), fund, high_risk)
    assert urgent.final_signal == "HIGH_RISK_ALERT"
    assert urgent.should_alert is True
    assert urgent.pnl_pct == 7.14


def test_br007_cooldown_suppresses_duplicate_alerts(tmp_path: Path) -> None:
    db = DatabaseManager(db_path=tmp_path / "cooldown.db")
    item = WatchlistRecord(
        symbol="INFY", company_name="Infosys", bse_code="500209", sector="IT",
        active=True, is_bootstrapped=True, is_held=False, held_qty=0, avg_buy_price=0.0,
    )
    fund = FundamentalReport(symbol="INFY", health_status="STRONG")
    low_risk = LLMRiskAssessment(
        sentiment_score=0.5, risk_level="LOW", red_flags=[], catalysts=["Deal win"], verified_summary="Positive."
    )

    # First evaluation -> should alert, mark sent in DB
    d1 = apply_cooldown_and_log(db, evaluate_stock_decision(item, _sample_tech(price=1500.0), fund, low_risk), AlertsConfig())
    assert d1.should_alert is True
    with db.connect() as conn:
        conn.execute("UPDATE signals_log SET alert_sent = 1")

    # Second evaluation 30 mins later at 1505.0 (+0.33% move < 3%) -> suppressed
    d2 = apply_cooldown_and_log(db, evaluate_stock_decision(item, _sample_tech(price=1505.0), fund, low_risk), AlertsConfig())
    assert d2.should_alert is False
    assert d2.suppressed_reason is not None and "COOLDOWN_ACTIVE" in d2.suppressed_reason