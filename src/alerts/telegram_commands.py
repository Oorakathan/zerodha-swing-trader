from __future__ import annotations

import html
import json
import logging
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from src.alerts.telegram_bot import TelegramAlertClient
from src.broker.kite_client import KitePortfolioClient
from src.config_loader import (
    PROJECT_ROOT,
    EnvSecrets,
    WatchlistEntry,
    load_runtime_config,
    load_watchlist_file,
)
from src.db.database import DatabaseManager
from src.db.watchlist_sync import mark_bootstrapped, sync_watchlist
from src.fundamentals.bse_filings_client import fetch_bse_announcements
from src.fundamentals.screener_client import get_fundamentals
from src.market.data_fetcher import fetch_ohlcv_bundle
from src.market.technical_engine import TechnicalReport, evaluate_technicals
from src.news.rss_aggregator import fetch_recent_news

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")


def save_price_snapshot(db: DatabaseManager, tech: TechnicalReport) -> None:
    """Persists latest technical snapshot so /stock reads fresh indicators from SQLite."""
    now_iso = datetime.now(IST).isoformat()
    with db.connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO price_snapshots (
                symbol, timeframe, candle_ts, close_price,
                ema_20, ema_50, ema_200, rsi_14, macd, macd_signal,
                adx_14, atr_14, volume_ratio, setup_type, created_at
            ) VALUES (?, '1d', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tech.symbol,
                tech.timestamp_ist.isoformat(),
                tech.close_price,
                tech.ema_20,
                tech.ema_50,
                tech.ema_200,
                tech.rsi_14,
                tech.macd,
                tech.macd_signal,
                tech.adx_14,
                tech.atr_14,
                tech.volume_ratio,
                tech.setup_type,
                now_iso,
            ),
        )


def _fmt_opt(val: float | None, suffix: str = "") -> str:
    return f"{val:.1f}{suffix}" if val is not None else "—"


