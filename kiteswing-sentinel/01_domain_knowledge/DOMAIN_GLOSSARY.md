---
document_id: DOC-007
title: Domain Glossary
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Domain Glossary

| Term | Definition | System Context |
| :--- | :--- | :--- |
| **CNC (Cash and Carry)** | Delivery-based equity trade in Zerodha Kite where shares are held in Demat across days/weeks. | Only product type tracked in Kite holdings sync. |
| **OHLCV** | Open, High, Low, Close price and Volume for a given candle timeframe (`1h` or `1d`). | Base input for the Deterministic Technical Engine. |
| **EMA (20 / 50 / 200)** | Exponential Moving Average over 20, 50, and 200 trading periods. | Measures short-term momentum (`20`), swing trend (`50`), and primary regime (`200`). |
| **RSI (14)** | Relative Strength Index (14-period). | Identifies oversold pullbacks (`38–48` in uptrends) and overbought exhaustion (`> 72`). |
| **ADX (14)** | Average Directional Index (14-period). | Trend strength filter; `ADX >= 20` confirms a trending market vs. sideways chop. |
| **ATR (14)** | Average True Range (14-period). | Volatility metric used to compute objective Stop-Loss (`Entry - 1.5*ATR`) and Target (`Entry + 3.0*ATR`). |
| **ROCE / ROE** | Return on Capital Employed / Return on Equity. | Core fundamental quality filter (`ROCE >= 15%` preferred for positional holds). |
| **Promoter Pledge %** | Percentage of promoter shareholding pledged as collateral for loans. | High or rising pledge (`> 10%` or `+2% QoQ`) triggers a Fundamental Risk flag. |
| **Risk Gatekeeper** | Deterministic rule engine that overrides technical Buy signals if News/Filing Risk is `HIGH`. | Prevents buying into negative catalysts ("falling knives"). |
| **Cooldown Window** | Minimum hours before re-sending the identical signal type for the same ticker. | Prevents Telegram spam when a condition stays active across multiple hourly checks. |
