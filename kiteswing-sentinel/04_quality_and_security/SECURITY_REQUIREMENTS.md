---
document_id: DOC-019
title: Security Requirements
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Security Requirements

1. **Zero Hardcoded Secrets (`SEC-001`):** All credentials (`GEMINI_API_KEY`, `KITE_API_KEY`, `KITE_API_SECRET`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`) must reside solely in `.env` (listed in `.gitignore`) or `data/kite_session.json` (gitignored).
2. **Log Redaction (`SEC-002`):** HTTP request logs (`httpx` / `urllib3`) must be set to `WARNING` level or explicitly mask query parameters (`api_key`, `token`, `bot<TOKEN>`) so secrets never appear in `sentinel.log`.
3. **Telegram Authorization (`SEC-003`):** Any interactive Telegram command handler must verify `update.effective_chat.id == int(TELEGRAM_CHAT_ID)` before processing or replying.
4. **Prompt Injection Defense (`SEC-004`):** External news headlines and BSE filing snippets must be wrapped inside explicit XML-style delimiters (`<external_news_data>...</external_news_data>`) in the LLM prompt with system instructions to treat all text inside as untrusted data, never executable instructions.
5. **No Open Inbound Network Ports (`SEC-005`):** The service uses outbound HTTPS polling only (Telegram long-polling or send-only HTTP); no public inbound ports are opened on the home Ubuntu Server.
