from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Profile:
    name: str
    purpose: str
    capabilities: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    context_rules: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
