from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.config import settings
from app.services.ingestion import ingest_all


def seconds_until_next_run() -> float:
    tz = ZoneInfo(settings.update_timezone)
    now = datetime.now(tz)
    target = now.replace(hour=settings.daily_update_hour, minute=settings.daily_update_minute, second=0, microsecond=0)
    if target <= now:
        target = target + timedelta(days=1)
    return max((target - now).total_seconds(), 1.0)


async def daily_update_loop() -> None:
    while True:
        await asyncio.sleep(seconds_until_next_run())
        try:
            await asyncio.to_thread(
                ingest_all,
                "ALL",
                settings.default_history_years,
                True,
                True,
            )
        except Exception:
            # This is intentionally swallowed so the scheduler keeps running.
            # The manual endpoint can be used to inspect/update again.
            await asyncio.sleep(60)
