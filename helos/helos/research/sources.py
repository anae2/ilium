"""Source tracking — provenance, ranking, and deduplication.

Each source discovered during research is recorded in a SourceProvenance
record with its URL, access time, excerpt, and relevance score.  The
SourceTracker aggregates and deduplicates across a research session.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class SourceProvenance:
    url: str
    title: str = ""
    snippet: str = ""
    accessed_at: float = 0.0
    relevance: float = 0.5
    depth: int = 0
    content_hash: str = ""

    def __post_init__(self):
        if self.accessed_at == 0.0:
            self.accessed_at = time.time()

    def to_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "title": self.title,
            "snippet": self.snippet[:200] if self.snippet else "",
            "accessed_at": self.accessed_at,
            "relevance": round(self.relevance, 2),
            "depth": self.depth,
        }


class SourceTracker:
    """Tracks and deduplicates sources across a research run."""

    def __init__(self):
        self._sources: dict[str, SourceProvenance] = {}

    def add(self, url: str, title: str = "", snippet: str = "",
            relevance: float = 0.5, depth: int = 0) -> SourceProvenance:
        existing = self._sources.get(url)
        if existing:
            existing.relevance = max(existing.relevance, relevance)
            if snippet and len(snippet) > len(existing.snippet):
                existing.snippet = snippet
            return existing

        src = SourceProvenance(
            url=url,
            title=title,
            snippet=snippet,
            relevance=relevance,
            depth=depth,
        )
        self._sources[url] = src
        return src

    def add_batch(self, sources: list[dict]) -> list[SourceProvenance]:
        return [
            self.add(**s) if isinstance(s, dict) else s
            for s in sources
        ]

    def all(self) -> list[SourceProvenance]:
        return list(self._sources.values())

    def sorted(self, key: str = "relevance") -> list[SourceProvenance]:
        return sorted(self._sources.values(), key=lambda s: getattr(s, key, 0), reverse=True)

    def count(self) -> int:
        return len(self._sources)

    def manifest(self) -> dict:
        return {
            "total_sources": self.count(),
            "sources": [s.to_dict() for s in self.sorted()],
        }

    def clear(self):
        self._sources.clear()
