from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional

from app.config import settings


def _db_path() -> Path:
    path = Path(settings.database_path)
    if not path.is_absolute():
        path = Path.cwd() / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS companies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT NOT NULL,
                isin TEXT,
                nse_symbol TEXT,
                bse_code TEXT,
                exchange TEXT NOT NULL CHECK(exchange IN ('NSE', 'BSE')),
                yahoo_ticker TEXT NOT NULL,
                app_sector TEXT NOT NULL DEFAULT 'Miscellaneous',
                app_subsector TEXT,
                market_cap REAL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(exchange, yahoo_ticker)
            );

            CREATE INDEX IF NOT EXISTS idx_companies_exchange ON companies(exchange);
            CREATE INDEX IF NOT EXISTS idx_companies_sector ON companies(app_sector);
            CREATE INDEX IF NOT EXISTS idx_companies_symbols ON companies(nse_symbol, bse_code, yahoo_ticker);
            CREATE INDEX IF NOT EXISTS idx_companies_isin ON companies(isin);

            CREATE TABLE IF NOT EXISTS prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
                trade_date TEXT NOT NULL,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                adj_close REAL,
                volume REAL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(company_id, trade_date)
            );

            CREATE INDEX IF NOT EXISTS idx_prices_company_date ON prices(company_id, trade_date);
            CREATE INDEX IF NOT EXISTS idx_prices_date ON prices(trade_date);

            CREATE TABLE IF NOT EXISTS metrics (
                company_id INTEGER PRIMARY KEY REFERENCES companies(id) ON DELETE CASCADE,
                last_price REAL,
                last_trade_date TEXT,
                return_1m REAL,
                return_3m REAL,
                return_6m REAL,
                return_1y REAL,
                return_3y REAL,
                volatility_1y REAL,
                max_drawdown_1y REAL,
                avg_volume_3m REAL,
                rsi_14 REAL,
                sma_50 REAL,
                sma_200 REAL,
                momentum_score REAL,
                trend_score REAL,
                risk_score REAL,
                liquidity_score REAL,
                consistency_score REAL,
                final_score REAL,
                data_quality_score REAL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS update_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                finished_at TEXT,
                status TEXT NOT NULL,
                exchange TEXT,
                years INTEGER,
                incremental INTEGER,
                total_companies INTEGER DEFAULT 0,
                updated_companies INTEGER DEFAULT 0,
                failed_companies INTEGER DEFAULT 0,
                message TEXT
            );
            """
        )


def rows_to_dicts(rows: Iterable[sqlite3.Row]) -> List[Dict[str, Any]]:
    return [dict(row) for row in rows]


def fetch_one(query: str, params: tuple[Any, ...] = ()) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute(query, params).fetchone()
        return dict(row) if row else None


def fetch_all(query: str, params: tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        return rows_to_dicts(conn.execute(query, params).fetchall())


def execute(query: str, params: tuple[Any, ...] = ()) -> int:
    with get_conn() as conn:
        cur = conn.execute(query, params)
        return cur.rowcount
