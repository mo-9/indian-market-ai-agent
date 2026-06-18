from __future__ import annotations

import argparse
import math
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import fetch_all, init_db
from app.services.analytics import rebuild_all_metrics
from app.services.repository import upsert_prices


def business_days(start: date, end: date):
    d = start
    while d <= end:
        if d.weekday() < 5:
            yield d
        d += timedelta(days=1)


def generate_prices(company_id: int, seed: int, years: int):
    rng = random.Random(seed + company_id)
    end = date.today()
    start = end - timedelta(days=years * 366)
    price = rng.uniform(80, 2500)
    drift = rng.uniform(-0.0001, 0.0009)
    vol = rng.uniform(0.008, 0.025)
    rows = []
    for d in business_days(start, end):
        shock = rng.gauss(drift, vol)
        price = max(5, price * math.exp(shock))
        high = price * (1 + rng.uniform(0, 0.02))
        low = price * (1 - rng.uniform(0, 0.02))
        open_price = price * (1 + rng.uniform(-0.01, 0.01))
        volume = rng.randint(50_000, 8_000_000)
        rows.append(
            {
                "trade_date": d.isoformat(),
                "open": open_price,
                "high": max(high, open_price, price),
                "low": min(low, open_price, price),
                "close": price,
                "adj_close": price,
                "volume": volume,
            }
        )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    init_db()
    companies = fetch_all("SELECT id FROM companies ORDER BY id")
    total = 0
    for c in companies:
        rows = generate_prices(int(c["id"]), args.seed, args.years)
        total += upsert_prices(int(c["id"]), rows)
    metrics = rebuild_all_metrics()
    print(f"Inserted/updated {total} mock price rows. Rebuilt metrics for {metrics} companies.")
