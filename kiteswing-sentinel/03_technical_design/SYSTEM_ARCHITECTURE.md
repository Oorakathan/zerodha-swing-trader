---
document_id: DOC-013
title: System Architecture
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# System Architecture

## 1. Architectural Style
**Modular Monolith with Strict Interface Boundaries (Ports & Adapters pattern).**
Designed as a single lightweight Python process managed by `APScheduler` (and `systemd` on Ubuntu), where every domain capability is isolated into an independent package communicating strictly via typed Pydantic models and SQLite persistence.

## 2. Directory Structure
```text
kiteswing-sentinel/
├── 00_project_foundation/ ... 06_agent_context/   # Authoritative Project Docs
├── config/
│   ├── config.yaml                                # Non-secret runtime settings & LLM model IDs
│   └── watchlist.json                             # Dynamic user watchlist (<10 stocks)
├── data/
│   └── sentinel.db                                # SQLite database (WAL mode, gitignored)
├── src/
│   ├── main.py                                    # Entry point & APScheduler orchestrator
│   ├── config_loader.py                           # Pydantic settings + live watchlist.json reader
│   ├── db/
│   │   ├── database.py                            # SQLite connection manager & schema migrations
│   │   └── repository.py                          # CRUD operations for snapshots, news, alerts
│   ├── market/
│   │   ├── data_fetcher.py                        # yfinance / nsepython OHLCV fetcher
│   │   └── technical_engine.py                    # Deterministic pandas-ta indicators & setup rules
│   ├── fundamentals/
│   │   ├── screener_client.py                     # Screener.in ratio & quarterly table parser
│   │   └── bse_filings_client.py                  # BSE/NSE corporate announcements fetcher
│   ├── news/
│   │   └── rss_aggregator.py                      # Google News + financial RSS fetcher & deduplicator
│   ├── llm/
│   │   ├── base.py                                # Abstract BaseLLMProvider & Pydantic output schema
│   │   ├── gemini_provider.py                     # Google GenAI SDK adapter (primary + fallback)
│   │   ├── ollama_provider.py                     # Local Ollama HTTP adapter (offline fallback)
│   │   └── factory.py                             # Config-driven provider instantiator
│   ├── broker/
│   │   └── kite_client.py                         # Zerodha Kite Personal API holdings & token sync
│   ├── core/
│   │   └── signal_engine.py                       # Multi-factor fusion & BR-001..BR-009 gatekeeper
│   └── alerts/
│       └── telegram_bot.py                        # Telegram alert formatter, sender & cooldown guard
├── tests/                                         # Pytest unit & integration suite with fixtures
├── .env.example
├── requirements.txt
└── systemd/
    └── kiteswing-sentinel.service                 # Ubuntu Server systemd unit file
```

## 3. Data Flow & Trust Boundaries
1. **External Untrusted Inputs:** Market candles (`yfinance`), HTML/JSON (`Screener.in`, `BSE`), and RSS XML (`Google News`) are validated and sanitized into typed Pydantic DTOs before touching business logic or LLM prompts.
2. **Deterministic Core (`market/` + `core/signal_engine.py`):** Computes all mathematical indicators and enforces hard business rules (`BR-001` through `BR-009`).
3. **LLM Boundary (`llm/`):** Receives strictly bounded JSON context (`max 4,000 tokens` per ticker) and returns schema-validated `LLMRiskAssessment`. Wrapped with timeout (`20s`), retry (`2x`), and automatic fallback model routing.
4. **State & Alert Sink (`db/` + `alerts/`):** Persists every evaluation to SQLite and dispatches deduplicated alerts to the user's private Telegram chat.
