from __future__ import annotations

import logging

logger = logging.getLogger("helos.helen")


class EvolutionTracker:
    def __init__(self):
        self._milestones: list[dict] = []

    def record(self, event: str, details: dict | None = None):
        self._milestones.append({"event": event, "details": details or {}})
        logger.info("Evolution milestone: %s", event)

    def history(self) -> list[dict]:
        return list(self._milestones)
