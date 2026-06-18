from __future__ import annotations

import contextlib
import io
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from app.config import settings


@dataclass
class HistoryResult:
    ticker: str
    rows: List[Dict[str, Any]]
    ok: bool
    error: Optional[str] = None
    attempts: int = 0
    method: Optional[str] = None


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [col[0] if isinstance(col, tuple) else col for col in df.columns]
    return df


def _to_float(value: Any) -> Optional[float]:
    try:
        if pd.isna(value):
            return None
        return float(value)
    except Exception:
        return None


def _frame_to_rows(df: pd.DataFrame) -> List[Dict[str, Any]]:
    if df is None or df.empty:
        return []
    df = _flatten_columns(df).reset_index()
    date_col = "Date" if "Date" in df.columns else df.columns[0]
    rows: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        raw_date = row[date_col]
        if isinstance(raw_date, pd.Timestamp):
            trade_date = raw_date.date().isoformat()
        elif isinstance(raw_date, datetime):
            trade_date = raw_date.date().isoformat()
        else:
            trade_date = str(raw_date)[:10]
        close = _to_float(row.get("Close"))
        if close is None:
            continue
        rows.append(
            {
                "trade_date": trade_date,
                "open": _to_float(row.get("Open")),
                "high": _to_float(row.get("High")),
                "low": _to_float(row.get("Low")),
                "close": close,
                "adj_close": _to_float(row.get("Adj Close")) or close,
                "volume": _to_float(row.get("Volume")) or 0,
            }
        )
    # Remove duplicate dates defensively.
    by_date: Dict[str, Dict[str, Any]] = {r["trade_date"]: r for r in rows}
    return [by_date[d] for d in sorted(by_date)]


def _make_session() -> Any:
    """Return a browser-like session when curl_cffi is available.

    This helps with Yahoo blocking/rate-limit behaviour that often surfaces as
    YFTzMissingError, even for valid tickers.
    """
    if not settings.yfinance_use_curl_cffi:
        return None
    try:
        from curl_cffi import requests as curl_requests  # type: ignore

        return curl_requests.Session(impersonate="chrome")
    except Exception:
        return None


def _silent_call(func, *args, **kwargs) -> Tuple[pd.DataFrame, str]:
    """Call yfinance while capturing its noisy stderr/stdout messages."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
        df = func(*args, **kwargs)
    return df, buffer.getvalue().strip()


def _download_with_yf_download(yf: Any, ticker: str, start: date, end: date, interval: str, session: Any) -> Tuple[List[Dict[str, Any]], str]:
    kwargs = {
        "tickers": ticker,
        "start": start.isoformat(),
        "end": (end + timedelta(days=1)).isoformat(),
        "interval": interval,
        "auto_adjust": False,
        "progress": False,
        "threads": False,
        "ignore_tz": True,
        "timeout": settings.yfinance_timeout,
    }
    if session is not None:
        kwargs["session"] = session
    try:
        df, captured = _silent_call(yf.download, **kwargs)
    except TypeError:
        # Older yfinance versions may not accept one of the newer kwargs.
        kwargs.pop("session", None)
        kwargs.pop("ignore_tz", None)
        kwargs.pop("timeout", None)
        df, captured = _silent_call(yf.download, **kwargs)
    return _frame_to_rows(df), captured


def _download_with_ticker_history(yf: Any, ticker: str, start: date, end: date, interval: str, session: Any) -> Tuple[List[Dict[str, Any]], str]:
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
            t = yf.Ticker(ticker, session=session) if session is not None else yf.Ticker(ticker)
            df = t.history(
                start=start.isoformat(),
                end=(end + timedelta(days=1)).isoformat(),
                interval=interval,
                auto_adjust=False,
                timeout=settings.yfinance_timeout,
            )
    except TypeError:
        with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
            t = yf.Ticker(ticker)
            df = t.history(
                start=start.isoformat(),
                end=(end + timedelta(days=1)).isoformat(),
                interval=interval,
                auto_adjust=False,
            )
    return _frame_to_rows(df), buffer.getvalue().strip()


def fetch_history_result(ticker: str, start: date, end: date, interval: str | None = None) -> HistoryResult:
    try:
        import yfinance as yf
    except Exception as exc:
        return HistoryResult(
            ticker=ticker,
            rows=[],
            ok=False,
            error="yfinance is not installed. Run: pip install -r requirements.txt",
        )

    interval = interval or settings.yfinance_interval
    session = _make_session()
    errors: List[str] = []
    attempts = max(1, settings.yfinance_retries)

    for attempt in range(1, attempts + 1):
        try:
            rows, captured = _download_with_yf_download(yf, ticker, start, end, interval, session)
            if rows:
                return HistoryResult(ticker=ticker, rows=rows, ok=True, attempts=attempt, method="yf.download")
            if captured:
                errors.append(captured[-600:])
        except Exception as exc:
            errors.append(f"yf.download: {type(exc).__name__}: {exc}")

        try:
            rows, captured = _download_with_ticker_history(yf, ticker, start, end, interval, session)
            if rows:
                return HistoryResult(ticker=ticker, rows=rows, ok=True, attempts=attempt, method="Ticker.history")
            if captured:
                errors.append(captured[-600:])
        except Exception as exc:
            errors.append(f"Ticker.history: {type(exc).__name__}: {exc}")

        if attempt < attempts:
            time.sleep(max(0, settings.yfinance_retry_sleep_seconds))

    clean_error = " | ".join(e for e in errors if e) or "No rows returned by Yahoo Finance"
    return HistoryResult(ticker=ticker, rows=[], ok=False, error=clean_error[-1200:], attempts=attempts)


def fetch_history(ticker: str, start: date, end: date, interval: str | None = None) -> List[Dict[str, Any]]:
    result = fetch_history_result(ticker, start=start, end=end, interval=interval)
    if not result.ok:
        raise RuntimeError(result.error or "Failed to fetch data")
    return result.rows
