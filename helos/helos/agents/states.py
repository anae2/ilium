from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.agents")


class AgentStateManager:
    def __init__(self, states_dir: Path | None = None):
        from helos.kernel.config import config
        self._dir = states_dir or (config.helos_home / "architectures" / "states")
        self._dir.mkdir(parents=True, exist_ok=True)

    def save(self, agent_name: str, state: dict[str, Any]) -> Path:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        path = self._dir / f"{agent_name}_{ts}.json"
        payload = {
            "agent": agent_name,
            "timestamp": ts,
            "state": state,
        }
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        logger.debug("Saved state for %s: %s", agent_name, path)
        return path

    def load_latest(self, agent_name: str) -> dict[str, Any] | None:
        files = sorted(self._dir.glob(f"{agent_name}_*.json"), reverse=True)
        if not files:
            return None
        return json.loads(files[0].read_text(encoding="utf-8")).get("state", {})
