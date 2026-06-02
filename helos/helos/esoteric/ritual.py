from __future__ import annotations

from datetime import datetime, timezone


class RitualEngine:
    def __init__(self):
        self._rituals: list[dict] = []

    def schedule(self, name: str, time: str, category: str = ""):
        self._rituals.append({
            "name": name,
            "time": time,
            "category": category,
            "created": datetime.now(timezone.utc).isoformat(),
        })

    def upcoming(self) -> list[dict]:
        return self._rituals

    def today(self, category: str = "") -> list[dict]:
        return self._rituals
