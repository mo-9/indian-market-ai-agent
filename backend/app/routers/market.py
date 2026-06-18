from __future__ import annotations

from fastapi import APIRouter, Query

from app.db import fetch_all, fetch_one

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/overview")
def overview(exchange: str = Query("ALL")) -> dict:
    exchange = exchange.upper()
    params = []
    where = ""
    if exchange != "ALL":
        where = "WHERE exchange=?"
        params.append(exchange)
    counts = fetch_one(
        f"""
        SELECT
          COUNT(*) AS total_companies,
          SUM(CASE WHEN exchange='NSE' THEN 1 ELSE 0 END) AS nse_companies,
          SUM(CASE WHEN exchange='BSE' THEN 1 ELSE 0 END) AS bse_companies
        FROM companies {where}
        """,
        tuple(params),
    ) or {}
    metrics = fetch_one(
        f"""
        SELECT
          AVG(m.final_score) AS avg_score,
          AVG(m.return_1y) AS avg_return_1y,
          AVG(m.return_3y) AS avg_return_3y,
          MAX(m.last_trade_date) AS latest_trade_date,
          COUNT(m.company_id) AS companies_with_metrics
        FROM companies c
        LEFT JOIN metrics m ON m.company_id=c.id
        {where.replace('WHERE', 'WHERE c.') if where else ''}
        """,
        tuple(params),
    ) or {}
    top = fetch_all(
        f"""
        SELECT c.company_name, c.exchange, c.yahoo_ticker, c.app_sector, m.final_score, m.return_1y, m.last_trade_date
        FROM companies c
        JOIN metrics m ON m.company_id=c.id
        {'WHERE c.exchange=?' if exchange != 'ALL' else ''}
        ORDER BY m.final_score DESC
        LIMIT 5
        """,
        tuple(params),
    )
    return {"exchange": exchange, "counts": counts, "metrics": metrics, "top_stocks": top}
