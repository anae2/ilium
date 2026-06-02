from __future__ import annotations

from collections import OrderedDict
from typing import Any

from helos.memory.base import MemoryEntry


class WorkingMemory:
    def __init__(self, capacity: int = 100):
        self._store: OrderedDict[str, MemoryEntry] = OrderedDict()
        self.capacity = capacity

    def store(self, entry: MemoryEntry) -> str:
        key = entry.timestamp
        self._store[key] = entry
        if len(self._store) > self.capacity:
            self._store.popitem(last=False)
        return key

    def recall(self, query: str, limit: int = 10) -> list[MemoryEntry]:
        q = query.lower()
        results = []
        for entry in reversed(self._store.values()):
            if q in entry.content.lower():
                results.append(entry)
                if len(results) >= limit:
                    break
        return results

    def clear(self):
        self._store.clear()

    def __len__(self) -> int:
        return len(self._store)

    def entries(self) -> list[MemoryEntry]:
        """Return all entries as a list (oldest first)."""
        return list(self._store.values())

    def load_entries(self, entries: list[dict]) -> int:
        """Restore entries from serialized dicts. Returns count loaded."""
        count = 0
        for e in entries:
            try:
                entry = MemoryEntry(
                    content=e["content"],
                    tier=e.get("tier", "working"),
                    tags=e.get("tags", []),
                    timestamp=e.get("timestamp", ""),
                    metadata=e.get("metadata", {}),
                )
                self._store[entry.timestamp] = entry
                count += 1
            except Exception:
                pass
        return count
