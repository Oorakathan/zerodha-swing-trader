---
document_id: DOC-011
title: Workflows and Processes
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Workflows and Processes

## WF-001: Pre-Market Sync & Session Check (08:45 IST, Mon–Fri)
1. **Trigger:** Cron / `systemd` timer at `08:45 IST` on trading days.
2. **Steps:**
   - Sync `config/watchlist.json` with SQLite `watchlist_state`.
   - Test Zerodha Kite access token via `kite.profile()`.
   - **Decision:** If token is expired/invalid, send Telegram message with the Kite login URL (`kite.login_url()`) so the user can refresh it in 10 seconds before market open; continue running market/news checks even if Kite is unauthenticated.
   - Sync Kite holdings (`kite.holdings()`) if authenticated.
   - Run overnight BSE filing + news scan for all active tickers; emit `HIGH_RISK_ALERT` immediately if overnight risk is detected.

## WF-002: Market-Hours Swing Scan (Every 30 mins, 09:30 – 15:30 IST)
1. **Trigger:** Scheduler interval (`30 minutes`) during market hours.
2. **Steps:**
   - Reload `config/watchlist.json` (picks up any mid-day watchlist additions/removals immediately).
   - For each active ticker (wrapped in isolated `try/except`):
     - If `is_bootstrapped == False`, run **WF-004 (Ticker Bootstrap)** first.
     - Fetch latest `1h` and `1d` candles and compute deterministic technical indicators (`FEAT-002`).
     - Fetch latest RSS news (`<= 24h`) and BSE announcements (`FEAT-004`).
     - Invoke LLM Risk Assessment ONLY if: (a) technical setup is `BULLISH_ENTRY` or `EXIT_WARNING`, OR (b) new unseen headlines/filings arrived since last check (conserves API quota).
     - Run Signal Fusion (`FEAT-005`) and send Telegram alert if cooldown rules pass.

## WF-003: Post-Market Deep Fundamental & EOD Review (18:30 IST, Mon–Fri)
1. **Trigger:** Scheduler at `18:30 IST`.
2. **Steps:**
   - Fetch finalized End-of-Day (`1d`) candles for all active tickers.
   - Refresh Screener.in financial ratios and full-day BSE filings (`FEAT-003`).
   - Run full LLM risk & fundamental cross-check across all active watchlist stocks.
   - Send concise **Daily Watchlist & Portfolio Digest** to Telegram summarizing EOD status, any emerging swing setups for tomorrow, and active risk flags.

## WF-004: Dynamic Watchlist Addition Bootstrap
1. **Trigger:** Ticker found in `watchlist.json` with `active = true` that is missing or marked `is_bootstrapped = false` in SQLite.
2. **Steps:**
   - Fetch `250d` daily OHLCV and `30d` hourly OHLCV candles.
   - Fetch full Screener.in fundamental ratios and last 14 days of BSE announcements.
   - Fetch last 7 days of Google News RSS headlines and generate baseline `LLMRiskAssessment`.
   - Mark `is_bootstrapped = true` in `watchlist_state` and send a Telegram confirmation card: `"Added <TICKER> to Sentinel — Baseline Health & Setup Summary"`.
