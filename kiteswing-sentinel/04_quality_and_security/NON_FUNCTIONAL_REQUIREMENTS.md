---
document_id: DOC-018
title: Non-Functional Requirements
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Non-Functional Requirements

| ID | Category | Specification | Measurement / Acceptance |
| :--- | :--- | :--- | :--- |
| NFR-001 | Memory Efficiency | Total resident set size (RSS) on Ubuntu Server (`16GB RAM`) must stay `< 500 MB`. | Measured via `psutil` / `systemctl status kiteswing-sentinel`. |
| NFR-002 | Scan Latency | Full 10-stock market scan (including technical math + RSS + conditional LLM) must complete within `60 seconds`. | Logged cycle duration in `logs/sentinel.log`. |
| NFR-003 | Cross-Platform Parity | Zero hardcoded Windows (`C:\`) or Linux (`/home/`) paths; 100% `pathlib.Path` relative to project root. | Runs cleanly on both Windows 11 and Ubuntu 22.04/24.04. |
| NFR-004 | Graceful Degradation | If internet drops or an external provider fails, the scheduler catches the exception, logs structured context, and resumes on the next interval without exiting. | Verified via simulated network timeout tests. |
| NFR-005 | Log Rotation | Rotating file handler (`maxBytes=5MB`, `backupCount=5`) prevents disk bloat on the 1TB SSD. | Configured in `src/logging_setup.py`. |
