from __future__ import annotations

import hashlib
import logging
import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo

import feedparser
import httpx
from pydantic import BaseModel

from src.db.database import DatabaseManager

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")


class NewsItem(BaseModel):
    item_hash: str
    symbol: str
    source_name: str
    title: str
    url: str
    published_at: str
    is_new: bool = False


def _normalize_tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    stopwords = {"the", "a", "an", "in", "on", "of", "for", "to", "and", "ltd", "limited", "stock", "share", "shares"}
    return {w for w in words if w not in stopwords and len(w) > 1}


def _is_similar(title_a: str, title_b: str, threshold: float = 0.75) -> bool:
    tokens_a = _normalize_tokens(title_a)
    tokens_b = _normalize_tokens(title_b)
    if not tokens_a or not tokens_b:
        return False
    overlap = len(tokens_a & tokens_b) / min(len(tokens_a), len(tokens_b))
    return overlap >= threshold


def _parse_pub_date(entry: dict, fallback: datetime) -> datetime:
    raw_date = entry.get("published") or entry.get("updated")
    if not raw_date:
        return fallback
    try:
        dt = parsedate_to_datetime(raw_date)
        return dt.astimezone(IST) if dt.tzinfo else dt.replace(tzinfo=IST)
    except Exception:
        return fallback


def fetch_recent_news(
    db: DatabaseManager,
    symbol: str,
    company_name: str,
    lookback_hours: int = 72,
    max_items: int = 12,
) -> list[NewsItem]:
    """
    Fetches recent company news from Google News India RSS, deduplicates similar
    headlines (FEAT-004), and persists unseen items to SQLite.
    """
    now = datetime.now(IST)
    cutoff = now - timedelta(hours=lookback_hours)

    clean_company = re.sub(r"\b(limited|ltd\.?)\b", "", company_name, flags=re.IGNORECASE).strip()
    query = quote_plus(f'"{clean_company}" OR "{symbol}" stock India')
    rss_url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"

    try:
        resp = httpx.get(
            rss_url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; KiteSwingSentinel/1.0)"},
            timeout=15.0,
            follow_redirects=True,
        )
        resp.raise_for_status()
        parsed = feedparser.parse(resp.text)
    except Exception as exc:
        logger.warning("RSS news fetch failed for %s: %s", symbol, exc)
        return []

    accepted_titles: list[str] = []
    results: list[NewsItem] = []

    with db.connect() as conn:
        for entry in parsed.entries:
            raw_title = str(entry.get("title") or "").strip()
            if not raw_title:
                continue

            # Google News titles typically end with " - Source Name"
            if " - " in raw_title:
                title, source_name = raw_title.rsplit(" - ", 1)
            else:
                title, source_name = raw_title, "Google News"

            pub_dt = _parse_pub_date(entry, now)
            if pub_dt < cutoff:
                continue

            if any(_is_similar(title, prev) for prev in accepted_titles):
                continue
            accepted_titles.append(title)

            digest = hashlib.sha256(f"{symbol}|NEWS|{title.lower()}".encode("utf-8")).hexdigest()
            exists = conn.execute(
                "SELECT 1 FROM news_and_filings WHERE item_hash = ?", (digest,)
            ).fetchone()
            is_new = exists is None

            link = str(entry.get("link") or "").strip()
            if is_new:
                conn.execute(
                    """
                    INSERT INTO news_and_filings (
                        item_hash, symbol, source_type, source_name,
                        title, url, published_at, fetched_at
                    ) VALUES (?, ?, 'NEWS_RSS', ?, ?, ?, ?, ?)
                    """,
                    (digest, symbol, source_name.strip(), title.strip(), link, pub_dt.isoformat(), now.isoformat()),
                )

            results.append(
                NewsItem(
                    item_hash=digest,
                    symbol=symbol,
                    source_name=source_name.strip(),
                    title=title.strip(),
                    url=link,
                    published_at=pub_dt.isoformat(),
                    is_new=is_new,
                )
            )
            if len(results) >= max_items:
                break

    return results