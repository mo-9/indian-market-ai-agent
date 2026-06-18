from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from app.config import settings
from app.db import get_conn
from app.services.analytics import rebuild_all_metrics
from app.services.repository import get_last_price_date, upsert_prices
from app.services.yfinance_provider import HistoryResult, fetch_history_result
from app.services.ticker_resolver import yahoo_ticker_candidates


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def _start_date_for_company(company_id: int, years: int, incremental: bool) -> date:
    today = date.today()
    if not incremental:
        return today - timedelta(days=years * 366)
    last = _parse_date(get_last_price_date(company_id))
    if not last:
        return today - timedelta(days=years * 366)
    return max(today - timedelta(days=years * 366), last - timedelta(days=settings.yfinance_overlap_days))


def _nse_proxy_ticker(company: Dict[str, Any]) -> Optional[str]:
    symbol = str(company.get("nse_symbol") or "").strip().upper()
    if not symbol:
        return None
    return f"{symbol}.NS"


def ingest_company(company: Dict[str, Any], years: int = 3, incremental: bool = True) -> Dict[str, Any]:
    company_id = int(company["id"])
    today = date.today()
    start = _start_date_for_company(company_id, years=years, incremental=incremental)
    primary_ticker = str(company["yahoo_ticker"]).strip().upper()

    attempted: list[str] = []
    errors: list[str] = []
    result: HistoryResult | None = None
    used_fallback = False

    # Try smart candidates first: SYMBOL.NS for NSE, SYMBOL.BO then CODE.BO for BSE,
    # plus known aliases for changed symbols. This fixes many Yahoo/BSE no-timezone cases.
    for candidate in yahoo_ticker_candidates(company):
        if candidate in attempted:
            continue
        attempted.append(candidate)
        candidate_result = fetch_history_result(candidate, start=start, end=today)
        if candidate_result.ok:
            result = candidate_result
            break
        if candidate_result.error:
            errors.append(f"{candidate}: {candidate_result.error}")

    # Optional emergency fallback. It keeps the app usable when Yahoo has no BSE code,
    # but it is disabled by default because it uses NSE prices for a BSE row.
    if (
        (result is None or not result.ok)
        and settings.yfinance_bse_fallback_to_nse
        and str(company.get("exchange", "")).upper() == "BSE"
    ):
        proxy = _nse_proxy_ticker(company)
        if proxy and proxy not in attempted:
            attempted.append(proxy)
            proxy_result = fetch_history_result(proxy, start=start, end=today)
            if proxy_result.ok:
                result = proxy_result
                used_fallback = True
            elif proxy_result.error:
                errors.append(f"{proxy}: {proxy_result.error}")

    if result is None:
        result = HistoryResult(ticker=primary_ticker, rows=[], ok=False, error=" | ".join(errors)[-1200:])

    count = upsert_prices(company_id, result.rows) if result.ok else 0
    return {
        "company_id": company_id,
        "ticker": primary_ticker,
        "used_ticker": result.ticker,
        "attempted": attempted,
        "ok": bool(result.ok),
        "rows": count,
        "used_fallback": used_fallback,
        "method": result.method,
        "error": result.error,
    }


def ingest_all(exchange: str = "ALL", years: int = 3, incremental: bool = True, rebuild_metrics: bool = True) -> Dict[str, Any]:
    exchange = exchange.upper()
    params: list[Any] = []
    where = "WHERE is_active=1"
    if exchange != "ALL":
        where += " AND exchange=?"
        params.append(exchange)
    with get_conn() as conn:
        run_id = conn.execute(
            """
            INSERT INTO update_runs (status, exchange, years, incremental, message)
            VALUES ('running', ?, ?, ?, ?)
            """,
            (exchange, years, int(incremental), "Update started"),
        ).lastrowid
        companies = [dict(row) for row in conn.execute(f"SELECT * FROM companies {where}", tuple(params)).fetchall()]
        conn.execute("UPDATE update_runs SET total_companies=? WHERE id=?", (len(companies), run_id))

    updated = 0
    no_data = 0
    failed = 0
    fallback_count = 0
    errors: list[str] = []
    for idx, company in enumerate(companies, 1):
        try:
            result = ingest_company(company, years=years, incremental=incremental)
            if result["ok"] and int(result["rows"]) > 0:
                updated += 1
                if result.get("used_fallback"):
                    fallback_count += 1
                print(f"[{idx}/{len(companies)}] OK {result.get('used_ticker', result['ticker'])} rows={result['rows']} method={result.get('method')} attempted={result.get('attempted')}")
            else:
                no_data += 1
                msg = f"{result['ticker']}: no data"
                if result.get("error"):
                    msg += f" ({str(result['error'])[:180]})"
                print(f"[{idx}/{len(companies)}] SKIP {msg}")
                if len(errors) < 20:
                    errors.append(msg)
        except Exception as exc:
            failed += 1
            msg = f"{company.get('yahoo_ticker')}: {type(exc).__name__}: {exc}"
            print(f"[{idx}/{len(companies)}] FAIL {msg}")
            if len(errors) < 20:
                errors.append(msg)

    metric_count = 0
    if rebuild_metrics:
        metric_count = rebuild_all_metrics()

    status = "success" if failed == 0 and no_data == 0 else "partial"
    message = (
        f"Updated {updated}/{len(companies)} companies. No-data {no_data}. Failed {failed}. "
        f"Fallback-used {fallback_count}. Rebuilt metrics for {metric_count} companies."
    )
    if errors:
        message += " Sample issues: " + " | ".join(errors[:8])
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE update_runs
            SET finished_at=CURRENT_TIMESTAMP, status=?, updated_companies=?, failed_companies=?, message=?
            WHERE id=?
            """,
            (status, updated, failed + no_data, message, run_id),
        )
    return {
        "run_id": run_id,
        "status": status,
        "total_companies": len(companies),
        "updated_companies": updated,
        "no_data_companies": no_data,
        "failed_companies": failed,
        "fallback_used": fallback_count,
        "metrics_rebuilt": metric_count,
        "message": message,
        "sample_issues": errors,
    }
