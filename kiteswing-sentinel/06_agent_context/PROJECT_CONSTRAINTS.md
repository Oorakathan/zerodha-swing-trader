---
document_id: DOC-029
title: Project Constraints
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Project Constraints

## Hard Constraints (Non-Negotiable)
1. **HC-001 (Zero Recurring Paid Subscriptions):** Must operate within `₹0/month` using Zerodha Kite Connect Personal API, free market/RSS feeds, and Gemini API Free Tier.
2. **HC-002 (No Autonomous Order Execution):** Must never execute live Buy/Sell orders on Zerodha Kite (`REG-001` / `BR-009`).
3. **HC-003 (Swappable LLM Architecture):** All LLM integrations must go through `BaseLLMProvider` (`src/llm/base.py`) with model IDs defined solely in `config/config.yaml`.
4. **HC-004 (Dynamic Watchlist Adaptation):** Adding/removing stocks in `config/watchlist.json` must require zero code edits.
5. **HC-005 (Dual-OS Compatibility):** Must run cleanly on Windows (local dev) and Ubuntu Server (`i7-4790`, 16GB RAM, CPU-only, `systemd`).
6. **HC-006 (No Secret Leaks):** API keys and tokens must never be committed to Git or printed in logs.

## Soft Constraints (Preferred)
- **SC-001:** Prefer SQLite over external database daemons to keep deployment and backups trivial.
- **SC-002:** Prefer pure Python standard library + lightweight packages (`httpx`, `pandas-ta`, `pydantic`) over heavy frameworks.
