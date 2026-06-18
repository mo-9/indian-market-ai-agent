from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import init_db
from app.services.repository import upsert_company


def norm_key(row: Dict[str, Any], *keys: str) -> str | None:
    lowered = {k.strip().lower(): v for k, v in row.items()}
    for key in keys:
        value = lowered.get(key.lower())
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def build_yahoo_ticker(exchange: str, nse_symbol: str | None, bse_code: str | None, explicit: str | None) -> str:
    if explicit:
        return explicit.strip().upper()
    if exchange == "NSE" and nse_symbol:
        return f"{nse_symbol.strip().upper()}.NS"
    if exchange == "BSE" and bse_code:
        return f"{bse_code.strip().upper()}.BO"
    raise ValueError("Cannot build Yahoo ticker without nse_symbol or bse_code")


def import_csv(path: Path) -> int:
    init_db()
    count = 0
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            exchange = (norm_key(row, "exchange") or "").upper()
            if exchange not in {"NSE", "BSE"}:
                raise ValueError(f"Invalid exchange: {exchange}")
            nse_symbol = norm_key(row, "nse_symbol", "symbol")
            bse_code = norm_key(row, "bse_code", "scrip_code", "code")
            yahoo_ticker = build_yahoo_ticker(exchange, nse_symbol, bse_code, norm_key(row, "yahoo_ticker", "ticker"))
            upsert_company(
                {
                    "company_name": norm_key(row, "company_name", "name", "security_name") or yahoo_ticker,
                    "isin": norm_key(row, "isin"),
                    "nse_symbol": nse_symbol.upper() if nse_symbol else None,
                    "bse_code": bse_code,
                    "exchange": exchange,
                    "yahoo_ticker": yahoo_ticker,
                    "app_sector": norm_key(row, "app_sector", "sector") or "Miscellaneous",
                    "app_subsector": norm_key(row, "app_subsector", "subsector", "industry"),
                    "market_cap": norm_key(row, "market_cap"),
                    "is_active": norm_key(row, "is_active") or 1,
                }
            )
            count += 1
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True, help="CSV file path")
    args = parser.parse_args()
    total = import_csv(Path(args.file))
    print(f"Imported {total} company exchange rows")
