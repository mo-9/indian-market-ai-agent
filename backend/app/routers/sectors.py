from __future__ import annotations

from fastapi import APIRouter, Query

from app.db import fetch_all

router = APIRouter(prefix="/api/sectors", tags=["sectors"])


@router.get("")
def sector_performance(exchange: str = Query("ALL")) -> dict:
    exchange = exchange.upper()
    params = []
    where = ""
    if exchange != "ALL":
        where = "WHERE c.exchange=?"
        params.append(exchange)
    rows = fetch_all(
        f"""
        SELECT c.app_sector AS sector,
               COUNT(*) AS companies,
               AVG(m.final_score) AS avg_score,
               AVG(m.return_1m) AS avg_return_1m,
               AVG(m.return_3m) AS avg_return_3m,
               AVG(m.return_1y) AS avg_return_1y,
               AVG(m.volatility_1y) AS avg_volatility_1y,
               MAX(m.last_trade_date) AS latest_trade_date
        FROM companies c
        LEFT JOIN metrics m ON m.company_id = c.id
        {where}
        GROUP BY c.app_sector
        ORDER BY COALESCE(avg_score, -1) DESC, companies DESC
        """,
        tuple(params),
    )
    return {"exchange": exchange, "items": rows}
