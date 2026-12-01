from __future__ import annotations

import json
import logging
import re
import time
from datetime import datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel

from src.db.database import DatabaseManager

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")
HealthStatus = Literal["STRONG", "MODERATE", "WEAK"]


class FundamentalReport(BaseModel):
    symbol: str
    pe_ratio: float | None = None
    roce: float | None = None
    roe: float | None = None
    debt_to_equity: float | None = None
    sales_growth_yoy: float | None = None
    profit_growth_yoy: float | None = None
    promoter_holding: float | None = None
    promoter_pledge: float | None = None
    health_status: HealthStatus = "MODERATE"
    red_flags: list[str] = []
    is_stale: bool = False


def _parse_float(text: str | None) -> float | None:
    if not text:
        return None
    cleaned = re.sub(r"[^\d.\-]", "", text.replace(",", ""))
    try:
        return float(cleaned) if cleaned not in ("", "-", ".") else None
    except ValueError:
        return None


def evaluate_fundamental_health(
    metrics: dict[str, float | None],
    sector: str | None = None,
) -> tuple[HealthStatus, list[str]]:
    """Applies BR-005 deterministic fundamental quality rules."""
    flags: list[str] = []
    is_financial = (sector or "").strip().lower() in {"banking", "bank", "nbfc", "finance", "financials"}

    de = metrics.get("debt_to_equity")
    pledge = metrics.get("promoter_pledge")
    roce = metrics.get("roce")
    profit_g = metrics.get("profit_growth_yoy")

    if not is_financial and de is not None and de > 1.5:
        flags.append(f"High Debt-to-Equity ({de:.2f} > 1.50)")
    if pledge is not None and pledge > 15.0:
        flags.append(f"Elevated Promoter Pledge ({pledge:.1f}% > 15%)")
    if profit_g is not None and profit_g < -15.0:
        flags.append(f"Sharp YoY Profit Contraction ({profit_g:.1f}%)")

    if flags:
        return "WEAK", flags
    if (roce is not None and roce >= 15.0) and (profit_g is None or profit_g >= 5.0):
        return "STRONG", []
    return "MODERATE", []


def parse_screener_html(symbol: str, html: str, sector: str | None = None) -> FundamentalReport:
    soup = BeautifulSoup(html, "html.parser")
    metrics: dict[str, float | None] = {
        "pe_ratio": None,
        "roce": None,
        "roe": None,
        "debt_to_equity": None,
        "sales_growth_yoy": None,
        "profit_growth_yoy": None,
        "promoter_holding": None,
        "promoter_pledge": None,
    }

    # Parse top ratios list (#top-ratios li)
    for li in soup.select("#top-ratios li"):
        name_el = li.select_one(".name")
        val_el = li.select_one(".number")
        if not name_el or not val_el:
            continue
        label = name_el.get_text(" ", strip=True).lower()
        val = _parse_float(val_el.get_text(" ", strip=True))
        if "stock p/e" in label:
            metrics["pe_ratio"] = val
        elif "roce" in label:
            metrics["roce"] = val
        elif "roe" in label:
            metrics["roe"] = val
        elif "debt to equity" in label:
            metrics["debt_to_equity"] = val

    # Parse Compounded Sales & Profit Growth (TTM / Recent)
    for table in soup.select("table.ranges-table"):
        header = table.find("th")
        if not header:
            continue
        title = header.get_text(" ", strip=True).lower()
        rows = table.find_all("tr")
        ttm_val = None
        for row in rows:
            cells = [c.get_text(" ", strip=True) for c in row.find_all("td")]
            if len(cells) == 2 and ("ttm" in cells[0].lower() or "3 years" in cells[0].lower()):
                ttm_val = _parse_float(cells[1])
                if "ttm" in cells[0].lower():
                    break
        if "compounded sales growth" in title:
            metrics["sales_growth_yoy"] = ttm_val
        elif "compounded profit growth" in title:
            metrics["profit_growth_yoy"] = ttm_val

    # Parse Shareholding table for Promoters & Pledge
    sh_section = soup.select_one("#shareholding")
    if sh_section:
        for row in sh_section.select("tr"):
            cells = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
            if len(cells) >= 2:
                row_label = cells[0].lower()
                latest_val = _parse_float(cells[-1])
                if row_label.startswith("promoters"):
                    metrics["promoter_holding"] = latest_val
                elif "pledged" in row_label:
                    metrics["promoter_pledge"] = latest_val

    health, flags = evaluate_fundamental_health(metrics, sector=sector)
    return FundamentalReport(
        symbol=symbol,
        health_status=health,
        red_flags=flags,
        **metrics,
    )


def get_fundamentals(
    db: DatabaseManager,
    symbol: str,
    sector: str | None = None,
    force_refresh: bool = False,
) -> FundamentalReport:
    """
    Returns cached Screener.in fundamentals if <24h old; otherwise fetches politely
    with fallback to stale SQLite cache on network/HTML failure.
    """
    now = datetime.now(IST)
    cached_row = None
    with db.connect() as conn:
        cached_row = conn.execute(
            "SELECT * FROM fundamentals WHERE symbol = ?", (symbol,)
        ).fetchone()

    if cached_row and not force_refresh:
        fetched_at = datetime.fromisoformat(cached_row["fetched_at"])
        if now - fetched_at < timedelta(hours=24):
            raw = json.loads(cached_row["raw_json"])
            return FundamentalReport.model_validate(raw)

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    }
    urls = [
        f"https://www.screener.in/company/{symbol}/consolidated/",
        f"https://www.screener.in/company/{symbol}/",
    ]

    for url in urls:
        try:
            time.sleep(2.0)  # Polite rate-limit per Integration Spec
            resp = httpx.get(url, headers=headers, timeout=15.0, follow_redirects=True)
            if resp.status_code == 200 and "top-ratios" in resp.text:
                report = parse_screener_html(symbol, resp.text, sector=sector)
                # Ensure consolidated page actually has numbers; fallback to standalone if blank
                if report.pe_ratio is None and report.roce is None and url.endswith("/consolidated/"):
                    continue
                with db.connect() as conn:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO fundamentals (
                            symbol, pe_ratio, roce, roe, debt_to_equity,
                            sales_growth_yoy, profit_growth_yoy,
                            promoter_holding, promoter_pledge,
                            health_status, raw_json, fetched_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            symbol,
                            report.pe_ratio,
                            report.roce,
                            report.roe,
                            report.debt_to_equity,
                            report.sales_growth_yoy,
                            report.profit_growth_yoy,
                            report.promoter_holding,
                            report.promoter_pledge,
                            report.health_status,
                            report.model_dump_json(),
                            now.isoformat(),
                        ),
                    )
                return report
        except Exception as exc:
            logger.warning("Screener fetch failed for %s (%s): %s", symbol, url, exc)

    if cached_row:
        raw = json.loads(cached_row["raw_json"])
        report = FundamentalReport.model_validate(raw)
        report.is_stale = True
        return report

    return FundamentalReport(symbol=symbol, health_status="MODERATE", is_stale=True)