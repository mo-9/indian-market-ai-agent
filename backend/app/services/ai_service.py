from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

import requests

from app.config import settings
from app.services.repository import find_companies_by_symbols, list_companies

SYSTEM_PROMPT = """
You are an Indian equity market AI analyst for NSE and BSE stocks.
Use only the structured market data supplied in the prompt. If the data is missing, say it is missing.
You can give data-driven analysis, ranking explanations, risk notes, questions to ask, and scenario-based views.
Do not claim certainty, guaranteed profit, insider knowledge, or real-time data unless the supplied data says so.
Do not provide personalized regulated investment advice, portfolio allocation, or direct buy/sell orders.
If the user asks what to buy, reframe as: strongest candidates by the current model, what supports them, what could go wrong, and what to check next.
Keep answers practical, clear, and challenge weak assumptions.
""".strip()


def _fmt(value: Any, suffix: str = "") -> str:
    if value is None:
        return "N/A"
    try:
        return f"{float(value):.2f}{suffix}"
    except Exception:
        return str(value)


def _stock_line(stock: Dict[str, Any]) -> str:
    return (
        f"{stock.get('company_name')} | {stock.get('exchange')} | ticker={stock.get('yahoo_ticker')} | "
        f"sector={stock.get('app_sector')} | price={_fmt(stock.get('last_price'))} | "
        f"1M={_fmt(stock.get('return_1m'), '%')} | 3M={_fmt(stock.get('return_3m'), '%')} | "
        f"6M={_fmt(stock.get('return_6m'), '%')} | 1Y={_fmt(stock.get('return_1y'), '%')} | "
        f"3Y={_fmt(stock.get('return_3y'), '%')} | volatility_1Y={_fmt(stock.get('volatility_1y'), '%')} | "
        f"max_drawdown_1Y={_fmt(stock.get('max_drawdown_1y'), '%')} | RSI={_fmt(stock.get('rsi_14'))} | "
        f"score={_fmt(stock.get('final_score'))} | risk_score={_fmt(stock.get('risk_score'))} | "
        f"liquidity_score={_fmt(stock.get('liquidity_score'))} | last_data={stock.get('last_trade_date')}"
    )


def extract_symbols(message: str) -> List[str]:
    tokens = re.findall(r"\b[A-Z0-9]{2,15}(?:\.(?:NS|BO))?\b", message.upper())
    common = {"NSE", "BSE", "RSI", "AI", "PE", "PB", "ROE", "EPS", "IT"}
    return [t for t in tokens if t not in common]


def build_context(message: str, exchange: str = "ALL", sector: Optional[str] = None, symbols: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    chosen_symbols = symbols or extract_symbols(message)
    stocks: List[Dict[str, Any]] = []
    if chosen_symbols:
        stocks = find_companies_by_symbols(chosen_symbols, exchange=exchange)
    if not stocks:
        stocks = list_companies(exchange=exchange, sector=sector, limit=12, liquid_only=True)
    return stocks[:15]


def fallback_answer(message: str, stocks: List[Dict[str, Any]]) -> str:
    if not stocks:
        return (
            "لا توجد داتا كافية للأسهم المطلوبة داخل قاعدة البيانات. "
            "استورد الشركات ثم شغل تحديث الأسعار من yfinance وأعد بناء المؤشرات."
        )
    top = stocks[:5]
    lines = [
        "Ollama غير متاح الآن، لذلك هذا تحليل deterministic من الداتا المخزنة فقط.",
        "أقوى الأسهم حسب score الحالي:",
    ]
    for idx, stock in enumerate(top, 1):
        lines.append(
            f"{idx}. {stock.get('company_name')} ({stock.get('exchange')}:{stock.get('yahoo_ticker')}), "
            f"score {_fmt(stock.get('final_score'))}, 1Y {_fmt(stock.get('return_1y'), '%')}, "
            f"risk score {_fmt(stock.get('risk_score'))}, آخر داتا {stock.get('last_trade_date')}."
        )
    lines.append(
        "الخلاصة: استخدم هذه القائمة كـ watchlist للتحليل، وليست أمر شراء. راجع السيولة، القطاع، الأخبار، نتائج الشركة، ومستوى المخاطرة المناسب لك."
    )
    return "\n".join(lines)


def call_ollama(messages: List[Dict[str, str]]) -> str:
    if not settings.ollama_enabled:
        raise RuntimeError("Ollama is disabled by OLLAMA_ENABLED=false")
    response = requests.post(
        f"{settings.ollama_base_url}/api/chat",
        json={
            "model": settings.ollama_model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.2, "top_p": 0.9},
        },
        timeout=settings.ollama_timeout_seconds,
    )
    response.raise_for_status()
    payload = response.json()
    message = payload.get("message", {})
    content = message.get("content")
    if not content:
        content = payload.get("response")
    if not content:
        raise RuntimeError(f"Ollama returned no content: {json.dumps(payload)[:500]}")
    return content


def chat_with_market_data(
    message: str,
    exchange: str = "ALL",
    sector: Optional[str] = None,
    symbols: Optional[List[str]] = None,
    risk_profile: Optional[str] = None,
    horizon: Optional[str] = None,
) -> Dict[str, Any]:
    stocks = build_context(message=message, exchange=exchange, sector=sector, symbols=symbols)
    if not stocks:
        return {
            "answer": fallback_answer(message, stocks),
            "model": settings.ollama_model,
            "used_ollama": False,
            "ollama_error": "No stock metrics found in the database, skipped Ollama to avoid a slow generic answer.",
            "context_stocks": [],
            "warning": "Import companies and ingest price history before asking the AI for stock analysis.",
        }

    context = "\n".join(_stock_line(stock) for stock in stocks)
    user_prompt = f"""
User question:
{message}

User constraints:
exchange={exchange}, sector={sector or 'ALL'}, risk_profile={risk_profile or 'not provided'}, horizon={horizon or 'not provided'}

Structured stock data:
{context or 'No stock data available'}

Answer in Arabic unless the user asks otherwise. Give practical analysis, not hype.
""".strip()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    try:
        answer = call_ollama(messages)
        used_ollama = True
        error = None
    except Exception as exc:
        answer = fallback_answer(message, stocks)
        used_ollama = False
        error = str(exc)
    return {
        "answer": answer,
        "model": settings.ollama_model,
        "used_ollama": used_ollama,
        "ollama_error": error,
        "context_stocks": [
            {
                "company_name": s.get("company_name"),
                "exchange": s.get("exchange"),
                "symbol": s.get("nse_symbol") or s.get("bse_code"),
                "yahoo_ticker": s.get("yahoo_ticker"),
                "sector": s.get("app_sector"),
                "final_score": s.get("final_score"),
                "last_trade_date": s.get("last_trade_date"),
            }
            for s in stocks
        ],
        "warning": "This is data-driven analysis for research. It is not a guaranteed return or personalized regulated investment recommendation.",
    }
