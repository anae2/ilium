from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.helen")


class HelenModel:
    def __init__(self):
        self._profile: dict[str, Any] = {
            "name": "Helen",
            "preferences": {},
            "goals": [],
            "patterns": {},
            "observed_traits": [],
        }

    def update(self, observation: dict[str, Any]):
        for key, value in observation.items():
            self._profile[key] = value
        logger.debug("Helen model updated")

    def get_insight(self) -> dict[str, Any]:
        return self._profile

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self._profile, indent=2), encoding="utf-8")

    def load(self, path: Path) -> None:
        if path.exists():
            self._profile = json.loads(path.read_text(encoding="utf-8"))


helen_model = HelenModel()
