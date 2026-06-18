from __future__ import annotations

import os
from pathlib import Path
from typing import List

try:
    from dotenv import load_dotenv
except Exception:  # pragma: no cover
    load_dotenv = None

if load_dotenv:
    load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[1]


def _bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


class Settings:
    app_name: str = os.getenv("APP_NAME", "Indian Market AI Agent")
    # In development Next.js may run on 3000, 3001, 3002, or a LAN URL.
    # Keep explicit origins for production, and use a localhost regex for dev.
    cors_origins: List[str] = [
        item.strip()
        for item in os.getenv(
            "BACKEND_CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001",
        ).split(",")
        if item.strip()
    ]
    cors_allow_origin_regex: str | None = os.getenv(
        "BACKEND_CORS_ALLOW_ORIGIN_REGEX",
        r"https?://(localhost|127\.0\.0\.1|10\.[0-9]+\.[0-9]+\.[0-9]+|172\.(1[6-9]|2[0-9]|3[0-1])\.[0-9]+\.[0-9]+|192\.168\.[0-9]+\.[0-9]+):[0-9]+",
    ) or None
    database_path: str = os.getenv("DATABASE_PATH", str(BASE_DIR / "market_ai.sqlite3"))
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
    yfinance_interval: str = os.getenv("YFINANCE_INTERVAL", "1d")
    yfinance_timeout: int = _int("YFINANCE_TIMEOUT", 60)
    yfinance_retries: int = _int("YFINANCE_RETRIES", 3)
    yfinance_retry_sleep_seconds: int = _int("YFINANCE_RETRY_SLEEP_SECONDS", 4)
    yfinance_use_curl_cffi: bool = _bool(os.getenv("YFINANCE_USE_CURL_CFFI"), True)
    # Keep this false by default so NSE and BSE stay honest.
    # If Yahoo has no BSE data for a symbol and you only want a chart placeholder, set it to true.
    yfinance_bse_fallback_to_nse: bool = _bool(os.getenv("YFINANCE_BSE_FALLBACK_TO_NSE"), False)
    default_history_years: int = _int("DEFAULT_HISTORY_YEARS", 3)
    auto_update_enabled: bool = _bool(os.getenv("AUTO_UPDATE_ENABLED"), True)
    update_timezone: str = os.getenv("UPDATE_TIMEZONE", "Asia/Kolkata")
    daily_update_hour: int = _int("DAILY_UPDATE_HOUR", 18)
    daily_update_minute: int = _int("DAILY_UPDATE_MINUTE", 5)
    yfinance_overlap_days: int = _int("YFINANCE_OVERLAP_DAYS", 10)
    ollama_timeout_seconds: int = _int("OLLAMA_TIMEOUT_SECONDS", 12)
    ollama_enabled: bool = _bool(os.getenv("OLLAMA_ENABLED"), True)


settings = Settings()
