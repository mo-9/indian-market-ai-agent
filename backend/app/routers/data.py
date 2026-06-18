from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Query

from app.config import settings
from app.db import fetch_all, fetch_one
from app.services.analytics import rebuild_all_metrics
from app.services.ingestion import ingest_all
from app.services.repository import latest_update_run

router = APIRouter(prefix="/api/data", tags=["data"])


@router.get("/status")
def status() -> dict:
    totals = fetch_one(
        """
        SELECT
          (SELECT COUNT(*) FROM companies) AS companies,
          (SELECT COUNT(*) FROM companies WHERE exchange='NSE') AS nse_companies,
          (SELECT COUNT(*) FROM companies WHERE exchange='BSE') AS bse_companies,
          (SELECT COUNT(*) FROM prices) AS price_rows,
          (SELECT COUNT(*) FROM metrics) AS metric_rows,
          (SELECT MAX(trade_date) FROM prices) AS latest_trade_date,
          (SELECT MIN(trade_date) FROM prices) AS earliest_trade_date
        """
    ) or {}
    stale = fetch_all(
        """
        SELECT c.company_name, c.exchange, c.yahoo_ticker, m.last_trade_date
        FROM companies c
        LEFT JOIN metrics m ON m.company_id=c.id
        WHERE m.last_trade_date IS NULL
           OR m.last_trade_date < date('now', '-5 day')
        ORDER BY m.last_trade_date ASC NULLS FIRST
        LIMIT 20
        """
    )
    return {
        "settings": {
            "auto_update_enabled": settings.auto_update_enabled,
            "update_timezone": settings.update_timezone,
            "daily_update_hour": settings.daily_update_hour,
            "daily_update_minute": settings.daily_update_minute,
            "default_history_years": settings.default_history_years,
            "ollama_model": settings.ollama_model,
        },
        "totals": totals,
        "latest_update_run": latest_update_run(),
        "stale_examples": stale,
    }


@router.post("/refresh")
def refresh(
    background_tasks: BackgroundTasks,
    exchange: str = Query("ALL"),
    years: int = Query(3, ge=1, le=10),
    incremental: bool = Query(True),
    background: bool = Query(True),
) -> dict:
    if background:
        background_tasks.add_task(ingest_all, exchange.upper(), years, incremental, True)
        return {"status": "scheduled", "exchange": exchange.upper(), "years": years, "incremental": incremental}
    return ingest_all(exchange=exchange.upper(), years=years, incremental=incremental, rebuild_metrics=True)


@router.post("/rebuild-scores")
def rebuild_scores() -> dict:
    count = rebuild_all_metrics()
    return {"status": "ok", "metrics_rebuilt": count}
