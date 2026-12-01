---
document_id: DOC-022
title: Error Handling
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Error Handling & Resilience Policy

| Failure Scenario | Module | Recovery Strategy | Alert / Log Behavior |
| :--- | :--- | :--- | :--- |
| Yahoo Finance timeout or empty dataframe for 1 ticker | `market/data_fetcher.py` | Retry 3x with backoff; try `nsepython` fallback; if still empty, skip ticker for this cycle only. | `WARNING` log; continue remaining watchlist tickers. |
| Screener.in HTML layout change or HTTP 429 | `fundamentals/screener_client.py` | Reuse last cached fundamental snapshot in SQLite (`<= 7 days` old) and mark `fundamentals_stale = True`. | `WARNING` log; include `[Cached Fundamentals]` tag in alert. |
| Gemini API `429` Quota / `503` Outage | `llm/gemini_provider.py` | Automatically retry once, then route to `fallback_model` (`gemini-3.5-flash-lite`) or `OllamaProvider` if enabled. | `WARNING` log; if all LLMs fail, send deterministic Technical + Headline-only alert marked `[LLM Risk Unavailable]`. |
| Zerodha Kite daily access token expired | `broker/kite_client.py` | Catch `TokenException`; retain last known `held_qty` from SQLite; send one morning reminder with login URL. | `INFO` Telegram reminder at 08:45 IST; scans continue uninterrupted. |
| Telegram API transient network error | `alerts/telegram_bot.py` | Retry 3x (`3s, 6s, 12s`); if still failing, leave `alert_sent = 0` in `signals_log` so next cycle retries. | `ERROR` log. |
