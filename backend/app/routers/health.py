from __future__ import annotations

from fastapi import APIRouter

from app.config import settings
from app.db import fetch_one

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health() -> dict:
    company_count = fetch_one("SELECT COUNT(*) AS n FROM companies") or {"n": 0}
    price_count = fetch_one("SELECT COUNT(*) AS n FROM prices") or {"n": 0}
    return {
        "status": "ok",
        "app": settings.app_name,
        "companies": company_count["n"],
        "prices": price_count["n"],
        "ollama_model": settings.ollama_model,
    }
