---
document_id: DOC-017
title: Integration Specification
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Integration Specification

## 1. Google Gemini API (`src/llm/gemini_provider.py`)
- **SDK:** `google-genai` (`from google import genai`)
- **Authentication:** `GEMINI_API_KEY` loaded from `.env`.
- **Primary Model:** `gemini-3.8-flash` (configured in `config.yaml`, easily swappable).
- **Fallback Model:** `gemini-3.5-flash-lite` (invoked automatically on HTTP `429` Resource Exhausted or `503` Service Unavailable).
- **Structured Output:** Pass `response_mime_type="application/json"` and `response_schema=LLMRiskAssessment` so output is guaranteed to parse cleanly.
- **Rate-Limit Discipline:** With `< 10` stocks, add a `1.5s` pacing delay between sequential LLM calls and skip LLM invocation during intraday scans when neither technical setup nor news headlines changed (`WF-002`).

## 2. Zerodha Kite Connect Personal API (`src/broker/kite_client.py`)
- **SDK:** `kiteconnect`
- **Plan:** Personal (`₹0/month`).
- **Allowed Endpoints:** `kite.profile()`, `kite.holdings()`, `kite.positions()`, `kite.gtts()`.
- **Prohibited Endpoints:** `kite.ltp()`, `kite.historical_data()`, `KiteTicker` (not included in Personal plan), and `kite.place_order()` (`BR-009`).
- **Token Lifecycle:** Daily request token is exchanged for `access_token` and cached in `data/kite_session.json` with date stamp. If expired (`> 06:00 IST` next day), emit a morning Telegram login link and degrade gracefully without crashing scans.

## 3. Market Data (`src/market/data_fetcher.py`)
- **Primary:** `yfinance.download(tickers=f"{symbol}.NS", period=..., interval=...)`.
- **Fallback:** `nsepython` equity history if Yahoo Finance returns empty dataframe for an NSE symbol.
- **Timeout & Retry:** Max 3 retries with exponential backoff (`2s, 4s, 8s`).

## 4. Screener.in & BSE Announcements (`src/fundamentals/`)
- **Politeness Policy:** Custom `User-Agent` header, minimum `2.0s` delay between HTTP requests, and 24-hour SQLite caching (`fundamentals.fetched_at`) so Screener.in is queried at most once per day per ticker (`< 10` requests/day).

## 5. Telegram Bot API (`src/alerts/telegram_bot.py`)
- **Authentication:** `TELEGRAM_BOT_TOKEN` + strict chat ID whitelist (`TELEGRAM_CHAT_ID`). Any incoming message from an unknown chat ID is silently ignored.
- **Formatting:** Telegram `MarkdownV2` or `HTML` parse mode with automatic character escaping so stock symbols (`M&M`, `L&T`) never cause `400 Bad Request` parse errors.
