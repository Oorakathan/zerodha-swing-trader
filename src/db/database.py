from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from src.config_loader import PROJECT_ROOT

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS watchlist_state (
    symbol TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    bse_code TEXT,
    sector TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    is_bootstrapped INTEGER NOT NULL DEFAULT 0,
    is_held INTEGER NOT NULL DEFAULT 0,
    held_qty INTEGER NOT NULL DEFAULT 0,
    avg_buy_price REAL NOT NULL DEFAULT 0.0,
    added_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS price_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    timeframe TEXT NOT NULL,
    candle_ts TEXT NOT NULL,
    close_price REAL NOT NULL,
    ema_20 REAL,
    ema_50 REAL,
    ema_200 REAL,
    rsi_14 REAL,
    macd REAL,
    macd_signal REAL,
    adx_14 REAL,
    atr_14 REAL,
    volume_ratio REAL,
    setup_type TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(symbol, timeframe, candle_ts)
);

CREATE TABLE IF NOT EXISTS fundamentals (
    symbol TEXT PRIMARY KEY,
    pe_ratio REAL,
    roce REAL,
    roe REAL,
    debt_to_equity REAL,
    sales_growth_yoy REAL,
    profit_growth_yoy REAL,
    promoter_holding REAL,
    promoter_pledge REAL,
    health_status TEXT NOT NULL,
    raw_json TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS news_and_filings (
    item_hash TEXT PRIMARY KEY,
    symbol TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_name TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT,
    published_at TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS signals_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    final_signal TEXT NOT NULL,
    technical_setup TEXT NOT NULL,
    fundamental_health TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    sentiment_score REAL NOT NULL,
    close_price REAL NOT NULL,
    stop_loss REAL,
    target_price REAL,
    llm_summary TEXT NOT NULL,
    alert_sent INTEGER NOT NULL DEFAULT 0,
    suppressed_reason TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_signals_symbol_time ON signals_log(symbol, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_news_symbol_pub ON news_and_filings(symbol, published_at DESC);
"""


class DatabaseManager:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or (PROJECT_ROOT / "data" / "sentinel.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)