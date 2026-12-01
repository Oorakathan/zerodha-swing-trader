from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from src.config_loader import WatchlistEntry
from src.db.database import DatabaseManager

IST = ZoneInfo("Asia/Kolkata")


class WatchlistRecord(BaseModel):
    symbol: str
    company_name: str
    bse_code: str | None
    sector: str | None
    active: bool
    is_bootstrapped: bool
    is_held: bool
    held_qty: int
    avg_buy_price: float


def _now_ist() -> str:
    return datetime.now(IST).isoformat()


def sync_watchlist(
    db: DatabaseManager,
    entries: list[WatchlistEntry],
) -> list[WatchlistRecord]:
    """
    Reconciles config/watchlist.json with SQLite watchlist_state (BR-008):
    - New symbols are inserted with is_bootstrapped=0.
    - Existing symbols update metadata and active status without wiping bootstrap/holdings state.
    - Symbols removed from watchlist.json are soft-disabled (active=0) while keeping historical logs.
    """
    now = _now_ist()
    active_symbols_in_file = {e.symbol for e in entries}

    with db.connect() as conn:
        existing_rows = conn.execute("SELECT * FROM watchlist_state").fetchall()
        existing_map = {row["symbol"]: dict(row) for row in existing_rows}

        for entry in entries:
            if entry.symbol not in existing_map:
                conn.execute(
                    """
                    INSERT INTO watchlist_state (
                        symbol, company_name, bse_code, sector, active,
                        is_bootstrapped, is_held, held_qty, avg_buy_price,
                        added_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, 0, 0, 0, 0.0, ?, ?)
                    """,
                    (
                        entry.symbol,
                        entry.company_name,
                        entry.bse_code,
                        entry.sector,
                        1 if entry.active else 0,
                        now,
                        now,
                    ),
                )
            else:
                conn.execute(
                    """
                    UPDATE watchlist_state
                    SET company_name = ?, bse_code = ?, sector = ?, active = ?, updated_at = ?
                    WHERE symbol = ?
                    """,
                    (
                        entry.company_name,
                        entry.bse_code,
                        entry.sector,
                        1 if entry.active else 0,
                        now,
                        entry.symbol,
                    ),
                )

        # Soft-disable tickers removed completely from watchlist.json
        for db_symbol, row in existing_map.items():
            if db_symbol not in active_symbols_in_file and row["active"] == 1:
                conn.execute(
                    "UPDATE watchlist_state SET active = 0, updated_at = ? WHERE symbol = ?",
                    (now, db_symbol),
                )

        active_rows = conn.execute(
            "SELECT * FROM watchlist_state WHERE active = 1 ORDER BY symbol ASC"
        ).fetchall()

    return [
        WatchlistRecord(
            symbol=r["symbol"],
            company_name=r["company_name"],
            bse_code=r["bse_code"],
            sector=r["sector"],
            active=bool(r["active"]),
            is_bootstrapped=bool(r["is_bootstrapped"]),
            is_held=bool(r["is_held"]),
            held_qty=int(r["held_qty"]),
            avg_buy_price=float(r["avg_buy_price"]),
        )
        for r in active_rows
    ]


def mark_bootstrapped(db: DatabaseManager, symbol: str) -> None:
    with db.connect() as conn:
        conn.execute(
            "UPDATE watchlist_state SET is_bootstrapped = 1, updated_at = ? WHERE symbol = ?",
            (_now_ist(), symbol),
        )