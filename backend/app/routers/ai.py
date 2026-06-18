from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.ai_service import chat_with_market_data

router = APIRouter(prefix="/api/ai", tags=["ai"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=2)
    exchange: str = "ALL"
    sector: Optional[str] = None
    symbols: Optional[List[str]] = None
    risk_profile: Optional[str] = None
    horizon: Optional[str] = None


@router.post("/chat")
def chat(req: ChatRequest) -> dict:
    return chat_with_market_data(
        message=req.message,
        exchange=req.exchange.upper(),
        sector=req.sector,
        symbols=req.symbols,
        risk_profile=req.risk_profile,
        horizon=req.horizon,
    )


@router.post("/analyze-stock")
def analyze_stock(req: ChatRequest) -> dict:
    symbols = req.symbols or []
    message = req.message
    if symbols:
        message = f"حلل الأسهم التالية: {', '.join(symbols)}. {message}"
    return chat_with_market_data(
        message=message,
        exchange=req.exchange.upper(),
        sector=req.sector,
        symbols=symbols,
        risk_profile=req.risk_profile,
        horizon=req.horizon,
    )
