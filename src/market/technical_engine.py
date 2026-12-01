from __future__ import annotations

from datetime import datetime
from typing import Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel

from src.config_loader import StrategyConfig

SetupType = Literal["BULLISH_ENTRY", "EXIT_WARNING", "PROFIT_TAKE", "NEUTRAL"]


class TechnicalReport(BaseModel):
    symbol: str
    timestamp_ist: datetime
    close_price: float
    ema_20: float
    ema_50: float
    ema_200: float | None
    rsi_14: float
    macd: float
    macd_signal: float
    adx_14: float
    atr_14: float
    volume_ratio: float
    setup_type: SetupType
    suggested_entry: float | None = None
    stop_loss: float | None = None
    target_price: float | None = None
    rationale: list[str]


def _compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.fillna(50.0)


def _compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()


def _compute_adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    up_move = df["high"].diff()
    down_move = -df["low"].diff()
    plus_dm = pd.Series(
        np.where((up_move > down_move) & (up_move > 0), up_move, 0.0),
        index=df.index,
    )
    minus_dm = pd.Series(
        np.where((down_move > up_move) & (down_move > 0), down_move, 0.0),
        index=df.index,
    )
    atr = _compute_atr(df, period).replace(0.0, np.nan)
    plus_di = 100.0 * (plus_dm.ewm(alpha=1 / period, min_periods=period, adjust=False).mean() / atr)
    minus_di = 100.0 * (minus_dm.ewm(alpha=1 / period, min_periods=period, adjust=False).mean() / atr)
    dx = (100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0.0, np.nan)).fillna(0.0)
    return dx.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()


def evaluate_technicals(
    symbol: str,
    daily_df: pd.DataFrame,
    hourly_df: pd.DataFrame | None,
    cfg: StrategyConfig,
    is_held: bool = False,
) -> TechnicalReport:
    if len(daily_df) < max(cfg.ema_mid + 5, 55):
        raise ValueError(f"Insufficient daily bars for {symbol}: {len(daily_df)}")

    df = daily_df.copy()

    # If intraday hourly bar is fresher than daily close, update latest close & volume context
    latest_ts: datetime = df.index[-1].to_pydatetime()
    if hourly_df is not None and not hourly_df.empty and hourly_df.index[-1] > df.index[-1]:
        latest_hourly = hourly_df.iloc[-1]
        latest_ts = hourly_df.index[-1].to_pydatetime()
        df.iloc[-1, df.columns.get_loc("close")] = float(latest_hourly["close"])
        df.iloc[-1, df.columns.get_loc("high")] = max(float(df["high"].iloc[-1]), float(latest_hourly["high"]))
        df.iloc[-1, df.columns.get_loc("low")] = min(float(df["low"].iloc[-1]), float(latest_hourly["low"]))

    df["ema_fast"] = df["close"].ewm(span=cfg.ema_fast, adjust=False).mean()
    df["ema_mid"] = df["close"].ewm(span=cfg.ema_mid, adjust=False).mean()
    df["ema_slow"] = (
        df["close"].ewm(span=cfg.ema_slow, adjust=False).mean()
        if len(df) >= cfg.ema_slow
        else np.nan
    )
    df["rsi"] = _compute_rsi(df["close"], cfg.rsi_period)
    ema_12 = df["close"].ewm(span=12, adjust=False).mean()
    ema_26 = df["close"].ewm(span=26, adjust=False).mean()
    df["macd"] = ema_12 - ema_26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["adx"] = _compute_adx(df, 14)
    df["atr"] = _compute_atr(df, cfg.atr_period)
    df["vol_sma"] = df["volume"].rolling(20, min_periods=5).mean()

    curr = df.iloc[-1]
    prev = df.iloc[-2]

    close_price = round(float(curr["close"]), 2)
    ema_20 = round(float(curr["ema_fast"]), 2)
    ema_50 = round(float(curr["ema_mid"]), 2)
    ema_200 = round(float(curr["ema_slow"]), 2) if pd.notna(curr["ema_slow"]) else None
    rsi_14 = round(float(curr["rsi"]), 2)
    prev_rsi = float(prev["rsi"])
    macd = round(float(curr["macd"]), 2)
    macd_signal = round(float(curr["macd_signal"]), 2)
    prev_macd = float(prev["macd"])
    prev_macd_signal = float(prev["macd_signal"])
    adx_14 = round(float(curr["adx"]), 2)
    atr_14 = round(float(curr["atr"]), 2)
    vol_sma = float(curr["vol_sma"]) if pd.notna(curr["vol_sma"]) and curr["vol_sma"] > 0 else 1.0
    volume_ratio = round(float(curr["volume"]) / vol_sma, 2)

    rationale: list[str] = []
    setup_type: SetupType = "NEUTRAL"
    suggested_entry: float | None = None
    stop_loss: float | None = None
    target_price: float | None = None

    # BR-004: Held position exit / profit-take checks take priority when holding CNC shares
    if is_held:
        if close_price < ema_20 and volume_ratio >= 1.3:
            setup_type = "EXIT_WARNING"
            rationale.append(
                f"Close ({close_price}) broke below 20-EMA ({ema_20}) on heavy volume ({volume_ratio}x avg)."
            )
        elif rsi_14 >= 75.0 and close_price < float(curr["open"]):
            setup_type = "PROFIT_TAKE"
            rationale.append(
                f"Overbought RSI ({rsi_14}) with bearish daily candle; consider partial profit booking."
            )

    # BR-002 & BR-003: Swing Bullish Entry Setup
    if setup_type == "NEUTRAL":
        trend_aligned = (close_price > ema_50) and (ema_20 >= ema_50) and (adx_14 >= cfg.adx_min_trend)
        rsi_pullback_turn = (cfg.rsi_entry_min <= rsi_14 <= cfg.rsi_entry_max) and (rsi_14 > prev_rsi)
        macd_bull_cross = (prev_macd <= prev_macd_signal) and (macd > macd_signal) and (
            volume_ratio >= cfg.volume_spike_multiplier
        )

        if trend_aligned and (rsi_pullback_turn or macd_bull_cross):
            setup_type = "BULLISH_ENTRY"
            suggested_entry = close_price
            stop_loss = round(max(0.05, suggested_entry - cfg.atr_sl_multiplier * atr_14), 2)
            target_price = round(suggested_entry + cfg.atr_target_multiplier * atr_14, 2)
            rationale.append(
                f"Uptrend intact: Close {close_price} > 50-EMA {ema_50}, 20-EMA {ema_20} >= 50-EMA, ADX {adx_14}."
            )
            if rsi_pullback_turn:
                rationale.append(f"RSI turning up from pullback ({prev_rsi:.1f} -> {rsi_14:.1f}).")
            if macd_bull_cross:
                rationale.append(f"Bullish MACD crossover with {volume_ratio}x volume confirmation.")

    if not rationale:
        rationale.append(
            f"No active trigger: Close {close_price}, 20-EMA {ema_20}, 50-EMA {ema_50}, RSI {rsi_14}, ADX {adx_14}."
        )

    return TechnicalReport(
        symbol=symbol,
        timestamp_ist=latest_ts,
        close_price=close_price,
        ema_20=ema_20,
        ema_50=ema_50,
        ema_200=ema_200,
        rsi_14=rsi_14,
        macd=macd,
        macd_signal=macd_signal,
        adx_14=adx_14,
        atr_14=atr_14,
        volume_ratio=volume_ratio,
        setup_type=setup_type,
        suggested_entry=suggested_entry,
        stop_loss=stop_loss,
        target_price=target_price,
        rationale=rationale,
    )