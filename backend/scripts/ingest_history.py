from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import init_db
from app.services.ingestion import ingest_all


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--exchange", default="ALL", choices=["ALL", "NSE", "BSE"])
    parser.add_argument("--years", type=int, default=3)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--incremental", action="store_true", help="Only fetch missing/overlap dates")
    group.add_argument("--full", action="store_true", help="Fetch full period")
    args = parser.parse_args()
    init_db()
    result = ingest_all(exchange=args.exchange, years=args.years, incremental=not args.full, rebuild_metrics=True)
    print(result)
