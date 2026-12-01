---
document_id: DOC-020
title: Test Strategy
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Test Strategy

## 1. Testing Layers (Executed via `pytest`)
1. **Unit Tests (`tests/unit/`):**
   - `test_technical_engine.py`: Feeds deterministic CSV OHLCV fixtures into `technical_engine.py` and asserts exact `EMA`, `RSI`, `ATR`, `Stop_Loss`, `Target`, and `BULLISH_ENTRY` / `EXIT_WARNING` classifications.
   - `test_signal_engine.py`: Tests all decision-matrix combinations (`BR-001` through `BR-007`), specifically proving that `risk_level="HIGH"` blocks a `BULLISH_ENTRY` technical signal.
   - `test_watchlist_sync.py`: Tests adding a new ticker (`is_bootstrapped=0`), updating metadata, and removing/deactivating a ticker (`active=0` without deleting historical `signals_log` rows).
   - `test_llm_provider.py`: Tests `GeminiProvider` and `OllamaProvider` with mocked HTTP responses, Pydantic schema validation failures, and automatic fallback switching on `429` errors.
2. **Parser Fixture Tests (`tests/fixtures/`):**
   - Saved HTML snapshot from Screener.in and XML snapshot from Google News RSS to verify parser resilience offline without hitting live websites during CI/local test runs.
3. **End-to-End Dry-Run Mode (`python -m src.main --dry-run`):**
   - Executes a complete live cycle across the user's watchlist on the Windows laptop, prints formatted Telegram alert previews to console/log without spamming Telegram, and verifies SQLite persistence.

## 2. Execution Command
```bash
pytest -v --tb=short
```
