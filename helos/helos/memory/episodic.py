from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Episode:
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    action: str = ""
    context: dict | None = None
    outcome: str = ""


class EpisodicBuffer:
    def __init__(self, capacity: int = 500):
        self._episodes: deque[Episode] = deque(maxlen=capacity)

    def record(self, action: str, context: dict | None = None, outcome: str = ""):
        self._episodes.append(Episode(action=action, context=context, outcome=outcome))

    def replay(self, n: int = 10) -> list[Episode]:
        return list(self._episodes)[-n:]

    def clear(self):
        self._episodes.clear()
