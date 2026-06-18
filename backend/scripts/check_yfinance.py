from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.yfinance_provider import fetch_history_result


def main() -> int:
    parser = argparse.ArgumentParser(description="Check whether yfinance/Yahoo can return data for sample NSE/BSE tickers.")
    parser.add_argument("tickers", nargs="*", default=["TATAMOTORS.NS", "INFY.NS", "500209.BO", "500325.BO"])
    parser.add_argument("--days", type=int, default=45)
    args = parser.parse_args()

    try:
        import yfinance as yf
        print(f"yfinance version: {getattr(yf, '__version__', 'unknown')}")
    except Exception as exc:
        print(f"yfinance import failed: {exc}")
        return 1

    start = date.today() - timedelta(days=max(10, args.days))
    end = date.today()
    ok_count = 0
    for ticker in args.tickers:
        result = fetch_history_result(ticker, start=start, end=end)
        if result.ok:
            ok_count += 1
            print(f"OK   {ticker:14s} rows={len(result.rows):4d} method={result.method} last={result.rows[-1]['trade_date']}")
        else:
            print(f"FAIL {ticker:14s} error={str(result.error)[:300]}")

    if ok_count == 0:
        print("\nNo ticker worked. This usually means Yahoo is blocked/rate-limited from this network, not that every ticker is delisted.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
