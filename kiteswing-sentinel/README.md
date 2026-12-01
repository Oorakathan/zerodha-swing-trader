---
document_id: DOC-000
title: Project README & Quickstart
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# KiteSwing Sentinel — Project Documentation & Starter Pack

**KiteSwing Sentinel** is a modular, decoupled Python monitoring and decision-support service for Indian equity swing/positional traders (holding horizon: days to weeks, non-intraday) using **Zerodha Kite**.

## Lifecycle & Deployment Path
1. **Phase 1 — Local Laptop Development (Windows):** Build, test with mock/live feeds, validate Telegram alerts, and verify accuracy on `< 10` watchlist stocks using a standard Python virtual environment and SQLite.
2. **Phase 2 — Home Server Production (Ubuntu Server):** Transfer the exact repository via Git to the home Ubuntu Server (`Intel i7-4790`, `16GB DDR3 RAM`, `1TB SSD`) and run continuously via `systemd` service/timers.

## How AI Coding Agents Must Use This Repository
- **Entry Point:** Always read `DOCUMENTATION_INDEX.md` and `06_agent_context/AGENTS.md` before proposing plans or writing code.
- **Single Source of Truth:** All requirements (`FR-*`), business rules (`BR-*`), architecture boundaries, and task breakdowns (`T-*`) are defined in folders `00_` through `06_`.
- **No Unapproved Assumptions:** If an external API contract or business threshold is ambiguous, check `01_domain_knowledge/BUSINESS_RULES.md` or ask the project owner before coding.
