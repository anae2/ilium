from __future__ import annotations

from datetime import datetime, timezone


class EsotericCalendar:
    def today(self) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "gregorian": now.strftime("%Y-%m-%d"),
            "day_of_year": now.timetuple().tm_yday,
            "weekday": now.strftime("%A"),
        }
