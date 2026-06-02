from __future__ import annotations

from collections import deque
from typing import Any

from helos.memory.base import MemoryEntry


class ShortTermMemory:
    def __init__(self, window_size: int = 50):
        self._window: deque[MemoryEntry] = deque(maxlen=window_size)

    def store(self, entry: MemoryEntry) -> None:
        self._window.append(entry)

    def recall(self, query: str, limit: int = 10) -> list[MemoryEntry]:
        q = query.lower()
        results = []
        for entry in reversed(self._window):
            if q in entry.content.lower():
                results.append(entry)
                if len(results) >= limit:
                    break
        return results

    def recent(self, n: int = 10) -> list[MemoryEntry]:
        return list(self._window)[-n:]

    def clear(self):
        self._window.clear()

    def __len__(self) -> int:
        return len(self._window)

    def entries(self) -> list[MemoryEntry]:
        """Return all entries as a list (oldest first)."""
        return list(self._window)

    def load_entries(self, entries: list[dict]) -> int:
        """Restore entries from serialized dicts. Returns count loaded."""
        count = 0
        for e in entries:
            try:
                entry = MemoryEntry(
                    content=e["content"],
                    tier=e.get("tier", "short"),
                    tags=e.get("tags", []),
                    timestamp=e.get("timestamp", ""),
                    metadata=e.get("metadata", {}),
                )
                self._window.append(entry)
                count += 1
            except Exception:
                pass
        return count
