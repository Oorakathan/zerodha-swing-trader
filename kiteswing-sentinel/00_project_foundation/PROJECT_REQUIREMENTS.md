---
document_id: DOC-003
title: Project Requirements
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Project Requirements

## 1. Functional Requirements (FR)

| ID | Requirement | Priority | Verification Method | Status |
| :--- | :--- | :--- | :--- | :--- |
| FR-001 | **Dynamic Watchlist Management:** The system shall read active NSE/BSE symbols from `watchlist.json` at the start of every cycle. Adding a symbol shall trigger automatic historical indicator & fundamental bootstrapping; removing/deactivating a symbol shall stop future scans while preserving historical database records. | Critical | Integration test adding/removing a ticker between runs | approved |
| FR-002 | **Zerodha Portfolio Sync:** The system shall connect to Zerodha Kite Connect Personal API to fetch current equity holdings, quantities, and average buy prices to distinguish between held positions and prospective watchlist entries. | High | Mocked Kite API unit test + live token dry-run | approved |
| FR-003 | **Deterministic Technical Analysis Engine:** The system shall fetch `1d` and `1h` OHLCV data and compute `EMA(20, 50, 200)`, `RSI(14)`, `MACD(12,26,9)`, `ADX(14)`, `20-day Volume SMA`, and `ATR(14)` purely in Python without LLM involvement. | Critical | Unit tests comparing output against known OHLCV fixtures | approved |
| FR-004 | **Fundamental & Corporate Filing Ingestion:** The system shall fetch key financial metrics (P/E, ROCE, ROE, Debt-to-Equity, QoQ/YoY Sales & Profit growth, Promoter Holding & Pledge %) and recent BSE/NSE corporate announcements for each active stock. | High | Parser unit tests against saved HTML/JSON snapshots | approved |
| FR-005 | **News & Catalyst Aggregation:** The system shall fetch and deduplicate recent (`<= 72h`) company-specific news headlines and summaries using exact company name and ticker queries from RSS/official feeds. | High | Unit test verifying deduplication and timestamp filtering | approved |
| FR-006 | **Source-Grounded LLM Risk & Sentiment Analysis:** The system shall pass normalized financial metrics, filing excerpts, and deduplicated news items to a swappable `BaseLLMProvider` to output structured JSON (`sentiment_score`, `risk_level`, `catalysts`, `red_flags`, `verified_summary`). | Critical | Schema validation test (`Pydantic`) + citation check | approved |
| FR-007 | **Multi-Factor Signal & Risk Gatekeeper:** The system shall combine technical setup scores, fundamental health, and news risk into `STRONG_BUY`, `BUY_WATCH`, `HOLD`, `EXIT_WARNING`, or `HIGH_RISK_ALERT`, enforcing a hard rule that `HIGH` news/filing risk blocks any Buy alert. | Critical | Decision-matrix unit tests covering all combinations | approved |
| FR-008 | **Deduplicated Telegram Alert Delivery:** The system shall send formatted Markdown alerts via Telegram Bot API only when a new actionable state transition or cooldown expiration occurs, preventing duplicate alert spam. | High | State-machine test verifying suppression of identical alerts | approved |
| FR-009 | **Daily Morning & Post-Market Digests:** The system shall send a pre-market status/Kite-login check at 08:45 IST and a post-market portfolio + watchlist summary at 18:30 IST. | Medium | Scheduler verification test | approved |
| FR-010 | **Modular Fault Isolation:** Failure of any single module (e.g., LLM timeout, Screener scrape failure, or single-ticker data error) shall be logged and isolated so remaining tickers and deterministic technical alerts still execute. | Critical | Chaos/fault-injection unit tests | approved |

## 2. Non-Functional Requirements (NFR)

| ID | Category | Requirement | Target / Threshold | Status |
| :--- | :--- | :--- | :--- | :--- |
| NFR-001 | Resource Footprint | Memory and CPU usage on Ubuntu Server (`i7-4790`, `16GB RAM`) must remain lightweight alongside other background tasks. | Peak RAM `< 500 MB`; average CPU `< 10%` during scans | approved |
| NFR-002 | Portability | Codebase must execute identically on Windows 10/11 (dev) and Ubuntu Server 22.04/24.04 (prod) without OS-specific code branches. | 100% `pathlib` paths, UTF-8 encoding, `.env` config | approved |
| NFR-003 | Modularity | Swapping the LLM provider or model ID must require zero edits to domain, technical, scraper, or alerting modules. | Config-only change (`config.yaml` / `.env`) | approved |
| NFR-004 | Reliability | Database state, alert cooldowns, and fetched snapshots must survive process restarts or power loss cleanly. | SQLite WAL mode with atomic transactions | approved |
| NFR-005 | Auditability | Every generated alert must be traceable to exact indicator values, filing/news timestamps, and LLM JSON output stored in SQLite. | 100% of alerts persisted in `signals_log` table | approved |

## 3. Security & Regulatory Requirements (SEC / REG)

| ID | Requirement | Priority | Status |
| :--- | :--- | :--- | :--- |
| SEC-001 | API keys (`KITE_API_KEY`, `KITE_API_SECRET`, `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`) must be stored exclusively in `.env` (gitignored) and never logged or hardcoded. | Critical | approved |
| REG-001 | The service shall operate strictly as a **decision-support & alerting tool** (semi-automated). It shall **never** place autonomous live Buy/Sell orders on Zerodha Kite, avoiding SEBI retail automated order execution compliance issues. | Critical | approved |
