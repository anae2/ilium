from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentContext:
    agent_name: str
    session_id: str = ""
    task: str = ""
    relevant_memories: list[str] = field(default_factory=list)
    available_tools: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_name": self.agent_name,
            "session_id": self.session_id,
            "task": self.task,
            "relevant_memories": self.relevant_memories,
            "available_tools": self.available_tools,
            "constraints": self.constraints,
        }


class ContextBuilder:
    def __init__(self):
        self._global_context: dict[str, Any] = {}

    def set_global(self, key: str, value: Any):
        self._global_context[key] = value

    def build(self, agent_name: str, task: str = "") -> AgentContext:
        return AgentContext(
            agent_name=agent_name,
            task=task,
            relevant_memories=list(self._global_context.get("memories", [])),
            available_tools=list(self._global_context.get("tools", [])),
        )
