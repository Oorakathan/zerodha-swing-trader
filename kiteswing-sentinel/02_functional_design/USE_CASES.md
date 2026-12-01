---
document_id: DOC-012
title: Use Cases
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Use Cases

## UC-001: Add a New Stock to Watchlist
- **Actor:** Project Owner
- **Preconditions:** Service is running on laptop or Ubuntu Server.
- **Main Flow:**
  1. User adds `{"symbol": "BEL", "company_name": "Bharat Electronics", "bse_code": "500049", "active": true}` to `config/watchlist.json` (or sends `/add BEL` in Telegram).
  2. On the next cycle, the orchestrator detects `BEL` is unbootstrapped.
  3. System runs `WF-004`, populating 250 days of price history, fundamentals, and baseline news risk.
  4. User receives a baseline Telegram profile card for `BEL`.

## UC-002: Block a False Technical Breakout Due to Adverse News
- **Actor:** System Orchestrator
- **Preconditions:** Watchlist stock `XYZ` triggers `BULLISH_ENTRY` on `1h`/`1d` chart (`RSI` bounce + volume spike), but an exchange filing reveals a major regulatory penalty.
- **Main Flow:**
  1. `FEAT-002` outputs `TechnicalSignal.BULLISH_ENTRY`.
  2. `FEAT-004` feeds the filing text to `GeminiProvider`, which returns `risk_level = "HIGH"` with cited red flag.
  3. `FEAT-005` enforces `BR-001` (Hard Risk Override), suppressing the Buy alert.
  4. If `XYZ` is held in Zerodha, system sends an urgent `HIGH_RISK_ALERT`; if not held, logs `NO_BUY_RISK_BLOCK` silently (or sends a brief risk notice if configured).

## UC-003: Swap Gemini Model After Plan or Deprecation Update
- **Actor:** Project Owner
- **Preconditions:** Google updates free-tier model availability or user wants to test a different LLM provider.
- **Main Flow:**
  1. User edits `llm.primary_model` in `config/config.yaml` (e.g., changing `gemini-3.8-flash` to `gemini-3.5-flash-lite` or switching `llm.provider` to `ollama`).
  2. User restarts the service (or waits for next config reload).
  3. All technical, fundamental, and Telegram modules continue operating unchanged.
