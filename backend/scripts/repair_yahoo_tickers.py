from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import get_conn, init_db


def _move_prices_and_delete_company(conn, old_id: int, new_id: int) -> None:
    """Move prices from old company row to new company row, then delete old row."""
    conn.execute(
        """
        INSERT INTO prices (company_id, trade_date, open, high, low, close, adj_close, volume, created_at, updated_at)
        SELECT ?, trade_date, open, high, low, close, adj_close, volume, created_at, CURRENT_TIMESTAMP
        FROM prices
        WHERE company_id=?
        ON CONFLICT(company_id, trade_date) DO UPDATE SET
            open=excluded.open,
            high=excluded.high,
            low=excluded.low,
            close=excluded.close,
            adj_close=excluded.adj_close,
            volume=excluded.volume,
            updated_at=CURRENT_TIMESTAMP
        """,
        (new_id, old_id),
    )
    conn.execute("DELETE FROM metrics WHERE company_id=?", (old_id,))
    conn.execute("DELETE FROM prices WHERE company_id=?", (old_id,))
    conn.execute("DELETE FROM companies WHERE id=?", (old_id,))


def _repair_bse_numeric_tickers(conn) -> int:
    changed = 0
    rows = conn.execute(
        """
        SELECT id, nse_symbol, yahoo_ticker
        FROM companies
        WHERE exchange='BSE'
          AND nse_symbol IS NOT NULL
          AND TRIM(nse_symbol) != ''
          AND yahoo_ticker GLOB '[0-9]*.BO'
        """
    ).fetchall()
    for row in rows:
        old_id = int(row["id"])
        target = f"{str(row['nse_symbol']).strip().upper()}.BO"
        existing = conn.execute(
            "SELECT id FROM companies WHERE exchange='BSE' AND UPPER(yahoo_ticker)=? AND id<>?",
            (target, old_id),
        ).fetchone()
        if existing:
            _move_prices_and_delete_company(conn, old_id=old_id, new_id=int(existing["id"]))
        else:
            conn.execute(
                "UPDATE companies SET yahoo_ticker=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (target, old_id),
            )
        changed += 1
    return changed


def _repair_tata_motors(conn) -> int:
    changed = 0
    mappings = [
        ("NSE", "TMCV", "544569", "TMCV.NS", ("TATAMOTORS.NS",)),
        ("BSE", "TMCV", "544569", "TMCV.BO", ("500570.BO", "TATAMOTORS.BO")),
    ]
    for exchange, symbol, bse_code, yahoo, old_tickers in mappings:
        target = conn.execute(
            "SELECT id FROM companies WHERE exchange=? AND UPPER(yahoo_ticker)=?",
            (exchange, yahoo),
        ).fetchone()
        old_rows = conn.execute(
            f"""
            SELECT id FROM companies
            WHERE exchange=? AND (
                UPPER(nse_symbol)='TATAMOTORS'
                OR UPPER(yahoo_ticker) IN ({','.join(['?'] * len(old_tickers))})
            )
            """,
            (exchange, *old_tickers),
        ).fetchall()
        for old in old_rows:
            old_id = int(old["id"])
            if target and int(target["id"]) != old_id:
                _move_prices_and_delete_company(conn, old_id=old_id, new_id=int(target["id"]))
            else:
                conn.execute(
                    """
                    UPDATE companies
                    SET nse_symbol=?, bse_code=?, yahoo_ticker=?, updated_at=CURRENT_TIMESTAMP
                    WHERE id=?
                    """,
                    (symbol, bse_code, yahoo, old_id),
                )
                target = {"id": old_id}
            changed += 1
    return changed


def main() -> int:
    init_db()
    with get_conn() as conn:
        before = conn.execute("SELECT COUNT(*) AS n FROM companies").fetchone()["n"]
        bse_changed = _repair_bse_numeric_tickers(conn)
        tata_changed = _repair_tata_motors(conn)

        # Remove stale metric rows for companies that still have no prices. Safe, recalculated later.
        conn.execute(
            """
            DELETE FROM metrics
            WHERE company_id IN (
                SELECT c.id
                FROM companies c
                LEFT JOIN prices p ON p.company_id=c.id
                GROUP BY c.id
                HAVING COUNT(p.id)=0
            )
            """
        )

        after = conn.execute("SELECT COUNT(*) AS n FROM companies").fetchone()["n"]
        by_exchange = conn.execute(
            """
            SELECT exchange, COUNT(*) AS n
            FROM companies
            GROUP BY exchange
            ORDER BY exchange
            """
        ).fetchall()
        samples = conn.execute(
            """
            SELECT company_name, exchange, nse_symbol, bse_code, yahoo_ticker
            FROM companies
            WHERE company_name IN ('Tata Consultancy Services Limited','HDFC Bank Limited','Tata Motors Limited')
            ORDER BY company_name, exchange
            """
        ).fetchall()

    print(f"Company rows before: {before}")
    print(f"Company rows after : {after}")
    print(f"BSE numeric tickers repaired: {bse_changed}")
    print(f"Tata Motors rows repaired  : {tata_changed}")
    for row in by_exchange:
        print(f"{row['exchange']}: {row['n']}")
    print("\nSample tickers after repair:")
    for row in samples:
        print(dict(row))
    print("\nDone. Now run: python scripts/ingest_history.py --years 3 --exchange ALL --full")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
