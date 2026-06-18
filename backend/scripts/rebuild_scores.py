from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db import init_db
from app.services.analytics import rebuild_all_metrics


if __name__ == "__main__":
    init_db()
    count = rebuild_all_metrics()
    print(f"Rebuilt metrics for {count} companies")
