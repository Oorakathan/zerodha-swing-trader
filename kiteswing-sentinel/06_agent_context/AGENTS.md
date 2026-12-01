---
document_id: DOC-027
title: Agent Master Instructions
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Master Instructions for AI Coding Agents

## 1. Source of Truth & Reading Order
Before writing or modifying any code in this repository:
1. Read `DOCUMENTATION_INDEX.md` to confirm active specification documents.
2. Read `06_agent_context/PROJECT_CONSTRAINTS.md` and `01_domain_knowledge/BUSINESS_RULES.md`.
3. Check `05_execution_and_delivery/TASK_BREAKDOWN.md` and `06_agent_context/DECISION_LOG.md` so you do not re-open settled architectural decisions.

## 2. Strict Architectural & Coding Guardrails
- **Never hardcode LLM model names** inside Python modules. Always load `llm.provider`, `llm.primary_model`, and `llm.fallback_model` from `config/config.yaml`.
- **Never let an LLM compute mathematical indicators** (`EMA`, `RSI`, `MACD`, `ATR`, `Stop-Loss`, `Target`). All math belongs in `src/market/technical_engine.py`.
- **Never implement live order placement** (`kite.place_order`). This system is strictly semi-automated decision-support (`BR-009`).
- **Keep modules decoupled:** Do not import `llm/` inside `market/` or `fundamentals/`.
- **Cross-platform paths only:** Use `pathlib.Path` everywhere so code tested on Windows works unchanged on Ubuntu Server.

## 3. Verification & Documentation Sync Rules
- Every new module or rule change requires corresponding `pytest` unit tests in `tests/`.
- After completing any task (`T-001`..`T-012`), update its status in `05_execution_and_delivery/TASK_BREAKDOWN.md` and log notable changes in `06_agent_context/CHANGELOG.md`.
- If you encounter a conflict or missing detail in the specs, stop and ask the Project Owner rather than guessing silently.
