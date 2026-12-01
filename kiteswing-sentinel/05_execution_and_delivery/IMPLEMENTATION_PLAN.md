---
document_id: DOC-023
title: Implementation Plan
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Implementation Plan

## Phase 1: Skeleton, Config & Persistence (Windows Laptop)
- **Goal:** Establish project directory structure, Pydantic configuration loader, dynamic `watchlist.json` sync, and SQLite WAL database schema.
- **Exit Gate:** `pytest tests/unit/test_watchlist_sync.py` passes; SQLite tables initialize cleanly.

## Phase 2: Deterministic Market & Fundamental Engines (Windows Laptop)
- **Goal:** Implement `yfinance` OHLCV fetcher, `pandas-ta` swing indicator calculator (`BR-002`, `BR-003`, `BR-004`), Screener.in parser, and BSE corporate announcements client.
- **Exit Gate:** Deterministic unit tests pass against offline CSV/HTML fixtures; live dry-run prints accurate indicators for 3 sample NSE stocks.

## Phase 3: News Aggregator & Swappable LLM Provider (Windows Laptop)
- **Goal:** Implement RSS news fetcher/deduplicator, abstract `BaseLLMProvider`, `GeminiProvider` (with fallback model support), and `OllamaProvider`.
- **Exit Gate:** Schema-validated `LLMRiskAssessment` JSON returned reliably; swapping model ID in `config.yaml` works seamlessly.

## Phase 4: Signal Fusion, Kite Sync & Telegram Alerting (Windows Laptop)
- **Goal:** Implement `signal_engine.py` (`BR-001` risk gatekeeper + `BR-007` cooldowns), `kite_client.py` portfolio sync, `telegram_bot.py`, and `APScheduler` orchestrator.
- **Exit Gate:** Full `--dry-run` and live Telegram test alerts verified on Windows laptop across 1 full trading day.

## Phase 5: Ubuntu Server Deployment & Hardening (`i7-4790`)
- **Goal:** Clone repository to Ubuntu Server, configure `.env` and `watchlist.json`, install `systemd` service unit, and verify unattended 24/7 operation across market open, intraday, and post-market schedules.
- **Exit Gate:** Service survives `sudo systemctl restart kiteswing-sentinel` and reboot with zero state loss.
