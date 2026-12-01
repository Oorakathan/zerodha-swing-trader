---
document_id: DOC-026
title: Deployment and Environment
version: 1.0
status: approved
last_updated: 2026-12-01
owner: project_owner
---

# Deployment and Environment Guide

## 1. Phase 1: Windows Laptop Setup (Development & Validation)
```powershell
# Inside project root on Windows
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
copy config\config.example.yaml config\config.yaml
copy config\watchlist.example.json config\watchlist.json

# Run unit tests
pytest -v

# Run a single safe dry-run scan without sending Telegram spam
python -m src.main --once --dry-run
```

## 2. Phase 2: Ubuntu Server Deployment (`Intel i7-4790`, 16GB RAM)
1. **Transfer Code:** Push to private Git repository from Windows laptop and `git clone` into `/opt/kiteswing-sentinel` (or `~/kiteswing-sentinel`) on the Ubuntu server.
2. **Environment Setup:**
   ```bash
   sudo apt update && sudo apt install -y python3-venv python3-pip
   cd ~/kiteswing-sentinel
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env && nano .env   # Add real API keys
   ```
3. **Systemd Service (`systemd/kiteswing-sentinel.service`):**
   ```ini
   [Unit]
   Description=KiteSwing Sentinel Stock Monitoring & Alert Service
   After=network-online.target
   Wants=network-online.target

   [Service]
   Type=simple
   User=ubuntu
   WorkingDirectory=/home/ubuntu/kiteswing-sentinel
   EnvironmentFile=/home/ubuntu/kiteswing-sentinel/.env
   ExecStart=/home/ubuntu/kiteswing-sentinel/.venv/bin/python -m src.main
   Restart=always
   RestartSec=15

   [Install]
   WantedBy=multi-user.target
   ```
4. **Enable & Monitor:**
   ```bash
   sudo cp systemd/kiteswing-sentinel.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now kiteswing-sentinel
   journalctl -u kiteswing-sentinel -f
   ```
