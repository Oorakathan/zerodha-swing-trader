from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolves to D:\projs\zerodha-swing-trader on Windows and ~/kiteswing-sentinel on Ubuntu
PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]


class AppConfig(BaseModel):
    name: str = "KiteSwing Sentinel"
    timezone: str = "Asia/Kolkata"
    dry_run: bool = True
    log_level: str = "INFO"


class ScheduleConfig(BaseModel):
    pre_market_time: str = "08:45"
    market_open_time: str = "09:30"
    market_close_time: str = "15:30"
    intraday_interval_minutes: int = 30
    post_market_time: str = "18:30"


class LLMConfig(BaseModel):
    provider: Literal["gemini", "ollama"] = "gemini"
    primary_model: str = "gemini-3.8-flash"
    fallback_model: str = "gemini-3.5-flash-lite"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    timeout_seconds: int = 20
    max_retries: int = 2


class StrategyConfig(BaseModel):
    ema_fast: int = 20
    ema_mid: int = 50
    ema_slow: int = 200
    rsi_period: int = 14
    rsi_entry_min: float = 40.0
    rsi_entry_max: float = 62.0
    adx_min_trend: float = 20.0
    atr_period: int = 14
    atr_sl_multiplier: float = 1.5
    atr_target_multiplier: float = 3.0
    volume_spike_multiplier: float = 1.2


class AlertsConfig(BaseModel):
    buy_cooldown_hours: int = 24
    risk_cooldown_hours: int = 4
    price_move_retrigger_pct: float = 3.0


class RuntimeConfig(BaseModel):
    app: AppConfig = Field(default_factory=AppConfig)
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    strategy: StrategyConfig = Field(default_factory=StrategyConfig)
    alerts: AlertsConfig = Field(default_factory=AlertsConfig)


class EnvSecrets(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    kite_api_key: str = ""
    kite_api_secret: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""


class WatchlistEntry(BaseModel):
    symbol: str
    company_name: str
    bse_code: str | None = None
    sector: str | None = None
    active: bool = True

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not re.match(r"^[A-Z0-9&-]+$", cleaned):
            raise ValueError(f"Invalid NSE symbol format: {value}")
        return cleaned


def load_runtime_config(config_path: Path | None = None) -> RuntimeConfig:
    path = config_path or (PROJECT_ROOT / "config" / "config.yaml")
    if not path.exists():
        return RuntimeConfig()
    with path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    return RuntimeConfig.model_validate(raw)


def load_watchlist_file(watchlist_path: Path | None = None) -> list[WatchlistEntry]:
    path = watchlist_path or (PROJECT_ROOT / "config" / "watchlist.json")
    if not path.exists():
        raise FileNotFoundError(f"Watchlist file not found at {path}")
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    items = raw.get("watchlist", [])
    return [WatchlistEntry.model_validate(item) for item in items]