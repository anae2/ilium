from __future__ import annotations

from datetime import datetime, timezone


class Timeline:
    def __init__(self):
        self._events: list[dict] = []

    def add_event(self, title: str, category: str = "", description: str = ""):
        self._events.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "title": title,
            "category": category,
            "description": description,
        })

    def by_category(self, category: str) -> list[dict]:
        return [e for e in self._events if e["category"] == category]

    def recent(self, n: int = 10) -> list[dict]:
        return self._events[-n:]
