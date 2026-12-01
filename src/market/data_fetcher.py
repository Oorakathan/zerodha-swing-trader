from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MarketCandleBundle:
    symbol: str
    daily: pd.DataFrame
    hourly: pd.DataFrame


def _normalize_yf_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = out.columns.get_level_values(0)
    out = out.rename(columns=str.lower)
    required = {"open", "high", "low", "close", "volume"}
    if not required.issubset(set(out.columns)):
        return pd.DataFrame()
    out = out[["open", "high", "low", "close", "volume"]].dropna(subset=["close"])
    out = out[out["close"] > 0]
    if out.index.tz is None:
        out.index = out.index.tz_localize("UTC").tz_convert("Asia/Kolkata")
    else:
        out.index = out.index.tz_convert("Asia/Kolkata")
    return out.sort_index()


def fetch_ohlcv_bundle(
    symbol: str,
    is_bootstrapped: bool = True,
    max_retries: int = 3,
) -> MarketCandleBundle | None:
    """
    Fetches 1d and 1h OHLCV candles from Yahoo Finance (<SYMBOL>.NS).
    Uses wider lookback when bootstrapping a newly added watchlist ticker (BR-008).
    """
    yf_ticker = f"{symbol}.NS"
    daily_period = "1y" if not is_bootstrapped else "300d"
    hourly_period = "60d" if not is_bootstrapped else "30d"

    for attempt in range(1, max_retries + 1):
        try:
            daily_raw = yf.download(
                tickers=yf_ticker,
                period=daily_period,
                interval="1d",
                progress=False,
                auto_adjust=True,
                threads=False,
            )
            hourly_raw = yf.download(
                tickers=yf_ticker,
                period=hourly_period,
                interval="1h",
                progress=False,
                auto_adjust=True,
                threads=False,
            )
            daily_df = _normalize_yf_df(daily_raw)
            hourly_df = _normalize_yf_df(hourly_raw)

            if len(daily_df) < 55:
                logger.warning(
                    "Insufficient daily candles for %s (got %d rows, attempt %d/%d)",
                    symbol,
                    len(daily_df),
                    attempt,
                    max_retries,
                )
            else:
                return MarketCandleBundle(
                    symbol=symbol,
                    daily=daily_df,
                    hourly=hourly_df,
                )
        except Exception as exc:
            logger.warning(
                "OHLCV fetch error for %s (attempt %d/%d): %s",
                symbol,
                attempt,
                max_retries,
                exc,
            )
        if attempt < max_retries:
            time.sleep(2**attempt)

    return None