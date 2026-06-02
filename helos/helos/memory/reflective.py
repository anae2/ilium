from __future__ import annotations

import logging
from typing import Any

from helos.memory.base import MemoryEntry

logger = logging.getLogger("helos.memory")


class ReflectiveMemory:
    def __init__(self, cfg=None):
        self._client = None
        self._collection = None
        self._available = False
        try:
            import chromadb
            from helos.kernel.config import config
            cfg = cfg or config
            self._client = chromadb.PersistentClient(
                path=str(cfg.helos_home / ".chromadb")
            )
            self._collection = self._client.get_or_create_collection(
                name=cfg.memory_reflective_collection,
                metadata={"hnsw:space": "cosine"},
            )
            self._available = True
            logger.debug("Reflective memory connected to chromadb")
        except Exception as e:
            logger.warning("Reflective memory unavailable: %s", e)

    def store(self, entry: MemoryEntry) -> str | None:
        if not self._available:
            return None
        _id = entry.timestamp
        self._collection.add(
            documents=[entry.content],
            metadatas=[{"tags": ",".join(entry.tags)}],
            ids=[_id],
        )
        return _id

    def recall(self, query: str, limit: int = 10) -> list[MemoryEntry]:
        if not self._available:
            return []
        results = self._collection.query(query_texts=[query], n_results=limit)
        return [
            MemoryEntry(content=doc, tier="reflective",
                        tags=results["metadatas"][0][i].get("tags", "").split(",") if results["metadatas"] else [])
            for i, doc in enumerate(results["documents"][0])
        ]

    def entries(self) -> list[dict]:
        """Return all entries from ChromaDB as serializable dicts."""
        if not self._available:
            return []
        try:
            result = self._collection.get()
            out = []
            for i, doc in enumerate(result.get("documents", []) or []):
                meta = (result.get("metadatas") or [[]])[i] if i < len(result.get("metadatas") or []) else {}
                _id = (result.get("ids") or [""])[i] if i < len(result.get("ids") or []) else ""
                tags_str = meta.get("tags", "") if meta else ""
                out.append({
                    "content": doc,
                    "tags": [t for t in tags_str.split(",") if t] if tags_str else [],
                    "timestamp": _id,
                })
            return out
        except Exception:
            return []

    def load_entries(self, entries: list[dict]) -> int:
        """Re-add entries to ChromaDB (idempotent). Returns count loaded."""
        if not self._available:
            return 0
        count = 0
        for e in entries:
            try:
                import uuid
                _id = e.get("timestamp", str(uuid.uuid4()))
                tags = e.get("tags", [])
                try:
                    self._collection.delete(ids=[_id])
                except Exception:
                    pass
                self._collection.add(
                    documents=[e["content"]],
                    metadatas=[{"tags": ",".join(tags)}],
                    ids=[_id],
                )
                count += 1
            except Exception:
                pass
        return count
