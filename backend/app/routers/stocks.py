from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.services.repository import get_company, get_prices, list_companies

router = APIRouter(prefix="/api/stocks", tags=["stocks"])


@router.get("")
def stocks(
    exchange: str = Query("ALL"),
    sector: str | None = Query(None),
    q: str | None = Query(None),
    liquid_only: bool = Query(False),
    limit: int = Query(100, ge=1, le=2000),
    offset: int = Query(0, ge=0),
) -> dict:
    return {
        "items": list_companies(exchange=exchange, sector=sector, q=q, limit=limit, offset=offset, liquid_only=liquid_only),
        "limit": limit,
        "offset": offset,
    }


@router.get("/{exchange}/{symbol}")
def stock_detail(exchange: str, symbol: str) -> dict:
    company = get_company(exchange=exchange, symbol=symbol)
    if not company:
        raise HTTPException(status_code=404, detail="Stock not found")
    return company


@router.get("/{exchange}/{symbol}/prices")
def stock_prices(exchange: str, symbol: str, limit: int = Query(900, ge=1, le=1500)) -> dict:
    company = get_company(exchange=exchange, symbol=symbol)
    if not company:
        raise HTTPException(status_code=404, detail="Stock not found")
    return {"company": company, "prices": get_prices(int(company["id"]), limit=limit)}
