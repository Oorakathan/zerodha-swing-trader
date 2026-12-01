---
document_id: DOC-010
title: Feature Specifications
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Feature Specifications

## FEAT-001: Dynamic Watchlist & Portfolio Sync
- **Objective:** Keep monitored tickers synchronized between `config/watchlist.json`, SQLite `watchlist_state`, and actual Zerodha Kite holdings.
- **Inputs:** `config/watchlist.json`, Zerodha Kite `/portfolio/holdings` response.
- **Processing:**
  1. Read `config/watchlist.json`. Validate ticker format (`^[A-Z0-9&-]+$`).
  2. Compare against `watchlist_state` table: mark missing tickers `is_active = 0`; insert new tickers with `is_bootstrapped = 0`.
  3. If Kite access token is valid for today, fetch holdings and update `held_qty`, `avg_buy_price`, and `is_held` flags for matching tickers (and optionally flag held stocks not yet in `watchlist.json`).
- **Outputs:** Active `list[WatchlistItem]` passed to the orchestrator.

## FEAT-002: Deterministic Technical Chart Scanner
- **Objective:** Compute swing/positional indicators and candidate technical signals without LLM involvement.
- **Inputs:** Ticker symbol (`<SYMBOL>.NS`), lookback period (`250d` for daily, `30d` for hourly).
- **Processing:**
  1. Download OHLCV dataframe via `yfinance` (with retry and sanity checks for zero/NaN volume or stale dates).
  2. Compute `EMA_20`, `EMA_50`, `EMA_200`, `RSI_14`, `MACD`, `MACD_SIGNAL`, `ADX_14`, `ATR_14`, and `VOL_SMA_20` using `pandas-ta`.
  3. Evaluate rules `BR-002`, `BR-003`, and `BR-004` to produce `TechnicalSignal` (`BULLISH_ENTRY`, `EXIT_WARNING`, `PROFIT_TAKE`, or `NEUTRAL`) with exact Entry, Stop-Loss, and Target prices.
- **Outputs:** `TechnicalReport` Pydantic object saved to `price_snapshots`.

## FEAT-003: Fundamental & Corporate Filing Extractor
- **Objective:** Maintain an up-to-date fundamental health profile and detect new exchange filings.
- **Inputs:** Ticker symbol, BSE Scrip Code (optional in `watchlist.json`), cached DB timestamp.
- **Processing:**
  1. Refresh Screener.in ratios once every 24 hours (or immediately on bootstrap): Market Cap, P/E, ROCE, ROE, Debt/Eq, 3-quarter Sales/Profit trend, Promoter Holding %, Promoter Pledge %.
  2. Poll BSE corporate announcements for the last 48 hours; hash announcement IDs to detect newly published filings.
  3. Apply rule `BR-005` to set `fundamental_health` (`STRONG`, `MODERATE`, `WEAK`).
- **Outputs:** `FundamentalReport` saved to `fundamentals` and `corporate_filings`.

## FEAT-004: News Aggregator & Swappable LLM Risk Engine
- **Objective:** Detect breaking catalysts or governance/financial risks from news and filings using a provider-agnostic LLM interface.
- **Inputs:** Company Name, Ticker, `FundamentalReport`, recent filings, and deduplicated RSS news items (`<= 72h`).
- **Processing:**
  1. Query Google News RSS (`"<Company Name>" stock India` and `<TICKER> NSE`) + ET/Mint market RSS.
  2. Deduplicate headlines using normalized token overlap (`>= 0.75` similarity skipped).
  3. Construct strict grounded prompt containing ONLY retrieved metrics, filings, and headlines.
  4. Call `llm_provider.analyze(prompt)` (e.g., `GeminiProvider` -> fallback `GeminiFlashLiteProvider` or `OllamaProvider`).
  5. Validate structured JSON output against `LLMRiskAssessment` schema (`sentiment_score`, `risk_level`, `red_flags`, `catalysts`, `summary`).
- **Outputs:** `LLMRiskAssessment` persisted to `news_analysis`.

## FEAT-005: Signal Fusion & Telegram Alert Dispatcher
- **Objective:** Merge technical, fundamental, and LLM risk outputs into a single final verdict and dispatch clean Telegram alerts.
- **Inputs:** `WatchlistItem`, `TechnicalReport`, `FundamentalReport`, `LLMRiskAssessment`.
- **Processing:**
  1. Apply `BR-001` (Hard Risk Override) and `BR-007` (Cooldown & Escalation check).
  2. If actionable (`STRONG_BUY`, `BUY_WATCH`, `EXIT_WARNING`, `HIGH_RISK_ALERT`) and not suppressed by cooldown, format Markdown alert card and send via Telegram Bot API.
  3. Log decision and payload to `signals_log`.
- **Outputs:** Telegram message delivery + audit log row.
