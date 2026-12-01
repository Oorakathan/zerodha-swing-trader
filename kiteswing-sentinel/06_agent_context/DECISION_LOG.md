---
document_id: DOC-030
title: Architecture Decision Log
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Architecture Decision Log (ADRs)

| ADR ID | Decision | Rationale | Alternatives Rejected | Date |
| :--- | :--- | :--- | :--- | :--- |
| **ADR-001** | Use **Gemini API Free Tier** (`gemini-3.8-flash` + `gemini-3.5-flash-lite` fallback) via `BaseLLMProvider` instead of local CPU Ollama as primary LLM | Higher accuracy on Indian financial filings and nuanced risk analysis without straining the CPU-only `i7-4790`, at `₹0` cost for `< 10` stocks. | Local 3B/7B Ollama as primary (lower reasoning accuracy on financial tables; cannot browse internet natively). | 2026-12-01 |
| **ADR-002** | Use **Zerodha Kite Connect Personal (Free)** for portfolio sync only, paired with **`yfinance` / `nsepython`** for `1h`/`1d` OHLCV data | Swing/positional trading does not require tick-by-tick WebSockets, saving `₹500/month` (`₹6,000/year`) while still syncing real Demat holdings. | Paid `₹500/mo` Kite Connect historical/WebSocket subscription. | 2026-12-01 |
| **ADR-003** | Semi-automated **Telegram Alert + Manual Kite Execution** | Avoids SEBI retail algorithmic order execution static-IP/approval rules and keeps human-in-the-loop safety. | Direct automated `kite.place_order()` execution. | 2026-12-01 |
| **ADR-004** | **SQLite (WAL mode)** + **`APScheduler` + `systemd`** Modular Monolith | Zero infrastructure overhead, instant Windows-to-Ubuntu portability, and `< 500 MB` RAM footprint. | Docker + Kafka + PostgreSQL + React dashboard (over-engineered for `< 10` stocks). | 2026-12-01 |
| **ADR-005** | **Hard Risk Override (`BR-001`)** where `HIGH` news/filing risk blocks technical Buy signals | Prevents buying breakouts into adverse corporate disclosures or regulatory shocks. | Equal-weighted averaging of technical and news scores. | 2026-12-01 |
