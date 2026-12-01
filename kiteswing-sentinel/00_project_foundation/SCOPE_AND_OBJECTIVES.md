---
document_id: DOC-004
title: Scope and Objectives
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Scope and Objectives

## 1. Prioritized Scope (MoSCoW)

### Must Have (Release 1.0 — Core MVP)
- Dynamic `watchlist.json` reader with automatic bootstrap for newly added tickers and soft-disable for removed tickers.
- Deterministic technical engine (`yfinance` / `nsepython` + `pandas-ta`) calculating EMA, RSI, MACD, ADX, Volume Ratio, and ATR-based Stop-Loss / Target levels.
- Fundamental snapshot fetcher (Screener.in metrics + BSE/NSE corporate announcements).
- News aggregator (Google News RSS + Indian financial RSS feeds) with headline deduplication.
- Swappable `BaseLLMProvider` implementing Gemini API (`gemini-3.8-flash` primary, `gemini-3.5-flash-lite` fallback) with Pydantic structured output.
- Hard risk-override engine blocking Buy alerts when news/filing risk is `HIGH`.
- Telegram Bot alert delivery with cooldown deduplication and Kite login reminder.
- SQLite persistence (`watchlist_state`, `price_snapshots`, `fundamentals`, `news_items`, `signals_log`).

### Should Have (Release 1.1)
- Zerodha Kite Connect Personal API integration to automatically sync live holdings, average buy price, and unrealized P&L into alerts.
- Interactive Telegram commands (`/watchlist`, `/add TICKER`, `/remove TICKER`, `/status`, `/scan TICKER`) so watchlist edits can be done from phone without SSH.
- Local `OllamaProvider` adapter implementing `BaseLLMProvider` as an offline emergency fallback.

### Could Have (Future Enhancements)
- PDF text extraction (`pypdf`) for full quarterly earnings press releases and investor presentations attached to BSE filings.
- Weekly portfolio performance and signal accuracy report.

### Won't Have (Explicit Exclusions — Out of Scope)
- **No Intraday / Sub-15m Tick Streaming:** No paid ₹500/month Kite WebSocket subscription; no 1-minute scalping logic.
- **No Automated Live Order Execution:** The system will never call `kite.place_order()`. All trades are executed manually by the user in Zerodha Kite after reviewing the alert.
- **No Heavy Web Dashboard UI:** Telegram + clean structured logs + SQLite are sufficient; no React/Next.js frontend overhead.
- **No Paid Financial Data Subscriptions:** No Bloomberg, Trendlyne paid APIs, or paid news terminals.
