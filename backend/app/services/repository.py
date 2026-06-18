from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.db import fetch_all, fetch_one, get_conn


def count_companies() -> int:
    row = fetch_one("SELECT COUNT(*) AS n FROM companies")
    return int(row["n"] if row else 0)


def upsert_company(item: Dict[str, Any]) -> int:
    required = ["company_name", "exchange", "yahoo_ticker"]
    missing = [key for key in required if not item.get(key)]
    if missing:
        raise ValueError(f"Missing company fields: {', '.join(missing)}")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO companies (
                company_name, isin, nse_symbol, bse_code, exchange, yahoo_ticker,
                app_sector, app_subsector, market_cap, is_active, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(exchange, yahoo_ticker) DO UPDATE SET
                company_name=excluded.company_name,
                isin=excluded.isin,
                nse_symbol=excluded.nse_symbol,
                bse_code=excluded.bse_code,
                app_sector=excluded.app_sector,
                app_subsector=excluded.app_subsector,
                market_cap=excluded.market_cap,
                is_active=excluded.is_active,
                updated_at=CURRENT_TIMESTAMP
            """,
            (
                item.get("company_name"),
                item.get("isin"),
                item.get("nse_symbol"),
                item.get("bse_code"),
                item.get("exchange"),
                item.get("yahoo_ticker"),
                item.get("app_sector") or "Miscellaneous",
                item.get("app_subsector"),
                item.get("market_cap"),
                int(bool(int(item.get("is_active", 1))) if str(item.get("is_active", "1")).isdigit() else bool(item.get("is_active", True))),
            ),
        )
        row = conn.execute(
            "SELECT id FROM companies WHERE exchange=? AND yahoo_ticker=?",
            (item.get("exchange"), item.get("yahoo_ticker")),
        ).fetchone()
        return int(row["id"])


def list_companies(
    exchange: str = "ALL",
    sector: Optional[str] = None,
    q: Optional[str] = None,
    active_only: bool = True,
    limit: int = 500,
    offset: int = 0,
    liquid_only: bool = False,
) -> List[Dict[str, Any]]:
    clauses = []
    params: list[Any] = []
    if exchange and exchange.upper() != "ALL":
        clauses.append("c.exchange = ?")
        params.append(exchange.upper())
    if sector and sector.upper() != "ALL":
        clauses.append("c.app_sector = ?")
        params.append(sector)
    if q:
        clauses.append("(c.company_name LIKE ? OR c.nse_symbol LIKE ? OR c.bse_code LIKE ? OR c.yahoo_ticker LIKE ?)")
        term = f"%{q}%"
        params.extend([term, term, term, term])
    if active_only:
        clauses.append("c.is_active = 1")
    if liquid_only:
        clauses.append("COALESCE(m.liquidity_score, 0) >= 35")
    where = "WHERE " + " AND ".join(clauses) if clauses else ""
    params.extend([max(1, min(limit, 2000)), max(0, offset)])
    return fetch_all(
        f"""
        SELECT c.*, m.last_price, m.last_trade_date, m.return_1m, m.return_3m,
               m.return_6m, m.return_1y, m.return_3y, m.volatility_1y,
               m.max_drawdown_1y, m.avg_volume_3m, m.rsi_14, m.sma_50,
               m.sma_200, m.final_score, m.risk_score, m.liquidity_score,
               m.data_quality_score
        FROM companies c
        LEFT JOIN metrics m ON m.company_id = c.id
        {where}
        ORDER BY COALESCE(m.final_score, -1) DESC, c.company_name ASC
        LIMIT ? OFFSET ?
        """,
        tuple(params),
    )


def get_company(exchange: str, symbol: str) -> Optional[Dict[str, Any]]:
    exchange = exchange.upper()
    symbol = symbol.upper()
    return fetch_one(
        """
        SELECT c.*, m.*
        FROM companies c
        LEFT JOIN metrics m ON m.company_id = c.id
        WHERE c.exchange = ?
          AND (
            UPPER(c.nse_symbol) = ? OR UPPER(c.bse_code) = ? OR UPPER(c.yahoo_ticker) = ?
          )
        LIMIT 1
        """,
        (exchange, symbol, symbol, symbol),
    )


def find_companies_by_symbols(symbols: List[str], exchange: Optional[str] = None) -> List[Dict[str, Any]]:
    if not symbols:
        return []
    cleaned = [s.strip().upper() for s in symbols if s.strip()]
    if not cleaned:
        return []
    placeholders = ",".join(["?"] * len(cleaned))
    params: list[Any] = cleaned + cleaned + cleaned
    exchange_sql = ""
    if exchange and exchange.upper() != "ALL":
        exchange_sql = " AND c.exchange = ?"
        params.append(exchange.upper())
    return fetch_all(
        f"""
        SELECT c.*, m.*
        FROM companies c
        LEFT JOIN metrics m ON m.company_id = c.id
        WHERE (
          UPPER(c.nse_symbol) IN ({placeholders})
          OR UPPER(c.bse_code) IN ({placeholders})
          OR UPPER(c.yahoo_ticker) IN ({placeholders})
        ){exchange_sql}
        ORDER BY COALESCE(m.final_score, -1) DESC
        """,
        tuple(params),
    )


def get_prices(company_id: int, limit: int = 900) -> List[Dict[str, Any]]:
    return fetch_all(
        """
        SELECT trade_date, open, high, low, close, adj_close, volume
        FROM prices
        WHERE company_id = ?
        ORDER BY trade_date DESC
        LIMIT ?
        """,
        (company_id, max(1, limit)),
    )[::-1]


def get_last_price_date(company_id: int) -> Optional[str]:
    row = fetch_one("SELECT MAX(trade_date) AS d FROM prices WHERE company_id=?", (company_id,))
    return row["d"] if row and row.get("d") else None


def upsert_prices(company_id: int, rows: List[Dict[str, Any]]) -> int:
    if not rows:
        return 0
    with get_conn() as conn:
        conn.executemany(
            """
            INSERT INTO prices (company_id, trade_date, open, high, low, close, adj_close, volume, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(company_id, trade_date) DO UPDATE SET
                open=excluded.open,
                high=excluded.high,
                low=excluded.low,
                close=excluded.close,
                adj_close=excluded.adj_close,
                volume=excluded.volume,
                updated_at=CURRENT_TIMESTAMP
            """,
            [
                (
                    company_id,
                    r["trade_date"],
                    r.get("open"),
                    r.get("high"),
                    r.get("low"),
                    r.get("close"),
                    r.get("adj_close"),
                    r.get("volume"),
                )
                for r in rows
            ],
        )
    return len(rows)


def latest_update_run() -> Optional[Dict[str, Any]]:
    return fetch_one("SELECT * FROM update_runs ORDER BY id DESC LIMIT 1")
