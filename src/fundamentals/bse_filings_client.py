from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
from pydantic import BaseModel

from src.db.database import DatabaseManager

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")


class FilingItem(BaseModel):
    item_hash: str
    symbol: str
    title: str
    category: str
    published_at: str
    pdf_url: str | None = None
    is_new: bool = False


def fetch_bse_announcements(
    db: DatabaseManager,
    symbol: str,
    bse_code: str | None,
    lookback_days: int = 3,
) -> list[FilingItem]:
    """Fetches recent BSE corporate filings and persists unseen ones to SQLite."""
    if not bse_code:
        return []

    now = datetime.now(IST)
    from_date = (now - timedelta(days=lookback_days)).strftime("%Y%m%d")
    to_date = now.strftime("%Y%m%d")

    url = "https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w"
    params = {
        "pageno": "1",
        "strCat": "-1",
        "strPrevDate": from_date,
        "strScrip": bse_code.strip(),
        "strSearch": "P",
        "strToDate": to_date,
        "strType": "C",
        "subcategory": "-1",
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://www.bseindia.com/",
        "Accept": "application/json",
    }

    try:
        resp = httpx.get(url, params=params, headers=headers, timeout=15.0)
        resp.raise_for_status()
        payload = resp.json()
        rows = payload.get("Table", []) if isinstance(payload, dict) else []
    except Exception as exc:
        logger.warning("BSE announcements fetch failed for %s (%s): %s", symbol, bse_code, exc)
        return []

    items: list[FilingItem] = []
    with db.connect() as conn:
        for row in rows[:10]:
            headline = str(row.get("NEWSSUB") or row.get("HEADLINE") or "").strip()
            if not headline:
                continue
            category = str(row.get("CATEGORYNAME") or "Corporate Announcement").strip()
            pub_dt = str(row.get("NEWS_DT") or now.isoformat()).strip()
            att_name = str(row.get("ATTACHMENTNAME") or "").strip()
            pdf_url = (
                f"https://www.bseindia.com/xml-data/corpfiling/AttachLive/{att_name}"
                if att_name
                else None
            )
            digest = hashlib.sha256(f"{symbol}|BSE|{headline.lower()}".encode("utf-8")).hexdigest()

            exists = conn.execute(
                "SELECT 1 FROM news_and_filings WHERE item_hash = ?", (digest,)
            ).fetchone()
            is_new = exists is None
            if is_new:
                conn.execute(
                    """
                    INSERT INTO news_and_filings (
                        item_hash, symbol, source_type, source_name,
                        title, url, published_at, fetched_at
                    ) VALUES (?, ?, 'BSE_FILING', ?, ?, ?, ?, ?)
                    """,
                    (digest, symbol, f"BSE ({category})", headline, pdf_url, pub_dt, now.isoformat()),
                )

            items.append(
                FilingItem(
                    item_hash=digest,
                    symbol=symbol,
                    title=headline,
                    category=category,
                    published_at=pub_dt,
                    pdf_url=pdf_url,
                    is_new=is_new,
                )
            )

    return items