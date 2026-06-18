from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import fetch_all


def main() -> int:
    parser = argparse.ArgumentParser(description="List companies with no metrics/price data.")
    parser.add_argument("--exchange", default="ALL", choices=["ALL", "NSE", "BSE"])
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()

    params = []
    where = "WHERE m.last_trade_date IS NULL"
    if args.exchange != "ALL":
        where += " AND c.exchange=?"
        params.append(args.exchange)
    params.append(args.limit)

    rows = fetch_all(
        f"""
        SELECT c.company_name, c.exchange, c.nse_symbol, c.bse_code, c.yahoo_ticker, m.last_trade_date
        FROM companies c
        LEFT JOIN metrics m ON m.company_id=c.id
        {where}
        ORDER BY c.exchange, c.company_name
        LIMIT ?
        """,
        tuple(params),
    )
    if not rows:
        print("No missing-data rows found.")
        return 0
    for r in rows:
        print(f"{r['exchange']:3s} {r['company_name'][:42]:42s} {r['yahoo_ticker']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
