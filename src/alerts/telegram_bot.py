from __future__ import annotations

import html
import logging
import time

import httpx

from src.config_loader import EnvSecrets
from src.core.signal_engine import EvaluatedDecision
from src.db.database import DatabaseManager

logger = logging.getLogger(__name__)

SIGNAL_BADGES = {
    "STRONG_BUY": "🟢 STRONG BUY",
    "BUY_WATCH": "🟡 BUY WATCH",
    "EXIT_WARNING": "🟠 EXIT WARNING",
    "HIGH_RISK_ALERT": "🔴 HIGH RISK",
    "NO_BUY_RISK_BLOCK": "⛔ BUY BLOCKED",
    "HOLD": "⚪ HOLD",
}


def format_decision_html(decision: EvaluatedDecision) -> str:
    badge = SIGNAL_BADGES.get(decision.final_signal, decision.final_signal)
    sym = html.escape(decision.symbol)
    comp = html.escape(decision.company_name)

    blocks: list[str] = [
        f"<b>{badge} — {sym}</b>\n<i>{comp}</i>",
        (
            f"<b>Price:</b> ₹{decision.close_price:,.2f}  |  <b>Tech:</b> {html.escape(decision.technical_setup)}\n"
            f"<b>Fund:</b> {html.escape(decision.fundamental_health)}  |  "
            f"<b>Risk:</b> {html.escape(decision.risk_level)} ({decision.sentiment_score:+.2f})"
        ),
    ]

    if decision.is_held:
        pnl_str = f" ({decision.pnl_pct:+.2f}%)" if decision.pnl_pct is not None else ""
        blocks.append(
            f"<b>Held:</b> {decision.held_qty} qty @ ₹{decision.avg_buy_price:,.2f}{pnl_str}"
        )

    if decision.stop_loss is not None and decision.target_price is not None:
        blocks.append(
            f"<b>Plan:</b> Entry ₹{decision.close_price:,.2f}\n"
            f"SL ₹{decision.stop_loss:,.2f}  |  Target ₹{decision.target_price:,.2f}"
        )

    summary = decision.llm_summary.strip()
    if len(summary) > 280:
        summary = summary[:277].rstrip() + "..."
    blocks.append(f"<b>Summary:</b>\n{html.escape(summary)}")

    # Keep max 2 concise unique reasons so cards stay compact
    seen: set[str] = set()
    clean_reasons: list[str] = []
    for r in decision.reasons:
        key = r.split(":", 1)[-1].strip().lower()
        if key not in seen:
            seen.add(key)
            clean_reasons.append(r)
        if len(clean_reasons) == 2:
            break

    if clean_reasons:
        lines = "\n".join(f"• {html.escape(r)}" for r in clean_reasons)
        blocks.append(f"<b>Key Factors:</b>\n{lines}")

    return "\n\n".join(blocks)


class TelegramAlertClient:
    def __init__(self, secrets: EnvSecrets, dry_run: bool = True) -> None:
        self.bot_token = secrets.telegram_bot_token.strip()
        self.chat_id = secrets.telegram_chat_id.strip()
        self.dry_run = dry_run

    def send_text(self, html_message: str) -> bool:
        if self.dry_run:
            logger.info("[DRY-RUN TELEGRAM MESSAGE]\n%s\n%s", "-" * 40, html_message)
            return True

        if not self.bot_token or not self.chat_id:
            logger.warning("Telegram credentials missing in .env; skipping send.")
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": html_message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }

        for attempt in range(1, 4):
            try:
                resp = httpx.post(url, json=payload, timeout=15.0)
                resp.raise_for_status()
                return True
            except Exception as exc:
                logger.warning("Telegram send failed (attempt %d/3): %s", attempt, exc)
                if attempt < 3:
                    time.sleep(3 * attempt)
        return False

    def dispatch_decision(self, db: DatabaseManager, decision: EvaluatedDecision) -> bool:
        if not decision.should_alert:
            return False
        msg = format_decision_html(decision)
        sent = self.send_text(msg)
        if sent:
            with db.connect() as conn:
                conn.execute(
                    """
                    UPDATE signals_log
                    SET alert_sent = 1
                    WHERE id = (
                        SELECT id FROM signals_log
                        WHERE symbol = ? AND final_signal = ?
                        ORDER BY created_at DESC LIMIT 1
                    )
                    """,
                    (decision.symbol, decision.final_signal),
                )
        return sent