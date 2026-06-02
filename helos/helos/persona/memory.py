"""PersonaMemory — tiered memory scoped to a single persona."""

from __future__ import annotations

import logging
from typing import Any

from helos.memory.base import MemoryEntry
from helos.kernel.config import config as _config

logger = logging.getLogger("helos.persona.memory")


class PersonaMemory:
    """Tiered memory scoped to a single persona.

    - working / short: in-memory, per-process
    - long / reflective: separate ChromaDB collections per persona
      (``persona_<name>_long``, ``persona_<name>_reflective``)
    """

    def __init__(self, persona_name: str):
        self._name = persona_name
        from helos.memory.working import WorkingMemory
        from helos.memory.short_term import ShortTermMemory
        self.working = WorkingMemory(capacity=100)
        self.short = ShortTermMemory(window_size=50)

        # ChromaDB tiers — separate collections per persona
        self._long = None
        self._reflective = None
        self._long_available = False
        self._reflective_available = False
        self._init_chromadb()

    def _init_chromadb(self):
        try:
            import chromadb
            cfg = _config
            client = chromadb.PersistentClient(path=str(cfg.helos_home / ".chromadb"))
            self._long = client.get_or_create_collection(
                name=f"persona_{self._name}_long",
                metadata={"hnsw:space": "cosine"},
            )
            self._reflective = client.get_or_create_collection(
                name=f"persona_{self._name}_reflective",
                metadata={"hnsw:space": "cosine"},
            )
            self._long_available = True
            self._reflective_available = True
        except Exception:
            pass  # gracefully degrade — queries just return empty

    def store(self, tier: str, content: str,
              tags: list[str] | None = None,
              metadata: dict | None = None) -> str | None:
        entry = MemoryEntry(content=content, tier=tier,
                            tags=tags or [], metadata=metadata or {})
        _id = entry.timestamp

        if tier == "working":
            return self.working.store(entry)
        elif tier == "short":
            self.short.store(entry)
            return _id
        elif tier == "long":
            if self._long_available and self._long:
                self._long.add(
                    documents=[content],
                    metadatas=[{"tags": ",".join(tags or []), "persona": self._name}],
                    ids=[_id],
                )
                return _id
        elif tier == "reflective":
            if self._reflective_available and self._reflective:
                self._reflective.add(
                    documents=[content],
                    metadatas=[{"tags": ",".join(tags or [])}],
                    ids=[_id],
                )
                return _id
        return None

    def recall(self, query: str,
               tiers: list[str] | None = None,
               limit: int = 10) -> list[dict]:
        if tiers is None:
            tiers = ["working", "short", "long", "reflective"]
        results = []
        seen = set()

        for tier in tiers:
            try:
                if tier == "working":
                    entries = self.working.recall(query, limit=limit)
                elif tier == "short":
                    entries = self.short.recall(query, limit=limit)
                elif tier == "long" and self._long_available:
                    entries = self._query_chroma(self._long, query, limit)
                elif tier == "reflective" and self._reflective_available:
                    entries = self._query_chroma(self._reflective, query, limit)
                else:
                    continue

                for e in entries:
                    dedup = e.content[:100]
                    if dedup not in seen:
                        seen.add(dedup)
                        results.append({
                            "tier": tier,
                            "content": e.content,
                            "tags": e.tags,
                            "timestamp": e.timestamp,
                        })
            except Exception:
                pass

        return results[:limit * len(tiers)]

    def _query_chroma(self, collection, query: str, limit: int) -> list:
        from helos.memory.base import MemoryEntry
        q = collection.query(query_texts=[query], n_results=limit)
        entries = []
        for i, doc in enumerate(q["documents"][0]):
            tags = q["metadatas"][0][i].get("tags", "").split(",") if q["metadatas"] else []
            entries.append(MemoryEntry(content=doc, tags=tags))
        return entries

    def recent_short(self, n: int = 10) -> list[dict]:
        return [
            {"content": e.content[:200], "tags": e.tags, "timestamp": e.timestamp}
            for e in self.short.recent(n)
        ]

    def reflections(self, limit: int = 10) -> list[dict]:
        return self.recall("", tiers=["reflective"], limit=limit)

    def clear(self):
        self.working.clear()
        self.short.clear()
