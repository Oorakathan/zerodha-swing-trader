from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from kiteconnect import KiteConnect

from src.config_loader import PROJECT_ROOT, EnvSecrets
from src.db.database import DatabaseManager

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")


class KitePortfolioClient:
    """
    Integrates with Zerodha Kite Connect Personal (Free Tier) strictly for
    reading CNC Demat holdings (REG-001 / BR-009: never places orders).
    """

    def __init__(self, secrets: EnvSecrets, session_file: Path | None = None) -> None:
        self.api_key = secrets.kite_api_key.strip()
        self.api_secret = secrets.kite_api_secret.strip()
        self.session_file = session_file or (PROJECT_ROOT / "data" / "kite_session.json")
        self.kite = KiteConnect(api_key=self.api_key) if self.api_key else None

    def get_login_url(self) -> str | None:
        if not self.kite:
            return None
        return self.kite.login_url()

    def exchange_request_token(self, request_token: str) -> str:
        if not self.kite or not self.api_secret:
            raise ValueError("KITE_API_KEY and KITE_API_SECRET must be set in .env")
        session_data = self.kite.generate_session(request_token.strip(), api_secret=self.api_secret)
        access_token = str(session_data["access_token"])
        self.kite.set_access_token(access_token)
        self.session_file.parent.mkdir(parents=True, exist_ok=True)
        self.session_file.write_text(
            json.dumps(
                {
                    "access_token": access_token,
                    "created_date_ist": datetime.now(IST).strftime("%Y-%m-%d"),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return access_token

    def _load_valid_token(self) -> bool:
        if not self.kite or not self.session_file.exists():
            return False
        try:
            data = json.loads(self.session_file.read_text(encoding="utf-8"))
            token = data.get("access_token")
            if not token:
                return False
            self.kite.set_access_token(token)
            self.kite.profile()  # Lightweight check that daily token is still active
            return True
        except Exception as exc:
            logger.info("Kite session token missing or expired: %s", exc)
            return False

    def sync_holdings_to_db(self, db: DatabaseManager) -> tuple[bool, str | None]:
        """
        Updates is_held, held_qty, and avg_buy_price in watchlist_state.
        Returns (authenticated: bool, login_url_if_needed: str | None).
        """
        if not self.kite:
            return False, None

        if not self._load_valid_token():
            return False, self.get_login_url()

        try:
            holdings = self.kite.holdings()
        except Exception as exc:
            logger.warning("Failed fetching Kite holdings: %s", exc)
            return False, self.get_login_url()

        held_map: dict[str, tuple[int, float]] = {}
        for h in holdings:
            symbol = str(h.get("tradingsymbol", "")).strip().upper()
            qty = int(h.get("quantity", 0)) + int(h.get("t1_quantity", 0))
            avg_price = float(h.get("average_price", 0.0))
            if symbol and qty > 0:
                held_map[symbol] = (qty, avg_price)

        now = datetime.now(IST).isoformat()
        with db.connect() as conn:
            rows = conn.execute("SELECT symbol FROM watchlist_state").fetchall()
            for row in rows:
                sym = row["symbol"]
                if sym in held_map:
                    qty, avg_p = held_map[sym]
                    conn.execute(
                        """
                        UPDATE watchlist_state
                        SET is_held = 1, held_qty = ?, avg_buy_price = ?, updated_at = ?
                        WHERE symbol = ?
                        """,
                        (qty, avg_p, now, sym),
                    )
                else:
                    conn.execute(
                        """
                        UPDATE watchlist_state
                        SET is_held = 0, held_qty = 0, avg_buy_price = 0.0, updated_at = ?
                        WHERE symbol = ?
                        """,
                        (now, sym),
                    )

        return True, None