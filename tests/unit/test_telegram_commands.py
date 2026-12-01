from __future__ import annotations

import json
from pathlib import Path

from src.alerts.telegram_commands import TelegramCommandHandler
from src.config_loader import EnvSecrets, WatchlistEntry
from src.db.database import DatabaseManager
from src.db.watchlist_sync import sync_watchlist


def test_telegram_commands_auth_and_db_queries(tmp_path: Path) -> None:
    db = DatabaseManager(db_path=tmp_path / "cmd_test.db")
    wl_file = tmp_path / "watchlist.json"
    wl_file.write_text(
        json.dumps({"watchlist": [{"symbol": "BEL", "company_name": "Bharat Electronics", "active": True}]}),
        encoding="utf-8",
    )
    sync_watchlist(db, [WatchlistEntry(symbol="BEL", company_name="Bharat Electronics", active=True)])

    secrets = EnvSecrets(telegram_chat_id="123456")
    handler = TelegramCommandHandler(db, secrets, watchlist_path=wl_file)

    # Unauthorized chat ID must be ignored (SEC-003)
    assert handler.handle_command("999999", "/watchlist") is None

    # Authorized commands work cleanly without LLM
    help_msg = handler.handle_command("123456", "/help")
    assert help_msg is not None and "Sentinel Commands" in help_msg

    wl_msg = handler.handle_command("123456", "/watchlist")
    assert wl_msg is not None and "BEL" in wl_msg

    rem_msg = handler.handle_command("123456", "/remove BEL")
    assert rem_msg is not None and "Disabled" in rem_msg