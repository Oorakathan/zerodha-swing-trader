---
document_id: DOC-002
title: Project Overview
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Project Overview

## 1. Identity & Classification
- **Project Name:** KiteSwing Sentinel
- **Project Type:** Automated Financial Monitoring, Multi-Factor Analysis, and Decision-Support Alerting Service
- **Project Status:** Approved Specification (Pre-Implementation)
- **Development Environment:** Windows Laptop (Python 3.11+, VS Code, SQLite)
- **Production Environment:** Home Ubuntu Server (`Intel i7-4790`, `16GB DDR3 RAM`, `1TB SSD`, CPU-only, `systemd`)

## 2. Problem Statement
As a swing and positional equity investor trading exclusively through **Zerodha Kite** (holding horizons of days to several weeks—neither intraday scalping nor multi-year passive buy-and-hold), manually monitoring `< 10` watchlist stocks across technical price charts, quarterly financial reports, BSE/NSE corporate announcements, and breaking news is time-consuming and prone to emotional or incomplete decisions. Technical breakouts frequently fail when adverse corporate filings or negative news catalysts occur simultaneously, while sudden risk events on held stocks can go unnoticed during work hours.

## 3. Proposed Solution
Build a **modular, decoupled background Python service** that:
1. Dynamically reads a user-maintained watchlist (`< 10` NSE/BSE tickers) and syncs actual holdings/average buy prices from **Zerodha Kite Connect Personal (Free API)**.
2. Computes deterministic swing/positional technical indicators (`20/50/200 EMA`, `RSI-14`, `MACD`, `ADX`, `Volume Ratio`, `ATR-14`) on Daily (`1d`) and Hourly (`1h`) candles.
3. Fetches real company fundamentals (quarterly revenue/profit growth, ROCE, Debt-to-Equity, promoter holding/pledge) and official BSE/NSE corporate announcements.
4. Aggregates recent company-specific news headlines via RSS/official feeds and uses a **swappable LLM provider** (defaulting to Gemini API Free Tier with strict source-grounded prompts) to perform structured risk assessment and filing verification.
5. Combines technical signals, fundamental health, and news risk scores into deduplicated, actionable **Buy / Sell / Hold / Risk Warning** alerts delivered via **Telegram**, leaving final order execution to the user inside the Zerodha Kite app.

## 4. Primary Objectives
- **OBJ-01 (Accuracy First):** Zero hallucinated prices, ratios, or news. All numbers come from deterministic Python fetchers/math; the LLM only analyzes retrieved source text with explicit citations.
- **OBJ-02 (Dynamic Watchlist Adaptation):** Adding or removing tickers in `watchlist.json` (or via Telegram command) automatically bootstraps historical data or cleanly disables tracking without code edits or restarts.
- **OBJ-03 (Provider & Model Resilience):** Isolating all LLM calls behind an abstract `BaseLLMProvider` interface so model deprecations, rate limits, or API pricing changes require only a 1-line config change.
- **OBJ-04 (Zero Recurring Infrastructure Cost):** Operate at `₹0/month` recurring API/server cost using Zerodha Kite Personal API, free market/RSS feeds, Gemini API free tier, and the existing home Ubuntu server.
- **OBJ-05 (Seamless Laptop-to-Ubuntu Portability):** Develop and validate 100% on Windows laptop first, then deploy cleanly to Ubuntu Server using OS-agnostic paths (`pathlib`) and environment variables.

## 5. Success Definition
The project is complete and successful when:
1. All automated unit and integration tests pass on the Windows development laptop using recorded fixtures and live dry-runs.
2. Adding a new NSE ticker to `watchlist.json` triggers automatic historical backfill, fundamental extraction, news sentiment check, and structured alert evaluation within one cycle.
3. Swapping the configured LLM model/provider in `config.yaml` works without modifying any core analysis or alerting module.
4. High-risk news/filing events reliably suppress technical Buy signals and emit immediate Risk Warnings for held Zerodha positions.
5. The service runs unattended on the Ubuntu Server under `systemd` across market and post-market schedules with state persistence across reboots.

## 6. Assumptions
- User holds an active Zerodha Kite account and can generate a free Kite Connect Personal API key/secret on `developers.kite.trade`.
- User will complete the daily Kite OAuth login (or configured TOTP flow) before 08:45 AM IST so portfolio holdings sync cleanly.
- Watchlist size remains under 15 active tickers (typically `< 10`), keeping total daily API requests well within free-tier quotas.
