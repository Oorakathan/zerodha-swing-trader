---
document_id: DOC-014
title: Technology Stack
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Technology Stack

| Layer | Technology | Version / Specification | Mandate | Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **Language** | Python | `3.11+` (compatible up to `3.13`) | Mandatory | Runs identically on Windows laptop and Ubuntu Server; best ecosystem for financial/TA libraries. |
| **Validation & Config** | `pydantic` + `pydantic-settings` + `PyYAML` | `v2.x` | Mandatory | Enforces strict data contracts between decoupled modules and validates LLM JSON outputs. |
| **Database** | SQLite (`sqlite3` stdlib) | SQLite `3.35+` (WAL mode) | Mandatory | Zero-setup single-file database; trivial to backup/copy from Windows laptop to Ubuntu Server. |
| **Market OHLCV** | `yfinance` (with `nsepython` backup) | Latest stable | Mandatory | Free NSE/BSE `1d` and `1h` historical candles without needing paid ₹500/mo Kite data subscription. |
| **Technical Math** | `pandas` + `numpy` + `pandas-ta` | `pandas >= 2.1` | Mandatory | Pure deterministic vectorized computation of EMA, RSI, MACD, ADX, and ATR. |
| **Web / RSS Scraping** | `httpx` + `beautifulsoup4` + `feedparser` | Latest stable | Mandatory | Async/timeout-safe HTTP client for Screener.in, BSE APIs, and Google News RSS. |
| **LLM SDK (Primary)** | `google-genai` | Latest official SDK | Approved Primary | Official Google GenAI SDK supporting `gemini-3.8-flash` and `gemini-3.5-flash-lite` free tier. |
| **LLM Fallback** | `Ollama` REST API (`httpx`) | Optional local fallback | Optional | Connects to local Ollama on Ubuntu `i7-4790` if cloud API is unreachable or quota-exhausted. |
| **Broker Portfolio** | `kiteconnect` | `v5.x` (Personal Free Tier) | Mandatory | Syncs Zerodha Demat holdings and average buy prices (`₹0/month`). |
| **Alerting** | `python-telegram-bot` (or `httpx` Bot API) | `v21+` | Mandatory | Lightweight, reliable push notifications and optional bot commands on mobile. |
| **Scheduling** | `APScheduler` + `systemd` | `APScheduler 3.10+` | Mandatory | In-process IST market-hour scheduling managed by `systemd` auto-restart on Ubuntu. |
| **Testing** | `pytest` + `pytest-mock` | `pytest 8.x` | Mandatory | Fast offline unit and fixture-based integration testing. |

## Prohibited Technologies
- **Heavy Web Frameworks / ORMs:** Do not introduce Django, Celery, Redis, Kafka, or Docker Compose overhead for a `< 10` stock single-user workload.
- **Unmaintained Legacy SDKs:** Do not use deprecated `google-generativeai` package; use the current `google-genai` SDK.
