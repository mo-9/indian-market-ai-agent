from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from app.db import fetch_all, get_conn

TRADING_DAYS = {
    "1m": 21,
    "3m": 63,
    "6m": 126,
    "1y": 252,
    "3y": 756,
}


def _safe_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        f = float(value)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except Exception:
        return None


def _return_at(series: pd.Series, days: int) -> Optional[float]:
    series = series.dropna()
    if len(series) < 2:
        return None
    last = float(series.iloc[-1])
    if len(series) > days:
        base = float(series.iloc[-days - 1])
    else:
        base = float(series.iloc[0])
    if base <= 0:
        return None
    return (last / base - 1.0) * 100.0


def rsi(close: pd.Series, period: int = 14) -> Optional[float]:
    close = close.dropna().astype(float)
    if len(close) < period + 1:
        return None
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    value = 100 - (100 / (1 + rs.iloc[-1]))
    return _safe_float(value)


def max_drawdown(close: pd.Series) -> Optional[float]:
    close = close.dropna().astype(float)
    if close.empty:
        return None
    running_max = close.cummax()
    drawdowns = close / running_max - 1.0
    return _safe_float(drawdowns.min() * 100.0)


def compute_stock_metrics(price_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not price_rows:
        return {}
    df = pd.DataFrame(price_rows).sort_values("trade_date")
    close_col = "adj_close" if "adj_close" in df.columns and df["adj_close"].notna().any() else "close"
    close = pd.to_numeric(df[close_col], errors="coerce")
    volume = pd.to_numeric(df.get("volume", pd.Series(dtype=float)), errors="coerce")
    if close.dropna().empty:
        return {}

    last_close = _safe_float(close.dropna().iloc[-1])
    last_date = str(df["trade_date"].iloc[-1])
    one_year_close = close.dropna().tail(TRADING_DAYS["1y"])
    daily_returns = one_year_close.pct_change().dropna()
    volatility = None
    if len(daily_returns) > 20:
        volatility = _safe_float(daily_returns.std() * math.sqrt(252) * 100.0)

    sma_50 = _safe_float(close.tail(50).mean()) if len(close.dropna()) >= 20 else None
    sma_200 = _safe_float(close.tail(200).mean()) if len(close.dropna()) >= 50 else None
    avg_volume_3m = _safe_float(volume.tail(TRADING_DAYS["3m"]).mean()) if not volume.dropna().empty else None

    positive_days_ratio = None
    if len(daily_returns) > 20:
        positive_days_ratio = float((daily_returns > 0).sum() / len(daily_returns))

    metrics = {
        "last_price": last_close,
        "last_trade_date": last_date,
        "return_1m": _return_at(close, TRADING_DAYS["1m"]),
        "return_3m": _return_at(close, TRADING_DAYS["3m"]),
        "return_6m": _return_at(close, TRADING_DAYS["6m"]),
        "return_1y": _return_at(close, TRADING_DAYS["1y"]),
        "return_3y": _return_at(close, TRADING_DAYS["3y"]),
        "volatility_1y": volatility,
        "max_drawdown_1y": max_drawdown(one_year_close),
        "avg_volume_3m": avg_volume_3m,
        "rsi_14": rsi(close),
        "sma_50": sma_50,
        "sma_200": sma_200,
        "positive_days_ratio": positive_days_ratio,
        "data_points": int(close.dropna().shape[0]),
    }
    return {k: _safe_float(v) if isinstance(v, (float, int, np.floating, np.integer)) else v for k, v in metrics.items()}


def _normalize(values: List[Optional[float]], higher_is_better: bool = True) -> List[float]:
    nums = np.array([np.nan if v is None else float(v) for v in values], dtype=float)
    valid = nums[~np.isnan(nums)]
    if valid.size == 0:
        return [0.0 for _ in values]
    lo = float(np.nanpercentile(valid, 5))
    hi = float(np.nanpercentile(valid, 95))
    if math.isclose(hi, lo):
        return [50.0 if not math.isnan(x) else 0.0 for x in nums]
    clipped = np.clip(nums, lo, hi)
    scores = (clipped - lo) / (hi - lo) * 100.0
    if not higher_is_better:
        scores = 100.0 - scores
    return [0.0 if math.isnan(x) else float(x) for x in scores]


def rebuild_all_metrics() -> int:
    companies = fetch_all("SELECT id FROM companies WHERE is_active=1 ORDER BY id")
    stock_metrics: list[dict[str, Any]] = []
    for company in companies:
        price_rows = fetch_all(
            """
            SELECT trade_date, open, high, low, close, adj_close, volume
            FROM prices
            WHERE company_id=?
            ORDER BY trade_date ASC
            """,
            (company["id"],),
        )
        m = compute_stock_metrics(price_rows)
        if not m:
            continue
        m["company_id"] = company["id"]
        stock_metrics.append(m)

    if not stock_metrics:
        return 0

    momentum_raw = []
    trend_scores = []
    risk_raw = []
    liquidity_raw = []
    consistency_raw = []
    data_quality = []

    for m in stock_metrics:
        r1 = m.get("return_1m") or 0
        r3 = m.get("return_3m") or 0
        r6 = m.get("return_6m") or 0
        r12 = m.get("return_1y") or 0
        momentum_raw.append(0.15 * r1 + 0.25 * r3 + 0.25 * r6 + 0.35 * r12)

        last = m.get("last_price") or 0
        sma50 = m.get("sma_50") or 0
        sma200 = m.get("sma_200") or 0
        trend = 0
        if last and sma50 and last > sma50:
            trend += 40
        if last and sma200 and last > sma200:
            trend += 40
        if sma50 and sma200 and sma50 > sma200:
            trend += 20
        trend_scores.append(float(trend))

        vol = m.get("volatility_1y")
        dd = abs(m.get("max_drawdown_1y") or 0)
        risk_raw.append((vol or 100) * 0.6 + dd * 0.4)
        liquidity_raw.append(math.log10(max(m.get("avg_volume_3m") or 0, 1)))
        consistency_raw.append((m.get("positive_days_ratio") or 0) * 100)
        data_quality.append(min((m.get("data_points") or 0) / 756.0 * 100.0, 100.0))

    momentum_scores = _normalize(momentum_raw, True)
    risk_scores = _normalize(risk_raw, False)
    liquidity_scores = _normalize(liquidity_raw, True)
    consistency_scores = _normalize(consistency_raw, True)

    with get_conn() as conn:
        for idx, m in enumerate(stock_metrics):
            final_score = (
                momentum_scores[idx] * 0.30
                + trend_scores[idx] * 0.20
                + risk_scores[idx] * 0.20
                + liquidity_scores[idx] * 0.15
                + consistency_scores[idx] * 0.15
            )
            conn.execute(
                """
                INSERT INTO metrics (
                    company_id, last_price, last_trade_date, return_1m, return_3m,
                    return_6m, return_1y, return_3y, volatility_1y, max_drawdown_1y,
                    avg_volume_3m, rsi_14, sma_50, sma_200, momentum_score,
                    trend_score, risk_score, liquidity_score, consistency_score,
                    final_score, data_quality_score, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(company_id) DO UPDATE SET
                    last_price=excluded.last_price,
                    last_trade_date=excluded.last_trade_date,
                    return_1m=excluded.return_1m,
                    return_3m=excluded.return_3m,
                    return_6m=excluded.return_6m,
                    return_1y=excluded.return_1y,
                    return_3y=excluded.return_3y,
                    volatility_1y=excluded.volatility_1y,
                    max_drawdown_1y=excluded.max_drawdown_1y,
                    avg_volume_3m=excluded.avg_volume_3m,
                    rsi_14=excluded.rsi_14,
                    sma_50=excluded.sma_50,
                    sma_200=excluded.sma_200,
                    momentum_score=excluded.momentum_score,
                    trend_score=excluded.trend_score,
                    risk_score=excluded.risk_score,
                    liquidity_score=excluded.liquidity_score,
                    consistency_score=excluded.consistency_score,
                    final_score=excluded.final_score,
                    data_quality_score=excluded.data_quality_score,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (
                    m["company_id"],
                    m.get("last_price"),
                    m.get("last_trade_date"),
                    m.get("return_1m"),
                    m.get("return_3m"),
                    m.get("return_6m"),
                    m.get("return_1y"),
                    m.get("return_3y"),
                    m.get("volatility_1y"),
                    m.get("max_drawdown_1y"),
                    m.get("avg_volume_3m"),
                    m.get("rsi_14"),
                    m.get("sma_50"),
                    m.get("sma_200"),
                    momentum_scores[idx],
                    trend_scores[idx],
                    risk_scores[idx],
                    liquidity_scores[idx],
                    consistency_scores[idx],
                    final_score,
                    data_quality[idx],
                ),
            )
    return len(stock_metrics)
