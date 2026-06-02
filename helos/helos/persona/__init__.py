"""
Persona system for Helos.

Provides identity, memory, and don/doff mechanics for agent personas.

Modules:
    identity.py    — PersonaIdentity dataclass
    memory.py      — PersonaMemory (tiered memory per persona)
    mask.py        — PersonaMask (don/doff mechanism + registry)
    engine.py      — PersonaEngine (top-level coordinator)
"""

from __future__ import annotations

from helos.persona.identity import PersonaIdentity
from helos.persona.memory import PersonaMemory
from helos.persona.mask import PersonaMask, PersonaRegistry
from helos.persona.engine import PersonaEngine, engine

__all__ = [
    "PersonaIdentity",
    "PersonaMemory",
    "PersonaMask",
    "PersonaRegistry",
    "PersonaEngine",
    "engine",
]
