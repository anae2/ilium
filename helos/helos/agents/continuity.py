from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger("helos.agents")


@dataclass
class ContinuityRecord:
    agent_name: str
    previous_task: str = ""
    current_task: str = ""
    handoff_notes: str = ""
    context_snapshot: dict[str, Any] = field(default_factory=dict)


class ContinuityManager:
    def __init__(self):
        self._records: dict[str, ContinuityRecord] = {}

    def record_handoff(self, from_agent: str, to_agent: str, notes: str = ""):
        record = ContinuityRecord(
            agent_name=to_agent,
            previous_task=from_agent,
            handoff_notes=notes,
        )
        self._records[to_agent] = record
        logger.debug("Handoff: %s -> %s", from_agent, to_agent)

    def get_context(self, agent_name: str) -> ContinuityRecord | None:
        return self._records.get(agent_name)