class TelegramCommandHandler:
    """Zero-LLM command router backed strictly by SQLite & deterministic fetchers."""

    def __init__(
        self,
        db: DatabaseManager,
        secrets: EnvSecrets,
        watchlist_path: Path | None = None,
    ) -> None:
        self.db = db
        self.secrets = secrets
        self.watchlist_path = watchlist_path or (PROJECT_ROOT / "config" / "watchlist.json")
        self.started_at = datetime.now(IST)

    def handle_command(self, chat_id: str, text: str) -> str | None:
        # SEC-003: Ignore any unauthorized chat silently
        if str(chat_id).strip() != str(self.secrets.telegram_chat_id).strip():
            return None

        parts = text.strip().split()
        if not parts or not parts[0].startswith("/"):
            return None

        cmd = parts[0].split("@")[0].lower()
        args = parts[1:]

        handlers = {
            "/start": self._cmd_help,
            "/help": self._cmd_help,
            "/status": self._cmd_status,
            "/watchlist": self._cmd_watchlist,
            "/holdings": self._cmd_holdings,
            "/stock": self._cmd_stock,
            "/news": self._cmd_news,
            "/scan": self._cmd_scan,
            "/add": self._cmd_add,
            "/remove": self._cmd_remove,
            "/kite_login": self._cmd_kite_login,
            "/kite_token": self._cmd_kite_token,
        }
        fn = handlers.get(cmd)
        if not fn:
            return "Unknown command. Send /help to see available commands."
        try:
            return fn(args)
        except Exception as exc:
            logger.exception("Command %s failed: %s", cmd, exc)
            return f"⚠️ Command failed: <code>{html.escape(str(exc))}</code>"

    def _cmd_help(self, _args: list[str]) -> str:
        return (
            "<b>🧭 Sentinel Commands</b>\n"
            "<i>All commands use SQLite / live feeds (0 LLM calls)</i>\n\n"
            "<b>System &amp; Kite</b>\n"
            "/status — Service health, DB &amp; Kite state\n"
            "/kite_login — Get today's Zerodha login link\n"
            "/kite_token &lt;token&gt; — Save daily token &amp; sync\n\n"
            "<b>Portfolio &amp; Watchlist</b>\n"
            "/watchlist — Active stocks &amp; latest status\n"
            "/holdings — Zerodha CNC holdings &amp; P&amp;L\n"
            "/add &lt;SYM&gt; [BSE] [SECTOR] — Track stock\n"
            "/remove &lt;SYM&gt; — Stop tracking stock\n\n"
            "<b>Stock Inspection</b>\n"
            "/stock &lt;SYM&gt; — Indicators, ratios &amp; risk (DB)\n"
            "/news &lt;SYM&gt; — Latest 5 headlines &amp; filings (DB)\n"
            "/scan &lt;SYM&gt; — Fresh live check (no AI)"
        )

    def _cmd_status(self, _args: list[str]) -> str:
        cfg = load_runtime_config()
        uptime_mins = int((datetime.now(IST) - self.started_at).total_seconds() // 60)
        hours, mins = divmod(uptime_mins, 60)

        db_kb = self.db.db_path.stat().st_size / 1024.0 if self.db.db_path.exists() else 0.0
        with self.db.connect() as conn:
            active_cnt = conn.execute("SELECT COUNT(*) FROM watchlist_state WHERE active = 1").fetchone()[0]
            held_cnt = conn.execute("SELECT COUNT(*) FROM watchlist_state WHERE active = 1 AND is_held = 1").fetchone()[0]
            last_row = conn.execute("SELECT created_at FROM signals_log ORDER BY created_at DESC LIMIT 1").fetchone()

        last_scan = "Never"
        if last_row:
            dt = datetime.fromisoformat(last_row["created_at"])
            last_scan = dt.strftime("%d %b, %I:%M %p")

        kite = KitePortfolioClient(self.secrets)
        kite_ok, login_url = kite.sync_holdings_to_db(self.db)
        kite_line = "🟢 Active" if kite_ok else "🔴 Expired (send /kite_login)"

        msg = (
            "<b>⚙️ Sentinel Status</b>\n\n"
            f"<b>Uptime:</b> {hours}h {mins}m\n"
            f"<b>Last Scan:</b> {last_scan}\n"
            f"<b>Watchlist:</b> {active_cnt} active ({held_cnt} held)\n"
            f"<b>Database:</b> {db_kb:.1f} KB\n\n"
            f"<b>LLM Config:</b> {html.escape(cfg.llm.provider)} / {html.escape(cfg.llm.primary_model)}\n"
            f"<b>Kite Session:</b> {kite_line}"
        )
        if not kite_ok and login_url:
            msg += f"\n\n<a href=\"{html.escape(login_url)}\">Tap here to refresh Kite login</a>"
        return msg

    def _cmd_watchlist(self, _args: list[str]) -> str:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT w.symbol, w.is_held, w.held_qty, w.avg_buy_price,
                       (SELECT close_price FROM signals_log s WHERE s.symbol = w.symbol ORDER BY created_at DESC LIMIT 1) AS ltp,
                       (SELECT final_signal FROM signals_log s WHERE s.symbol = w.symbol ORDER BY created_at DESC LIMIT 1) AS sig,
                       (SELECT risk_level FROM signals_log s WHERE s.symbol = w.symbol ORDER BY created_at DESC LIMIT 1) AS risk,
                       (SELECT rsi_14 FROM price_snapshots p WHERE p.symbol = w.symbol ORDER BY created_at DESC LIMIT 1) AS rsi
                FROM watchlist_state w
                WHERE w.active = 1
                ORDER BY w.symbol ASC
                """
            ).fetchall()

        if not rows:
            return "Watchlist is empty. Use <code>/add SYMBOL</code> to add a stock."

        blocks = ["<b>📋 Active Watchlist</b>"]
        for r in rows:
            sym = html.escape(r["symbol"])
            ltp = f"₹{r['ltp']:,.2f}" if r["ltp"] is not None else "—"
            sig = html.escape(r["sig"] or "NEW")
            risk = html.escape(r["risk"] or "—")
            rsi = _fmt_opt(r["rsi"])
            held_tag = ""
            if r["is_held"] and r["ltp"] and r["avg_buy_price"] > 0:
                pnl = ((r["ltp"] - r["avg_buy_price"]) / r["avg_buy_price"]) * 100.0
                held_tag = f"  •  {r['held_qty']} qty ({pnl:+.1f}%)"

            blocks.append(f"<b>{sym}</b> — {ltp}  |  {sig}\nRSI {rsi}  •  Risk {risk}{held_tag}")

        return "\n\n".join(blocks)

    def _cmd_holdings(self, _args: list[str]) -> str:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT w.symbol, w.held_qty, w.avg_buy_price,
                       (SELECT close_price FROM signals_log s WHERE s.symbol = w.symbol ORDER BY created_at DESC LIMIT 1) AS ltp
                FROM watchlist_state w
                WHERE w.is_held = 1 AND w.held_qty > 0
                ORDER BY w.symbol ASC
                """
            ).fetchall()

        if not rows:
            return "No Zerodha CNC holdings synced. Run /kite_token if today's session expired."

        blocks = ["<b>💼 Zerodha CNC Holdings</b>"]
        for r in rows:
            sym = html.escape(r["symbol"])
            qty = int(r["held_qty"])
            avg = float(r["avg_buy_price"])
            ltp = float(r["ltp"]) if r["ltp"] is not None else avg
            pnl_inr = (ltp - avg) * qty
            pnl_pct = ((ltp - avg) / avg) * 100.0 if avg > 0 else 0.0
            blocks.append(
                f"<b>{sym}</b> — {qty} qty\n"
                f"Avg ₹{avg:,.2f}  →  LTP ₹{ltp:,.2f}\n"
                f"P&amp;L: <b>₹{pnl_inr:+,.2f} ({pnl_pct:+.2f}%)</b>"
            )
        return "\n\n".join(blocks)

    def _cmd_stock(self, args: list[str]) -> str:
        if not args:
            return "Usage: <code>/stock SYMBOL</code> (e.g. <code>/stock BEL</code>)"
        sym = args[0].strip().upper()

        with self.db.connect() as conn:
            w = conn.execute("SELECT * FROM watchlist_state WHERE symbol = ?", (sym,)).fetchone()
            snap = conn.execute(
                "SELECT * FROM price_snapshots WHERE symbol = ? ORDER BY created_at DESC LIMIT 1", (sym,)
            ).fetchone()
            fund = conn.execute("SELECT * FROM fundamentals WHERE symbol = ?", (sym,)).fetchone()
            sig = conn.execute(
                "SELECT * FROM signals_log WHERE symbol = ? ORDER BY created_at DESC LIMIT 1", (sym,)
            ).fetchone()

        if not w and not sig:
            return f"No database record for <b>{html.escape(sym)}</b>. Try <code>/scan {html.escape(sym)}</code>."

        comp = html.escape(w["company_name"]) if w else sym
        ltp = snap["close_price"] if snap else (sig["close_price"] if sig else None)
        ltp_str = f"₹{ltp:,.2f}" if ltp is not None else "—"

        blocks = [f"<b>🔎 {html.escape(sym)}</b> — {ltp_str}\n<i>{comp}</i>"]

        if w and w["is_held"] and w["held_qty"] > 0:
            avg = float(w["avg_buy_price"])
            pnl = f" ({((ltp - avg) / avg) * 100.0:+.2f}%)" if (ltp and avg > 0) else ""
            blocks.append(f"<b>Held:</b> {w['held_qty']} qty @ ₹{avg:,.2f}{pnl}")

        if snap:
            blocks.append(
                "<b>Technicals (DB)</b>\n"
                f"Setup: {html.escape(snap['setup_type'])}  |  Vol: {_fmt_opt(snap['volume_ratio'], 'x')}\n"
                f"EMA 20/50: {_fmt_opt(snap['ema_20'])} / {_fmt_opt(snap['ema_50'])}\n"
                f"RSI: {_fmt_opt(snap['rsi_14'])}  |  ADX: {_fmt_opt(snap['adx_14'])}  |  ATR: {_fmt_opt(snap['atr_14'])}"
            )

        if fund:
            blocks.append(
                f"<b>Fundamentals ({html.escape(fund['health_status'])})</b>\n"
                f"P/E: {_fmt_opt(fund['pe_ratio'])}  |  ROCE: {_fmt_opt(fund['roce'], '%')}\n"
                f"Debt/Eq: {_fmt_opt(fund['debt_to_equity'])}  |  Pledge: {_fmt_opt(fund['promoter_pledge'], '%')}"
            )

        if sig:
            summary = str(sig["llm_summary"]).strip()
            if len(summary) > 220:
                summary = summary[:217].rstrip() + "..."
            blocks.append(
                f"<b>Last Stored Risk ({html.escape(sig['risk_level'])}, {sig['sentiment_score']:+.2f})</b>\n"
                f"{html.escape(summary)}"
            )

        return "\n\n".join(blocks)

    def _cmd_news(self, args: list[str]) -> str:
        if not args:
            return "Usage: <code>/news SYMBOL</code>"
        sym = args[0].strip().upper()
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT source_name, title, url, published_at
                FROM news_and_filings
                WHERE symbol = ?
                ORDER BY published_at DESC LIMIT 5
                """,
                (sym,),
            ).fetchall()

        if not rows:
            return f"No stored news or BSE filings for <b>{html.escape(sym)}</b> yet."

        blocks = [f"<b>📰 Latest News &amp; Filings — {html.escape(sym)}</b>"]
        for r in rows:
            title = str(r["title"]).strip()
            if len(title) > 95:
                title = title[:92].rstrip() + "..."
            src = html.escape(str(r["source_name"]))
            date_tag = str(r["published_at"])[:10]
            if r["url"]:
                line = f"<a href=\"{html.escape(r['url'])}\">{html.escape(title)}</a>"
            else:
                line = html.escape(title)
            blocks.append(f"• {line}\n<i>{src}  •  {date_tag}</i>")

        return "\n\n".join(blocks)

    def _cmd_scan(self, args: list[str]) -> str:
        if not args:
            return "Usage: <code>/scan SYMBOL</code>"
        sym = re.sub(r"[^A-Z0-9&-]", "", args[0].strip().upper())
        cfg = load_runtime_config()

        with self.db.connect() as conn:
            w = conn.execute("SELECT * FROM watchlist_state WHERE symbol = ?", (sym,)).fetchone()

        comp_name = w["company_name"] if w else sym
        sector = w["sector"] if w else None
        bse_code = w["bse_code"] if w else None
        is_held = bool(w["is_held"]) if w else False

        candles = fetch_ohlcv_bundle(sym, is_bootstrapped=True)
        if candles is None:
            return f"⚠️ Could not fetch NSE OHLCV candles for <b>{html.escape(sym)}</b>."

        tech = evaluate_technicals(sym, candles.daily, candles.hourly, cfg.strategy, is_held=is_held)
        save_price_snapshot(self.db, tech)
        fund = get_fundamentals(self.db, sym, sector=sector, force_refresh=False)
        news = fetch_recent_news(self.db, sym, comp_name, lookback_hours=72, max_items=5)
        filings = fetch_bse_announcements(self.db, sym, bse_code)

        blocks = [
            f"<b>⚡ Live Scan — {html.escape(sym)}</b>\n<i>Zero-LLM deterministic check</i>",
            (
                f"<b>LTP:</b> ₹{tech.close_price:,.2f}  |  <b>Setup:</b> {html.escape(tech.setup_type)}\n"
                f"EMA 20/50: {tech.ema_20:.1f} / {tech.ema_50:.1f}\n"
                f"RSI: {tech.rsi_14:.1f}  |  ADX: {tech.adx_14:.1f}  |  Vol: {tech.volume_ratio:.2f}x"
            ),
            (
                f"<b>Fundamentals:</b> {html.escape(fund.health_status)}\n"
                f"P/E: {_fmt_opt(fund.pe_ratio)}  |  ROCE: {_fmt_opt(fund.roce, '%')}  |  Debt/Eq: {_fmt_opt(fund.debt_to_equity)}"
            ),
            f"<b>Fresh Items:</b> {len(news)} news, {len(filings)} BSE filings saved (use <code>/news {html.escape(sym)}</code>)",
        ]
        if tech.stop_loss and tech.target_price:
            blocks.insert(
                2,
                f"<b>Swing Levels:</b> SL ₹{tech.stop_loss:,.2f}  |  Target ₹{tech.target_price:,.2f}",
            )
        return "\n\n".join(blocks)

    def _cmd_add(self, args: list[str]) -> str:
        if not args:
            return "Usage: <code>/add SYMBOL [BSE_CODE] [SECTOR]</code>"
        sym = args[0].strip().upper()
        bse_code = args[1].strip() if len(args) >= 2 and args[1].isdigit() else None
        sector = args[2].strip() if len(args) >= 3 else (args[1].strip() if len(args) == 2 and not bse_code else None)

        entries = load_watchlist_file(self.watchlist_path)
        updated = False
        for e in entries:
            if e.symbol == sym:
                e.active = True
                if bse_code:
                    e.bse_code = bse_code
                if sector:
                    e.sector = sector
                updated = True
                break
        if not updated:
            entries.append(WatchlistEntry(symbol=sym, company_name=sym, bse_code=bse_code, sector=sector, active=True))

        self.watchlist_path.write_text(
            json.dumps({"watchlist": [e.model_dump() for e in entries]}, indent=2),
            encoding="utf-8",
        )
        sync_watchlist(self.db, entries)
        mark_bootstrapped(self.db, sym)
        return f"✅ Added <b>{html.escape(sym)}</b> to watchlist.\n\n" + self._cmd_scan([sym])

    def _cmd_remove(self, args: list[str]) -> str:
        if not args:
            return "Usage: <code>/remove SYMBOL</code>"
        sym = args[0].strip().upper()
        entries = load_watchlist_file(self.watchlist_path)
        found = False
        for e in entries:
            if e.symbol == sym:
                e.active = False
                found = True
        if not found:
            return f"<b>{html.escape(sym)}</b> is not in your watchlist."

        self.watchlist_path.write_text(
            json.dumps({"watchlist": [e.model_dump() for e in entries]}, indent=2),
            encoding="utf-8",
        )
        sync_watchlist(self.db, entries)
        return f"🗑️ Disabled <b>{html.escape(sym)}</b>.\nHistorical logs remain preserved in SQLite."

    def _cmd_kite_login(self, _args: list[str]) -> str:
        kite = KitePortfolioClient(self.secrets)
        url = kite.get_login_url()
        if not url:
            return "⚠️ <code>KITE_API_KEY</code> is not set in <code>.env</code>."
        return (
            "<b>🔑 Zerodha Kite Login</b>\n\n"
            f"<a href=\"{html.escape(url)}\">Tap here to log in</a>\n\n"
            "After login, copy <code>request_token</code> from the address bar and send:\n"
            "<code>/kite_token YOUR_TOKEN</code>"
        )

    def _cmd_kite_token(self, args: list[str]) -> str:
        if not args:
            return "Usage: <code>/kite_token YOUR_REQUEST_TOKEN</code>"
        kite = KitePortfolioClient(self.secrets)
        kite.exchange_request_token(args[0].strip())
        ok, _ = kite.sync_holdings_to_db(self.db)
        if ok:
            return "✅ <b>Kite session saved &amp; holdings synced.</b>\nSend /holdings to view your CNC positions."
        return "⚠️ Token saved, but holdings sync returned an error. Check logs."

class TelegramCommandListener:
    """Runs Telegram Bot API getUpdates long-polling in a background daemon thread."""

    def __init__(self, db: DatabaseManager, secrets: EnvSecrets) -> None:
        self.secrets = secrets
        self.handler = TelegramCommandHandler(db, secrets)
        self.sender = TelegramAlertClient(secrets, dry_run=False)
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def _register_commands(self, token: str) -> None:
        commands = [
            {"command": "status", "description": "Service health, DB & Kite state"},
            {"command": "watchlist", "description": "Active stocks, LTP, RSI & status"},
            {"command": "holdings", "description": "Zerodha CNC holdings & P&L"},
            {"command": "stock", "description": "Indicators, ratios & risk (DB)"},
            {"command": "news", "description": "Latest 5 news & BSE filings (DB)"},
            {"command": "scan", "description": "Fresh live check (0 LLM calls)"},
            {"command": "add", "description": "Add stock to watchlist"},
            {"command": "remove", "description": "Disable stock in watchlist"},
            {"command": "kite_login", "description": "Get today's Kite login link"},
            {"command": "kite_token", "description": "Save daily Kite token & sync"},
            {"command": "help", "description": "Show all available commands"},
        ]
        try:
            resp = httpx.post(
                f"https://api.telegram.org/bot{token}/setMyCommands",
                json={"commands": commands},
                timeout=10.0,
            )
            resp.raise_for_status()
        except Exception as exc:
            logger.warning("Failed registering Telegram command menu: %s", exc)

    def start(self) -> None:
        token = self.secrets.telegram_bot_token.strip()
        chat_id = self.secrets.telegram_chat_id.strip()
        if not token or not chat_id:
            logger.warning("Telegram credentials missing; command listener disabled.")
            return

        self._register_commands(token)
        self._thread = threading.Thread(target=self._poll_loop, name="telegram-cmd-poller", daemon=True)
        self._thread.start()
        logger.info("Telegram zero-LLM command listener started (long-polling).")

    def stop(self) -> None:
        self._stop_event.set()

    def _poll_loop(self) -> None:
        token = self.secrets.telegram_bot_token.strip()
        base_url = f"https://api.telegram.org/bot{token}"
        offset = 0

        with httpx.Client(timeout=httpx.Timeout(30.0, connect=5.0)) as client:
            try:
                client.post(f"{base_url}/deleteWebhook")
            except Exception as exc:
                logger.warning("deleteWebhook failed: %s", exc)

            logger.info("Telegram polling loop active (authorized chat_id=%s).", self.secrets.telegram_chat_id)

            while not self._stop_event.is_set():
                try:
                    resp = client.get(
                        f"{base_url}/getUpdates",
                        params={"timeout": 20, "offset": offset},
                    )
                    resp.raise_for_status()
                    updates = resp.json().get("result", [])
                    for upd in updates:
                        offset = int(upd["update_id"]) + 1
                        msg = upd.get("message") or upd.get("channel_post") or {}
                        text = msg.get("text")
                        chat_id = str((msg.get("chat") or {}).get("id", ""))
                        if not text:
                            continue
                        logger.info("Telegram cmd received from chat_id=%s: %s", chat_id, text)
                        if chat_id.strip() != str(self.secrets.telegram_chat_id).strip():
                            logger.warning(
                                "Ignored command from unauthorized chat_id=%s (expected %s)",
                                chat_id,
                                self.secrets.telegram_chat_id,
                            )
                            continue
                        reply = self.handler.handle_command(chat_id, text)
                        if reply:
                            self.sender.send_text(reply)
                except Exception as exc:
                    if self._stop_event.is_set():
                        break
                    logger.warning("Telegram poll hiccup: %s", exc)
                    time.sleep(3.0)