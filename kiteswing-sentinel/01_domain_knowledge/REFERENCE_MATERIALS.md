---
document_id: DOC-009
title: Reference Materials
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Reference Materials & Data Sources

| Source Name | Type | Endpoint / Library | Authority | Usage & Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Zerodha Kite Connect Personal API** | Official Broker API (`₹0` Free Tier) | `kiteconnect` Python SDK (`https://api.kite.trade`) | Authoritative (Portfolio) | Fetches user holdings, average price, and positions. Does not include historical/live market quotes. Access token expires daily at `06:00 IST`. |
| **Yahoo Finance (NSE/BSE)** | Market Data Feed (Free) | `yfinance` Python library (`<SYMBOL>.NS`) | Primary (OHLCV) | Provides `1d` (1-year lookback) and `1h` (60-day lookback) OHLCV candles for technical indicator computation. |
| **NSE / BSE Corporate Filings** | Official Exchange Feeds (Free) | BSE India Corporate Announcements API / NSE RSS | Authoritative (Filings) | Official source for quarterly results, board meetings, order wins, and governance disclosures. |
| **Screener.in** | Fundamental Data Web Source (Free) | `https://www.screener.in/company/<SYMBOL>/consolidated/` | Secondary (Fundamentals) | Parsed with `BeautifulSoup4` (with polite rate limiting `>= 2s` delay and 24h SQLite cache) for ROCE, Debt/Eq, quarterly results, and shareholding patterns. |
| **Google News & Financial RSS** | News Aggregator (Free) | `https://news.google.com/rss/search?q=...` + ET/Mint RSS | Secondary (News) | Provides real-time headlines and publication timestamps for sentiment and risk screening. |
| **Google Gemini API** | Cloud LLM Reasoning API (Free Tier) | `google-genai` SDK (`gemini-3.8-flash` / `gemini-3.5-flash-lite`) | Primary Reasoning Engine | Performs structured JSON sentiment scoring, red-flag detection, and concise synthesis over fetched text. |
