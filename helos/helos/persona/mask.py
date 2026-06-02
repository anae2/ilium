"""PersonaMask — don/doff mechanism and persona registry."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from helos.persona.identity import PersonaIdentity
from helos.persona.memory import PersonaMemory
from helos.kernel.config import config as _config

logger = logging.getLogger("helos.persona.mask")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Active persona state file ────────────────────────────────────────────

def _state_path() -> Path:
    return _config.helos_home / ".helos" / "active_persona.json"


def _save_active_persona(name: str, donned_at: str):
    path = _state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(
        {"name": name, "donned_at": donned_at}, indent=2
    ), encoding="utf-8")


def _load_active_persona() -> dict | None:
    path = _state_path()
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _clear_active_persona():
    path = _state_path()
    if path.exists():
        path.unlink()


# ── PersonaMask ──────────────────────────────────────────────────────────

class PersonaMask:
    """The don/doff mechanism that overlays a persona onto an agent.

    When **donned**, the persona's identity and memory become the active
    context for all agent interactions. Actions are logged to the
    persona's reflective memory.
    """

    def __init__(self, identity: PersonaIdentity):
        self.identity = identity
        self.memory = PersonaMemory(identity.name)
        self._donned_at: str | None = None
        self._active = False

    def don(self) -> PersonaMask:
        """Activate this mask. Replaces any currently active mask."""
        global _active_mask
        if _active_mask is not None and _active_mask is not self:
            _active_mask.doff()
        self._donned_at = _now()
        self._active = True
        _active_mask = self
        _save_active_persona(self.identity.name, self._donned_at)
        self.memory.store("reflective",
                          f"--- persona donned at {self._donned_at} ---",
                          tags=["persona", "mask", "don"])
        return self

    def doff(self) -> dict:
        """Deactivate this mask."""
        global _active_mask
        if not self._active:
            return {"status": "already_inactive", "persona": self.identity.name}
        self._active = False
        if _active_mask is self:
            _active_mask = None
        _clear_active_persona()
        doffed_at = _now()
        self.memory.store("reflective",
                          f"--- persona doffed at {doffed_at} (duration: {self._duration_str()}) ---",
                          tags=["persona", "mask", "doff"])
        return {"status": "doffed", "persona": self.identity.name,
                "donned_at": self._donned_at, "doffed_at": doffed_at,
                "duration": self._duration_str()}

    @property
    def active(self) -> bool:
        return self._active

    @property
    def donned_at(self) -> str | None:
        return self._donned_at

    def _duration_str(self) -> str:
        if not self._donned_at:
            return "0s"
        try:
            start = datetime.fromisoformat(self._donned_at[:26])
            delta = (datetime.now().astimezone() - start).total_seconds()
            if delta < 0:
                delta = 0
            if delta < 60:
                return f"{delta:.0f}s"
            return f"{delta/60:.1f}m"
        except Exception:
            return "unknown"

    def to_dict(self) -> dict:
        return {
            "identity": self.identity.to_dict(),
            "active": self._active,
            "donned_at": self._donned_at,
        }


# Module-level active mask singleton
_active_mask: PersonaMask | None = None


def current_mask() -> PersonaMask | None:
    """Get the currently active persona mask, restoring from disk if needed."""
    global _active_mask
    if _active_mask is not None:
        return _active_mask
    saved = _load_active_persona()
    if saved:
        name = saved.get("name", "")
        ident = PersonaRegistry().get(name)
        if ident:
            mask = PersonaMask(ident)
            mask._donned_at = saved.get("donned_at", _now())
            mask._active = True
            _active_mask = mask
            return mask
        else:
            _clear_active_persona()
    return None


# ── PersonaRegistry ──────────────────────────────────────────────────────

class PersonaRegistry:
    """Registry of all known persona identities."""

    def __init__(self):
        self._personas: dict[str, PersonaIdentity] = {}
        self._paths: list[Path] = []

    def register(self, identity: PersonaIdentity):
        self._personas[identity.name.lower()] = identity

    def unregister(self, name: str):
        self._personas.pop(name.lower(), None)

    def get(self, name: str) -> PersonaIdentity | None:
        return self._personas.get(name.lower())

    def list(self) -> list[PersonaIdentity]:
        return list(self._personas.values())

    def discover(self, directory: str | Path) -> int:
        d = Path(directory)
        if not d.exists():
            return 0
        count = 0
        for f in sorted(d.glob("*.md")) + sorted(d.glob("*.yaml")) + sorted(d.glob("*.json")):
            try:
                identity = self._parse_persona_file(f)
                if identity:
                    identity.source_file = str(f)
                    self.register(identity)
                    count += 1
            except Exception as e:
                logger.warning("Failed to load persona from %s: %s", f, e)
        self._paths.append(d)
        return count

    def _parse_persona_file(self, path: Path) -> PersonaIdentity | None:
        raw = path.read_text(encoding="utf-8", errors="replace")
        m = re.match(r"^---\s*\n(.*?)\n---", raw, re.DOTALL)
        if m:
            import yaml
            data = yaml.safe_load(m.group(1))
            if isinstance(data, dict):
                return PersonaIdentity(
                    name=data.get("name", path.stem),
                    purpose=data.get("purpose", ""),
                    traits=data.get("traits", []),
                    voice=data.get("voice", ""),
                    affinities=data.get("affinities", []),
                    constraints=data.get("constraints", []),
                    source_file=str(path),
                )
        if path.suffix == ".json":
            import json
            data = json.loads(raw)
            if isinstance(data, dict):
                return PersonaIdentity.from_dict(data)
        return PersonaIdentity(name=path.stem, source_file=str(path))
