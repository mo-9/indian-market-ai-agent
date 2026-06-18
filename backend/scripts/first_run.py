from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def run(cmd: list[str]) -> None:
    print("\n> " + " ".join(cmd))
    subprocess.check_call(cmd, cwd=str(ROOT))


def main() -> None:
    parser = argparse.ArgumentParser(description="Import companies, repair tickers, ingest 3Y history, and rebuild scores.")
    parser.add_argument("--years", type=int, default=3)
    parser.add_argument("--exchange", default="ALL", choices=["ALL", "NSE", "BSE"])
    parser.add_argument("--mock", action="store_true", help="Use generated mock prices instead of yfinance, useful when Yahoo is blocked.")
    args = parser.parse_args()

    seed = ROOT / "data" / "seed_companies.csv"
    run([sys.executable, "scripts/import_companies_csv.py", "--file", str(seed)])
    run([sys.executable, "scripts/repair_yahoo_tickers.py"])
    if args.mock:
        run([sys.executable, "scripts/seed_mock_prices.py", "--years", str(args.years)])
        run([sys.executable, "scripts/rebuild_scores.py"])
    else:
        run([sys.executable, "scripts/ingest_history.py", "--years", str(args.years), "--exchange", args.exchange, "--full"])

    print("\nDone. Start the API with:")
    print("uvicorn app.main:app --reload --port 8000")

if __name__ == "__main__":
    main()
