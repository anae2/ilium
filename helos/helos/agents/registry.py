from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.agents")


class AgentProfile:
    def __init__(self, name: str, purpose: str = "", capabilities: list[str] | None = None,
                 constraints: list[str] | None = None, metadata: dict | None = None):
        self.name = name
        self.purpose = purpose
        self.capabilities = capabilities or []
        self.constraints = constraints or []
        self.metadata = metadata or {}


class AgentRegistry:
    def __init__(self):
        self._agents: dict[str, AgentProfile] = {}

    def register(self, profile: AgentProfile):
        self._agents[profile.name] = profile
        logger.debug("Registered agent: %s", profile.name)

    def discover(self, path: Path | None = None):
        if not path:
            return
        if not path.is_dir():
            return
        for f in sorted(path.rglob("*")):
            if f.name.startswith(".") or f.suffix not in (".json", ".yaml", ".yml", ".md"):
                continue
            try:
                text = f.read_text(encoding="utf-8")
                if f.suffix == ".md":
                    data = self._parse_frontmatter(text)
                else:
                    data = json.loads(text) if f.suffix == ".json" else self._parse_yaml(text)
                if data and "name" in data:
                    self.register(AgentProfile(**data))
            except Exception as e:
                logger.debug("Failed to load agent from %s: %s", f, e)

    @staticmethod
    def _parse_frontmatter(text: str) -> dict | None:
        if not text.startswith("---"):
            return None
        parts = text.split("---", 2)
        if len(parts) < 3:
            return None
        return AgentRegistry._parse_yaml(parts[1])

    @staticmethod
    def _parse_yaml(text: str) -> dict | None:
        try:
            import yaml
            return yaml.safe_load(text)
        except ImportError:
            return None

    def get(self, name: str) -> dict[str, Any] | None:
        profile = self._agents.get(name)
        if not profile:
            return None
        return {
            "name": profile.name,
            "purpose": profile.purpose,
            "capabilities": profile.capabilities,
            "constraints": profile.constraints,
            "metadata": profile.metadata,
        }

    def list_agents(self) -> list[dict[str, Any]]:
        return [
            {"name": a.name, "purpose": a.purpose, "capabilities": a.capabilities}
            for a in self._agents.values()
        ]

    def discover_by_capability(self, capability: str) -> list[AgentProfile]:
        cap_lower = capability.lower()
        return [
            a for a in self._agents.values()
            if any(cap_lower in c.lower() for c in a.capabilities)
        ]

    def __len__(self) -> int:
        return len(self._agents)


registry = AgentRegistry()
