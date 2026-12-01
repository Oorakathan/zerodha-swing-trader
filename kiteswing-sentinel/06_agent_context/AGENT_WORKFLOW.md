---
document_id: DOC-028
title: Agent Execution Workflow
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# AI Agent Execution Workflow

1. **Context Acquisition:** Read `AGENTS.md`, `PROJECT_CONSTRAINTS.md`, and the target task row in `TASK_BREAKDOWN.md`.
2. **Dependency & Contract Check:** Verify input/output Pydantic models in `DATA_DICTIONARY.md` and `DATABASE_DESIGN.md` before coding.
3. **Implementation:** Implement the smallest clean unit covering the task scope, adhering to `CODING_STANDARDS.md`.
4. **Verification:** Run `pytest -v` (and `--once --dry-run` where applicable) and verify zero regressions.
5. **Documentation Sync:** Update `TASK_BREAKDOWN.md` status (`pending` -> `completed`) and append an entry to `CHANGELOG.md`.
6. **Concise Reporting:** Report modified files, test pass/fail output, and any edge cases discovered.
