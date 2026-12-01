---
document_id: DOC-008
title: Business Rules
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Business Rules

Every rule below is authoritative and must be implemented in deterministic Python logic (`core/signal_engine.py`), never left to LLM discretion.

| Rule ID | Rule Name | Condition | Action | Priority |
| :--- | :--- | :--- | :--- | :--- |
| **BR-001** | **Hard Risk Override (Buy Blocker)** | `news_risk_level == "HIGH"` OR `fundamental_red_flag == True` | Force final signal to `NO_BUY_RISK_BLOCK` (if not held) or `HIGH_RISK_ALERT` (if held in Zerodha), regardless of bullish technical indicators. | Critical |
| **BR-002** | **Swing Trend Alignment (Buy Setup)** | `Close > EMA_50` AND `EMA_20 >= EMA_50` AND `ADX_14 >= 20` AND (`RSI_14` between `40` and `62` turning upward OR bullish MACD crossover with `Volume > 1.2 * Vol_SMA_20`) | Classify Technical Setup as `BULLISH_ENTRY`. | High |
| **BR-003** | **Objective ATR Risk-Reward Sizing** | Whenever `BULLISH_ENTRY` is triggered at `Entry_Price` | Calculate `Stop_Loss = round(Entry_Price - 1.5 * ATR_14, 2)` and `Target_1 = round(Entry_Price + 3.0 * ATR_14, 2)` (minimum `1:2` Risk-to-Reward). | High |
| **BR-004** | **Held Position Profit/Trailing Protection** | Stock is held in Zerodha (`qty > 0`) AND (`Close < EMA_20` with `Volume > 1.3 * Vol_SMA_20` OR `Close <= Stop_Loss` OR `RSI_14 > 75` with bearish reversal candle) | Emit `EXIT_WARNING` or `PARTIAL_PROFIT_ALERT` showing user's exact Zerodha `avg_price` and unrealized P&L %. | High |
| **BR-005** | **Fundamental Quality Filter** | `Debt_to_Equity > 1.5` (excluding Banking/NBFC sectors) OR `Promoter_Pledge_Pct > 15%` OR 2 consecutive quarters of YoY net profit decline `> 15%` | Set `fundamental_health = "WEAK"` and attach warning badge to all alerts for that ticker. | Medium |
| **BR-006** | **Source-Grounded Anti-Hallucination Rule** | LLM prompt execution | LLM may ONLY evaluate facts present in the retrieved `news_items`, `corporate_filings`, and `fundamental_metrics` payload. If `news_items` is empty, LLM must output `sentiment_score = 0.0` and `risk_level = "LOW"` with note `"No recent news catalysts"`. | Critical |
| **BR-007** | **Alert Deduplication & Cooldown** | Identical `(ticker, signal_type)` was already alerted within `cooldown_hours` (default `24h` for Buy/Watch, `4h` for High Risk) | Suppress duplicate Telegram notification unless `risk_level` escalates to `HIGH` or price moves `>= 3%` beyond prior alert price. | High |
| **BR-008** | **Dynamic Watchlist Lifecycle** | New ticker added to `watchlist.json` (`active: true`) not present in `watchlist_state` DB | Run immediate bootstrap (`250d` OHLCV history + fundamentals + 7-day news) before evaluating signals. When removed (`active: false`), halt scans immediately without deleting historical DB logs. | High |
| **BR-009** | **No Autonomous Trade Execution** | Any signal outcome | System only sends Telegram alert cards. Never invoke Zerodha order placement APIs. | Critical |
