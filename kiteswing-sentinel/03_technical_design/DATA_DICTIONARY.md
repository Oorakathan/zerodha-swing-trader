---
document_id: DOC-015
title: Data Dictionary
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Data Dictionary

## 1. WatchlistItem (`config/watchlist.json` & `watchlist_state`)
| Field | Type | Required | Allowed / Format | Description |
| :--- | :--- | :--- | :--- | :--- |
| `symbol` | `str` | Yes | Uppercase NSE ticker (e.g., `INFY`) | Primary identifier without `.NS` suffix. |
| `company_name` | `str` | Yes | Full legal/common name (e.g., `Infosys Ltd`) | Used for accurate RSS news and filing search queries. |
| `bse_code` | `str` | No | 6-digit string (e.g., `500209`) | Official BSE scrip code for exchange announcements. |
| `sector` | `str` | No | String (e.g., `IT`, `Banking`, `Auto`) | Used to exempt Banking/NBFC stocks from standard Debt/Equity thresholds (`BR-005`). |
| `active` | `bool` | Yes | `true` / `false` | Controls whether the stock is actively scanned. |
| `is_bootstrapped` | `bool` | System | `true` / `false` | `false` triggers 250-day historical backfill on next run. |
| `is_held` | `bool` | System | `true` / `false` | `true` when `held_qty > 0` in Zerodha Kite sync. |
| `held_qty` | `int` | System | `>= 0` | Current CNC share quantity from Zerodha Kite. |
| `avg_buy_price` | `float` | System | `>= 0.0` | Average acquisition price from Zerodha Kite holdings. |

## 2. TechnicalReport
| Field | Type | Description |
| :--- | :--- | :--- |
| `symbol` | `str` | NSE ticker symbol. |
| `timestamp_ist` | `datetime` | Candle timestamp in `Asia/Kolkata`. |
| `close_price` | `float` | Latest closing/LTP price from `1h`/`1d` candle. |
| `ema_20`, `ema_50`, `ema_200` | `float` | Daily Exponential Moving Averages. |
| `rsi_14` | `float` | 14-period Relative Strength Index (`0–100`). |
| `macd`, `macd_signal` | `float` | MACD line and 9-period signal line. |
| `adx_14` | `float` | 14-period Average Directional Index. |
| `atr_14` | `float` | 14-period Average True Range in INR. |
| `volume_ratio` | `float` | Current/latest volume divided by 20-day SMA volume. |
| `setup_type` | `Enum` | `BULLISH_ENTRY`, `EXIT_WARNING`, `PROFIT_TAKE`, `NEUTRAL`. |
| `suggested_entry` | `float | None` | Reference entry price when `BULLISH_ENTRY`. |
| `stop_loss` | `float | None` | `Entry - 1.5 * ATR_14`. |
| `target_price` | `float | None` | `Entry + 3.0 * ATR_14`. |

## 3. LLMRiskAssessment (Strict Pydantic Output)
| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `sentiment_score` | `float` | `-1.0` to `+1.0` | Net sentiment across retrieved news and filings. |
| `risk_level` | `Enum` | `LOW`, `MEDIUM`, `HIGH` | Overall event/governance/financial risk classification. |
| `red_flags` | `list[str]` | Max 5 items | Specific adverse findings grounded in source headlines/filings. |
| `catalysts` | `list[str]` | Max 5 items | Specific positive drivers grounded in source headlines/filings. |
| `verified_summary` | `str` | Max 400 chars | Concise, factual synthesis citing exact sources. |
