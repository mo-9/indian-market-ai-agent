from __future__ import annotations

from fastapi import APIRouter, Query

from app.db import fetch_all

router = APIRouter(prefix="/api/rankings", tags=["rankings"])

PERIOD_COLUMN = {
    "1M": "return_1m",
    "3M": "return_3m",
    "6M": "return_6m",
    "1Y": "return_1y",
    "3Y": "return_3y",
}


def _base_query(where: str, order: str, limit: int) -> str:
    return f"""
    SELECT c.id, c.company_name, c.exchange, c.nse_symbol, c.bse_code, c.yahoo_ticker,
           c.app_sector, c.app_subsector, m.last_price, m.last_trade_date,
           m.return_1m, m.return_3m, m.return_6m, m.return_1y, m.return_3y,
           m.volatility_1y, m.max_drawdown_1y, m.rsi_14, m.final_score,
           m.risk_score, m.liquidity_score, m.data_quality_score
    FROM companies c
    JOIN metrics m ON m.company_id=c.id
    {where}
    ORDER BY {order}
    LIMIT {limit}
    """


@router.get("/strongest")
def strongest(
    exchange: str = Query("ALL"),
    sector: str | None = Query(None),
    liquid_only: bool = Query(True),
    limit: int = Query(50, ge=1, le=100),
) -> dict:
    clauses = []
    params = []
    if exchange.upper() != "ALL":
        clauses.append("c.exchange=?")
        params.append(exchange.upper())
    if sector and sector.upper() != "ALL":
        clauses.append("c.app_sector=?")
        params.append(sector)
    if liquid_only:
        clauses.append("COALESCE(m.liquidity_score,0) >= 35")
    where = "WHERE " + " AND ".join(clauses) if clauses else ""
    rows = fetch_all(_base_query(where, "m.final_score DESC", limit), tuple(params))
    return {"items": rows}


@router.get("/top-gainers")
def top_gainers(
    period: str = Query("1Y"),
    exchange: str = Query("ALL"),
    sector: str | None = Query(None),
    liquid_only: bool = Query(True),
    limit: int = Query(50, ge=1, le=100),
) -> dict:
    col = PERIOD_COLUMN.get(period.upper(), "return_1y")
    clauses = [f"m.{col} IS NOT NULL"]
    params = []
    if exchange.upper() != "ALL":
        clauses.append("c.exchange=?")
        params.append(exchange.upper())
    if sector and sector.upper() != "ALL":
        clauses.append("c.app_sector=?")
        params.append(sector)
    if liquid_only:
        clauses.append("COALESCE(m.liquidity_score,0) >= 35")
    where = "WHERE " + " AND ".join(clauses)
    rows = fetch_all(_base_query(where, f"m.{col} DESC", limit), tuple(params))
    return {"period": period.upper(), "items": rows}


@router.get("/low-risk")
def low_risk(
    exchange: str = Query("ALL"),
    sector: str | None = Query(None),
    liquid_only: bool = Query(False),
    limit: int = Query(50, ge=1, le=100),
) -> dict:
    params = []
    clauses = ["m.risk_score IS NOT NULL"]
    if exchange.upper() != "ALL":
        clauses.append("c.exchange=?")
        params.append(exchange.upper())
    if sector and sector.upper() != "ALL":
        clauses.append("c.app_sector=?")
        params.append(sector)
    if liquid_only:
        clauses.append("COALESCE(m.liquidity_score,0) >= 35")
    where = "WHERE " + " AND ".join(clauses)
    rows = fetch_all(_base_query(where, "m.risk_score DESC, m.final_score DESC", limit), tuple(params))
    return {"items": rows}
