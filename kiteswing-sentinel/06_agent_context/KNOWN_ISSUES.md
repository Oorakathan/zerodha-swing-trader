---
document_id: DOC-032
title: Known Issues & Limitations
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Known Issues & Current Limitations

| Issue ID | Description | Impact | Workaround / Mitigation | Status |
| :--- | :--- | :--- | :--- | :--- |
| **KI-001** | Zerodha Kite Connect access tokens expire daily at `06:00 IST` per exchange security rules. | Portfolio holdings cannot refresh until user completes daily login. | `WF-001` sends a 1-tap morning login link on Telegram at `08:45 IST`; market/news scans continue using cached SQLite holdings. | Known Constraint |
| **KI-002** | `yfinance` occasionally lags by 15 minutes on NSE intraday (`1h`) bars or returns temporary empty frames. | Minor delay on `1h` candle updates. | Acceptable for multi-day swing/positional holding; retry logic + `nsepython` fallback handles empty responses. | Mitigated |
| **KI-003** | Screener.in HTML structure may change periodically without notice. | Fundamental scraper could fail to parse a table. | Cached SQLite fundamentals (`<= 7 days`) remain active and alert includes `[Cached Fundamentals]` notice until parser selector is updated. | Mitigated |
