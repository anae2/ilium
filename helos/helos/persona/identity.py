"""PersonaIdentity — the definition of a persona's identity."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PersonaIdentity:
    """The definition of a persona — its name, purpose, traits, and rules.

    This is the persistent, immutable identity record. The persona's
    *state* (memories, active status) lives separately in the mask.
    """
    name: str
    purpose: str = ""
    traits: list[str] = field(default_factory=list)
    voice: str = ""
    affinities: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    source_file: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "purpose": self.purpose,
            "traits": self.traits,
            "voice": self.voice,
            "affinities": self.affinities,
            "constraints": self.constraints,
        }

    @staticmethod
    def from_dict(d: dict) -> PersonaIdentity:
        return PersonaIdentity(
            name=d.get("name", ""),
            purpose=d.get("purpose", ""),
            traits=d.get("traits", []),
            voice=d.get("voice", ""),
            affinities=d.get("affinities", []),
            constraints=d.get("constraints", []),
            source_file=d.get("source_file", ""),
        )

    def to_prompt(self) -> str:
        lines = [
            f"## Persona: {self.name}",
            f"Purpose: {self.purpose}",
            f"Voice: {self.voice}",
            f"Traits: {', '.join(self.traits)}",
        ]
        if self.affinities:
            lines.append(f"Affinities: {', '.join(self.affinities)}")
        if self.constraints:
            for c in self.constraints:
                lines.append(f"Constraint: {c}")
        return "\n".join(lines)
