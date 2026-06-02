"""PersonaEngine — top-level coordinator for the persona system."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from helos.persona.identity import PersonaIdentity
from helos.persona.memory import PersonaMemory
from helos.persona.mask import PersonaMask, PersonaRegistry, current_mask, _save_active_persona
from helos.kernel.config import config as _config

logger = logging.getLogger("helos.persona.engine")


class PersonaEngine:
    """Top-level coordinator for the persona system.

    Usage::

        from helos.persona import engine
        engine.discover()                     # load persona files
        engine.don("scribe")                  # activate scribe persona
        engine.speak("I have an insight...")  # log to persona's memory
        engine.current()                      # -> PersonaMask
        engine.doff()                         # deactivate
    """

    def __init__(self):
        self.registry = PersonaRegistry()
        self._boot_discover()

    def _boot_discover(self):
        cfg = _config
        candidates = [
            cfg.helos_home / "personas",
            cfg.agents_path / "helen",
        ]
        for d in candidates:
            if d.exists():
                try:
                    self.registry.discover(d)
                except Exception:
                    pass

    def discover(self, directory: str | Path | None = None) -> int:
        if directory:
            return self.registry.discover(directory)
        total = 0
        cfg = _config
        for d in [cfg.helos_home / "personas", cfg.agents_path / "helen"]:
            if d.exists():
                total += self.registry.discover(d)
        return total

    def register(self, identity: PersonaIdentity):
        self.registry.register(identity)

    def don(self, name: str) -> dict:
        ident = self.registry.get(name)
        if not ident:
            registered = [p.name for p in self.registry.list()]
            return {"status": "error",
                    "reason": f"Unknown persona: {name}. Known: {registered}"}
        mask = PersonaMask(ident)
        mask.don()
        return {"status": "donned", "persona": ident.name,
                "purpose": ident.purpose, "traits": ident.traits,
                "donned_at": mask.donned_at}

    def doff(self) -> dict:
        mask = current_mask()
        if not mask:
            return {"status": "no_active_persona"}
        return mask.doff()

    def current(self) -> dict | None:
        mask = current_mask()
        return mask.to_dict() if mask else None

    def speak(self, content: str, tags: list[str] | None = None) -> dict:
        mask = current_mask()
        if not mask:
            return {"status": "error", "reason": "No active persona. Don one first."}
        tagged = (tags or []) + ["persona", mask.identity.name]
        key = mask.memory.store("reflective", content, tags=tagged,
                                metadata={"persona": mask.identity.name})
        return {"status": "ok", "persona": mask.identity.name,
                "content_preview": content[:100], "entry_key": key}

    def reflect(self, content: str, tags: list[str] | None = None) -> dict:
        mask = current_mask()
        if not mask:
            return {"status": "error", "reason": "No active persona."}
        tagged = (tags or []) + ["persona", mask.identity.name, "reflection"]
        key = mask.memory.store("reflective", content, tags=tagged,
                                metadata={"persona": mask.identity.name, "type": "reflection"})
        return {"status": "ok", "persona": mask.identity.name,
                "type": "reflection", "content_preview": content[:100], "entry_key": key}

    def recall(self, query: str = "", limit: int = 10) -> dict:
        mask = current_mask()
        if not mask:
            return {"status": "error", "reason": "No active persona."}
        results = mask.memory.recall(query, limit=limit)
        return {"status": "ok", "persona": mask.identity.name, "results": results}

    def identity_prompt(self, name: str) -> str:
        ident = self.registry.get(name)
        if not ident:
            return f"Unknown persona: {name}"
        return ident.to_prompt()

    def list(self) -> list[dict]:
        return [p.to_dict() for p in self.registry.list()]


# Module-level singleton
engine = PersonaEngine()
