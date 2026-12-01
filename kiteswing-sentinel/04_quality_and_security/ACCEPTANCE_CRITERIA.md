---
document_id: DOC-021
title: Acceptance Criteria
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Acceptance Criteria (Given-When-Then)

## AC-001: Hard Risk Override (`BR-001`)
- **Given:** Watchlist stock `TATAMOTORS` has `setup_type = "BULLISH_ENTRY"` on daily/hourly charts.
- **When:** `LLMRiskAssessment` returns `risk_level = "HIGH"` due to an adverse BSE corporate announcement.
- **Then:** `signal_engine` must NOT emit `STRONG_BUY` or `BUY_WATCH`; it must output `NO_BUY_RISK_BLOCK` (if not held) or `HIGH_RISK_ALERT` (if held in Kite).

## AC-002: Dynamic Watchlist Addition (`BR-008`)
- **Given:** The service is running with 5 stocks in `config/watchlist.json`.
- **When:** The user appends a 6th stock (`BEL`) to `config/watchlist.json`.
- **Then:** On the next scheduled or manual cycle, the system automatically backfills `250d` OHLCV data, fetches fundamentals, evaluates news risk, marks `is_bootstrapped = 1` in SQLite, and sends a baseline summary alert without requiring a code change.

## AC-003: Swappable LLM Model via Config (`NFR-003`)
- **Given:** `config/config.yaml` is configured with `primary_model: "gemini-3.8-flash"`.
- **When:** The user changes `primary_model` to `"gemini-3.5-flash-lite"` (or `provider: "ollama"`).
- **Then:** The service uses the newly configured model/provider on the next run with zero modifications to any `.py` source file.

## AC-004: Alert Cooldown Deduplication (`BR-007`)
- **Given:** A `BUY_WATCH` alert was sent for `INFY` at `10:00 IST`.
- **When:** The `10:30 IST` and `11:00 IST` scans evaluate `INFY` with the same `BUY_WATCH` signal and `< 3%` price change.
- **Then:** No duplicate Telegram alert is sent, and `signals_log` records `alert_sent = 0` with `suppressed_reason = "COOLDOWN_ACTIVE"`.
