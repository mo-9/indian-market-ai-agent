from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import init_db
from app.routers import ai, data, health, market, rankings, sectors, stocks
from app.scheduler import daily_update_loop

scheduler_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global scheduler_task
    init_db()
    if settings.auto_update_enabled:
        scheduler_task = asyncio.create_task(daily_update_loop())
    try:
        yield
    finally:
        if scheduler_task:
            scheduler_task.cancel()
            try:
                await scheduler_task
            except asyncio.CancelledError:
                pass


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_allow_origin_regex,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=86400,
)

app.include_router(health.router)
app.include_router(data.router)
app.include_router(market.router)
app.include_router(stocks.router)
app.include_router(sectors.router)
app.include_router(rankings.router)
app.include_router(ai.router)


@app.get("/")
def root() -> dict:
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "health": "/api/health",
        "status": "/status",
        "data_status": "/api/data/status",
    }


@app.get("/status")
def root_status() -> dict:
    # Compatibility alias for browser/dev-tool health checks.
    # The detailed data freshness endpoint remains /api/data/status.
    from app.db import fetch_one

    company_count = fetch_one("SELECT COUNT(*) AS n FROM companies") or {"n": 0}
    price_count = fetch_one("SELECT COUNT(*) AS n FROM prices") or {"n": 0}
    metric_count = fetch_one("SELECT COUNT(*) AS n FROM metrics") or {"n": 0}
    latest_trade_date = fetch_one("SELECT MAX(trade_date) AS d FROM prices") or {"d": None}
    return {
        "status": "ok",
        "app": settings.app_name,
        "companies": company_count["n"],
        "prices": price_count["n"],
        "metrics": metric_count["n"],
        "latest_trade_date": latest_trade_date["d"],
        "data_status": "/api/data/status",
        "ai_chat": "/api/ai/chat",
    }
