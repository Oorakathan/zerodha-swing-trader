from __future__ import annotations
from src.alerts.telegram_commands import TelegramCommandListener, save_price_snapshot
import argparse
import logging
import time
from datetime import datetime
from logging.handlers import RotatingFileHandler
from zoneinfo import ZoneInfo
import signal

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from src.alerts.telegram_bot import TelegramAlertClient
from src.broker.kite_client import KitePortfolioClient
from src.config_loader import (
    PROJECT_ROOT,
    EnvSecrets,
    load_runtime_config,
    load_watchlist_file,
)
from src.core.signal_engine import apply_cooldown_and_log, evaluate_stock_decision
from src.db.database import DatabaseManager
from src.db.watchlist_sync import mark_bootstrapped, sync_watchlist
from src.fundamentals.bse_filings_client import fetch_bse_announcements
from src.fundamentals.screener_client import get_fundamentals
from src.llm.base import LLMRiskAssessment, build_risk_prompt
from src.llm.factory import create_llm_provider
from src.market.data_fetcher import fetch_ohlcv_bundle
from src.market.technical_engine import evaluate_technicals
from src.news.rss_aggregator import fetch_recent_news

IST = ZoneInfo("Asia/Kolkata")
logger = logging.getLogger("kiteswing")


def setup_logging(level_name: str) -> None:
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    level = getattr(logging, level_name.upper(), logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler = RotatingFileHandler(
        log_dir / "sentinel.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # Redact noisy HTTP logs containing tokens/keys (SEC-002)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("yfinance").setLevel(logging.WARNING)


def run_scan_cycle(mode: str = "intraday", dry_run_override: bool | None = None) -> None:
    start_ts = time.perf_counter()
    cfg = load_runtime_config()
    secrets = EnvSecrets()
    dry_run = cfg.app.dry_run if dry_run_override is None else dry_run_override

    db = DatabaseManager()
    kite_client = KitePortfolioClient(secrets)
    telegram = TelegramAlertClient(secrets, dry_run=dry_run)
    llm_provider = create_llm_provider(cfg.llm, secrets)

    logger.info("=== Starting KiteSwing Sentinel Cycle [mode=%s, dry_run=%s] ===", mode, dry_run)

    # 1. Reload dynamic watchlist.json & reconcile SQLite state
    watchlist_entries = load_watchlist_file()
    active_items = sync_watchlist(db, watchlist_entries)

    # 2. Sync Zerodha Kite holdings (or notify morning login link on pre_market)
    kite_ok, login_url = kite_client.sync_holdings_to_db(db)
    if not kite_ok and login_url and mode == "pre_market":
        telegram.send_text(
            f"🔑 <b>Zerodha Kite Daily Login Required</b>\n"
            f"Tap to refresh session before market open:\n{login_url}"
        )

    # Reload active items after Kite holdings update
    active_items = sync_watchlist(db, watchlist_entries)
    digest_lines: list[str] = []

    for item in active_items:
        try:
            is_bootstrap = not item.is_bootstrapped
            if is_bootstrap:
                logger.info("Bootstrapping newly added watchlist ticker: %s", item.symbol)

            # A. Deterministic Technical Analysis
            candles = fetch_ohlcv_bundle(item.symbol, is_bootstrapped=item.is_bootstrapped)
            if candles is None:
                logger.warning("Skipping %s this cycle: no OHLCV data.", item.symbol)
                continue

            tech = evaluate_technicals(
                symbol=item.symbol,
                daily_df=candles.daily,
                hourly_df=candles.hourly,
                cfg=cfg.strategy,
                is_held=item.is_held,
            )
            save_price_snapshot(db, tech)

            # B. Fundamentals & Official BSE Corporate Filings
            fund = get_fundamentals(
                db=db,
                symbol=item.symbol,
                sector=item.sector,
                force_refresh=(mode == "post_market" or is_bootstrap),
            )
            filings = fetch_bse_announcements(db=db, symbol=item.symbol, bse_code=item.bse_code)

            # C. Recent RSS News Aggregation
            news_items = fetch_recent_news(
                db=db,
                symbol=item.symbol,
                company_name=item.company_name,
                lookback_hours=168 if is_bootstrap else 72,
            )

            # D. LLM Risk Assessment (run on bootstrap, post_market, technical trigger, or new headlines/filings)
            has_fresh_catalysts = any(f.is_new for f in filings) or any(n.is_new for n in news_items)
            should_invoke_llm = (
                is_bootstrap
                or mode in ("pre_market", "post_market")
                or tech.setup_type != "NEUTRAL"
                or has_fresh_catalysts
            )

            if should_invoke_llm and (news_items or filings or fund.red_flags):
                fund_str = (
                    f"Health={fund.health_status}, PE={fund.pe_ratio}, ROCE={fund.roce}%, "
                    f"Debt/Eq={fund.debt_to_equity}, PromoterHold={fund.promoter_holding}%, "
                    f"Pledge={fund.promoter_pledge}%, Flags={fund.red_flags}"
                )
                filing_lines = [f"[{f.published_at}] ({f.category}) {f.title}" for f in filings[:5]]
                news_lines = [f"[{n.published_at}] ({n.source_name}) {n.title}" for n in news_items[:8]]
                prompt = build_risk_prompt(
                    symbol=item.symbol,
                    company_name=item.company_name,
                    fundamentals_summary=fund_str,
                    filings_lines=filing_lines,
                    news_lines=news_lines,
                )
                try:
                    time.sleep(1.5)  # Free-tier rate limit pacing
                    llm_risk = llm_provider.analyze_risk(prompt)
                except Exception as llm_exc:
                    logger.error("LLM failed for %s, degrading gracefully: %s", item.symbol, llm_exc)
                    llm_risk = LLMRiskAssessment(
                        sentiment_score=0.0,
                        risk_level="LOW",
                        red_flags=[],
                        catalysts=[],
                        verified_summary="[LLM Risk Unavailable] Evaluated via technical & fundamental rules.",
                    )
            else:
                # BR-006: No recent news/filings -> deterministic neutral risk without wasting LLM quota
                llm_risk = LLMRiskAssessment(
                    sentiment_score=0.0,
                    risk_level="LOW",
                    red_flags=[],
                    catalysts=[],
                    verified_summary="No new breaking news or exchange filings in current window.",
                )

            # E. Multi-Factor Fusion & Cooldown Alerting
            decision = evaluate_stock_decision(item, tech, fund, llm_risk)
            decision = apply_cooldown_and_log(db, decision, cfg.alerts)
            telegram.dispatch_decision(db, decision)

            if is_bootstrap:
                mark_bootstrapped(db, item.symbol)
                telegram.send_text(
                    f"✅ <b>Added {item.symbol} to Sentinel</b>\n"
                    f"LTP: ₹{tech.close_price:.2f} | Setup: {tech.setup_type} | "
                    f"Fundamentals: {fund.health_status} | Risk: {llm_risk.risk_level}"
                )

            holding_tag = ""
            if item.is_held and item.avg_buy_price > 0:
                pnl_pct = ((tech.close_price - item.avg_buy_price) / item.avg_buy_price) * 100.0
                holding_tag = f"  •  {item.held_qty} qty ({pnl_pct:+.1f}%)"

            digest_lines.append(
                f"<b>{item.symbol}</b> — ₹{tech.close_price:,.2f}  |  {decision.final_signal}\n"
                f"RSI {tech.rsi_14:.1f}  •  Risk {llm_risk.risk_level}{holding_tag}"
            )

        except Exception as ticker_exc:
            # FR-010: Per-ticker fault isolation
            logger.exception("Isolated failure processing ticker %s: %s", item.symbol, ticker_exc)

    if mode == "post_market" and digest_lines:
     today_str = datetime.now(IST).strftime("%d %b %Y")
     telegram.send_text(
         f"<b>📊 EOD Digest — {today_str}</b>\n\n" + "\n\n".join(digest_lines)
     )

    elapsed = time.perf_counter() - start_ts
    logger.info("=== Completed Cycle [mode=%s] in %.2fs ===", mode, elapsed)


def main() -> None:
    parser = argparse.ArgumentParser(description="KiteSwing Sentinel Monitoring Service")
    parser.add_argument("--once", action="store_true", help="Run a single scan cycle and exit")
    parser.add_argument(
        "--mode",
        choices=["pre_market", "intraday", "post_market"],
        default="intraday",
        help="Scan mode when running with --once",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print Telegram alerts instead of sending")
    parser.add_argument("--kite-token", type=str, help="Exchange Zerodha request_token and save daily session")
    args = parser.parse_args()

    cfg = load_runtime_config()
    setup_logging(cfg.app.log_level)
    secrets = EnvSecrets()

    if args.kite_token:
        kite = KitePortfolioClient(secrets)
        kite.exchange_request_token(args.kite_token)
        logger.info("Zerodha Kite access token saved successfully for today.")
        return

    dry_run_flag = True if args.dry_run else None

    if args.once:
        run_scan_cycle(mode=args.mode, dry_run_override=dry_run_flag)
        return

    # Continuous daemon mode (for Ubuntu systemd or all-day laptop run)
    scheduler = BlockingScheduler(timezone=IST)
    pre_h, pre_m = map(int, cfg.schedule.pre_market_time.split(":"))
    post_h, post_m = map(int, cfg.schedule.post_market_time.split(":"))

    scheduler.add_job(
        run_scan_cycle,
        CronTrigger(day_of_week="mon-fri", hour=pre_h, minute=pre_m, timezone=IST),
        kwargs={"mode": "pre_market", "dry_run_override": dry_run_flag},
        id="pre_market_sync",
    )
    scheduler.add_job(
        run_scan_cycle,
        CronTrigger(
            day_of_week="mon-fri",
            hour="9-15",
            minute=f"*/{cfg.schedule.intraday_interval_minutes}",
            timezone=IST,
        ),
        kwargs={"mode": "intraday", "dry_run_override": dry_run_flag},
        id="intraday_swing_scan",
    )
    scheduler.add_job(
        run_scan_cycle,
        CronTrigger(day_of_week="mon-fri", hour=post_h, minute=post_m, timezone=IST),
        kwargs={"mode": "post_market", "dry_run_override": dry_run_flag},
        id="post_market_digest",
    )


    cmd_listener = TelegramCommandListener(DatabaseManager(), secrets)
    cmd_listener.start()

    def _handle_stop(signum, frame):
        cmd_listener.stop()
        if scheduler.running:
            scheduler.shutdown(wait=False)
        raise SystemExit(0)

    signal.signal(signal.SIGINT, _handle_stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_stop)

    logger.info("KiteSwing Sentinel scheduler + Telegram bot started (IST). Press Ctrl+C to stop.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        cmd_listener.stop()
        logger.info("KiteSwing Sentinel stopped.")


if __name__ == "__main__":
    main()