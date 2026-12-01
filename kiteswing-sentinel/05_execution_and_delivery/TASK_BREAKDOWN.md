---
document_id: DOC-024
title: Task Breakdown
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Task Breakdown

| Task ID | Task Description | Target Files | Dependencies | Priority | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **T-001** | Initialize Python package structure, `requirements.txt`, `.gitignore`, `.env.example`, and `config_loader.py` | `src/config_loader.py`, `requirements.txt` | None | Critical | pending |
| **T-002** | Implement SQLite WAL database manager, DDL migrations, and repository layer | `src/db/database.py`, `src/db/repository.py` | T-001 | Critical | pending |
| **T-003** | Implement dynamic `watchlist.json` reconciler (bootstrap detection & soft-disable) + unit tests | `src/db/watchlist_sync.py`, `tests/unit/test_watchlist_sync.py` | T-002 | Critical | pending |
| **T-004** | Implement OHLCV data fetcher (`yfinance` + retry/sanity checks) and deterministic `pandas-ta` technical engine | `src/market/data_fetcher.py`, `src/market/technical_engine.py`, `tests/unit/test_technical_engine.py` | T-001 | Critical | pending |
| **T-005** | Implement Screener.in fundamental scraper (with 24h cache) and BSE corporate announcements client | `src/fundamentals/screener_client.py`, `src/fundamentals/bse_filings_client.py` | T-002 | High | pending |
| **T-006** | Implement RSS news aggregator with headline similarity deduplication | `src/news/rss_aggregator.py` | T-002 | High | pending |
| **T-007** | Implement `BaseLLMProvider`, `GeminiProvider` (primary + fallback), `OllamaProvider`, and `factory.py` | `src/llm/base.py`, `src/llm/gemini_provider.py`, `src/llm/ollama_provider.py`, `src/llm/factory.py` | T-001 | Critical | pending |
| **T-008** | Implement multi-factor `signal_engine.py` enforcing `BR-001`..`BR-009` + comprehensive matrix unit tests | `src/core/signal_engine.py`, `tests/unit/test_signal_engine.py` | T-004, T-005, T-007 | Critical | pending |
| **T-009** | Implement Zerodha Kite Connect Personal portfolio sync and daily token session manager | `src/broker/kite_client.py` | T-002 | High | pending |
| **T-010** | Implement Telegram Bot alert formatter, Markdown escaper, and cooldown sender | `src/alerts/telegram_bot.py` | T-002 | High | pending |
| **T-011** | Implement `src/main.py` orchestrator (`APScheduler` + `--dry-run` + `--once` CLI flags) | `src/main.py` | T-003..T-010 | Critical | pending |
| **T-012** | Create Ubuntu `systemd` unit file and verify Laptop -> Ubuntu Server deployment checklist | `systemd/kiteswing-sentinel.service` | T-011 | High | pending |
