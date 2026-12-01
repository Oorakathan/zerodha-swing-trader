---
document_id: DOC-005
title: Stakeholders and Roles
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Stakeholders and Roles

| Role | Actor | Responsibilities & Permissions |
| :--- | :--- | :--- |
| **Project Owner & End User** | Individual Trader / Developer | Defines watchlist tickers, sets risk thresholds in `config.yaml`, refreshes daily Zerodha Kite login session, reviews Telegram alerts, and manually executes trades on Zerodha Kite. Approves architectural changes. |
| **Primary Coding Agents** | VS Code Copilot, Gemini CLI, Claude Code | Implement modules strictly according to `06_agent_context/AGENTS.md` and `05_execution_and_delivery/TASK_BREAKDOWN.md`, write unit/integration tests, and keep documentation synchronized. |
| **External Systems (Read-Only)** | Zerodha Kite Personal API, Yahoo Finance / NSE, Screener.in, BSE India, Google News RSS, Gemini API | Provide raw portfolio state, OHLCV market candles, fundamental metrics, corporate filings, news headlines, and structured NLP risk analysis. |
| **Notification Channel** | Telegram Bot API | Delivers formatted Buy/Sell/Risk alerts and receives authorized user commands restricted strictly to `TELEGRAM_ALLOWED_CHAT_ID`. |
