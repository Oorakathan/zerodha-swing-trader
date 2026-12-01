from __future__ import annotations

from pathlib import Path

from src.config_loader import WatchlistEntry
from src.db.database import DatabaseManager
from src.db.watchlist_sync import mark_bootstrapped, sync_watchlist


def test_dynamic_watchlist_add_bootstrap_and_soft_remove(tmp_path: Path) -> None:
    db = DatabaseManager(db_path=tmp_path / "test_sentinel.db")

    # 1. Initial 2 stocks added -> both start with is_bootstrapped=False
    initial = [
        WatchlistEntry(symbol="INFY", company_name="Infosys Ltd", bse_code="500209", sector="IT", active=True),
        WatchlistEntry(symbol="BEL", company_name="Bharat Electronics Ltd", bse_code="500049", sector="Defence", active=True),
    ]
    records = sync_watchlist(db, initial)
    assert [r.symbol for r in records] == ["BEL", "INFY"]
    assert all(not r.is_bootstrapped for r in records)

    # Mark INFY bootstrapped
    mark_bootstrapped(db, "INFY")

    # 2. Remove BEL from file and add TATAMOTORS -> BEL soft-disabled, INFY stays bootstrapped, TATAMOTORS unbootstrapped
    updated = [
        WatchlistEntry(symbol="INFY", company_name="Infosys Ltd", bse_code="500209", sector="IT", active=True),
        WatchlistEntry(symbol="TATAMOTORS", company_name="Tata Motors Ltd", bse_code="500570", sector="Auto", active=True),
    ]
    records_after = sync_watchlist(db, updated)
    by_sym = {r.symbol: r for r in records_after}

    assert set(by_sym.keys()) == {"INFY", "TATAMOTORS"}
    assert by_sym["INFY"].is_bootstrapped is True
    assert by_sym["TATAMOTORS"].is_bootstrapped is False

    # Verify BEL row still exists in SQLite with active=0 (history preserved per BR-008)
    with db.connect() as conn:
        bel_row = conn.execute("SELECT active FROM watchlist_state WHERE symbol = 'BEL'").fetchone()
    assert bel_row is not None
    assert bel_row["active"] == 0