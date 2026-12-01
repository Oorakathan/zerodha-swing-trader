---
document_id: DOC-025
title: Coding Standards
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Coding Standards

1. **Type Annotations & Pydantic:** All public functions and module boundaries must use Python type hints (`from __future__ import annotations`) and Pydantic `BaseModel` schemas.
2. **Path Handling:** Always resolve file paths relative to `PROJECT_ROOT = Path(__file__).resolve().parents[2]` using `pathlib.Path` so Windows (`\`) and Ubuntu (`/`) behave identically.
3. **Timezone Discipline:** Store all timestamps in ISO-8601 format with explicit timezone (`Asia/Kolkata` for market schedules, UTC or IST consistently across SQLite tables).
4. **Decoupled Imports:** Modules under `market/`, `fundamentals/`, `news/`, `llm/`, `broker/`, and `alerts/` must NEVER import from one another directly; only `src/main.py` and `src/core/signal_engine.py` coordinate across modules.
5. **Polite Scraping & Timeouts:** Every external HTTP call (`httpx` / `requests`) must specify an explicit `timeout=15.0` and handle exceptions cleanly without bare `except:`.
