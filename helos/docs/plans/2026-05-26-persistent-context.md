# Persistent Context Snapshot — Implementation Plan

> **For Hermes:** Implement task-by-task using TDD. Each task is 2-5 min.
> Commit after every task. Run `python -m helos.cortex boot` after all tasks pass.

**Goal:** Give any fresh Helos process a single command that fully restores the runtime state — memory tiers, knowledge graph, vault index, agent registry, dispatch table, and session continuity — from a versioned JSON file.

**Architecture:** A new `helos/context.py` module handles serialization/deserialization of all subsystems to/from `helos_context.json`. Two CLI entry points: `helos.ctx save` and `helos.ctx load`. The kernel boot sequence auto-loads if `helos_context.json` exists. An autosave thread snapshots state every 5 minutes. A reflect hook triggers a snapshot after each `reflect` call.

**Tech Stack:** `json`, `pathlib`, `datetime`, `threading`, `hashlib`, `atexit` (all stdlib). No new dependencies.

**Context File Location:** `C:\helos\helos_context.json`

---

## Files to Create/Modify

| Action | File |
|--------|------|
| Create | `helos/context.py` — serialization engine |
| Create | `helos/cli/__init__.py` — package marker |
| Create | `helos/cli/context_load.py` — CLI entry point |
| Create | `helos/ctx.py` — shorthand `python -m helos.ctx` |
| Create | `tests/test_context.py` — round-trip tests |
| Modify | `helos/memory/working.py` — add `entries()` + `load_entries()` |
| Modify | `helos/memory/short_term.py` — add `entries()` + `load_entries()` |
| Modify | `helos/memory/long_term.py` — add `entries()` + `load_entries()` |
| Modify | `helos/memory/reflective.py` — add `entries()` + `load_entries()` |
| Modify | `helos/kernel/config.py` — add `to_dict()`/`load_from_dict()`, context fields |
| Modify | `helos/kernel/boot.py` — autosave thread, shutdown hook, `--load-context` |
| Modify | `helos/cortex.py` — add `save-context`/`load-context` CLI, reflect hook |

---

## Task 1: Add `entries()` and `load_entries()` to WorkingMemory

**Files:** `helos/memory/working.py`

Add after `__len__`:

```python
    def entries(self) -> list[MemoryEntry]:
        return list(self._store.values())

    def load_entries(self, entries: list[dict]) -> int:
        count = 0
        for e in entries:
            try:
                entry = MemoryEntry(
                    content=e["content"], tier=e.get("tier", "working"),
                    tags=e.get("tags", []), timestamp=e.get("timestamp", ""),
                    metadata=e.get("metadata", {}),
                )
                self._store[entry.timestamp] = entry
                count += 1
            except Exception:
                pass
        return count
```

**Commit:**
```bash
git add helos/memory/working.py
git commit -m "feat: add entries/load_entries to WorkingMemory"
```

---

## Task 2: Add `entries()` and `load_entries()` to ShortTermMemory

**Files:** `helos/memory/short_term.py`

```python
    def entries(self) -> list[MemoryEntry]:
        return list(self._window)

    def load_entries(self, entries: list[dict]) -> int:
        count = 0
        for e in entries:
            try:
                entry = MemoryEntry(
                    content=e["content"], tier=e.get("tier", "short"),
                    tags=e.get("tags", []), timestamp=e.get("timestamp", ""),
                    metadata=e.get("metadata", {}),
                )
                self._window.append(entry)
                count += 1
            except Exception:
                pass
        return count
```

**Commit:**
```bash
git add helos/memory/short_term.py
git commit -m "feat: add entries/load_entries to ShortTermMemory"
```

---

## Task 3: Add `entries()` and `load_entries()` to LongTermMemory

**Files:** `helos/memory/long_term.py`

```python
    def entries(self) -> list[dict]:
        if not self._available:
            return []
        try:
            result = self._collection.get()
            return [
                {"content": doc,
                 "tags": (result["metadatas"][i].get("tags", "").split(",")
                          if result["metadatas"] and result["metadatas"][i].get("tags") else []),
                 "timestamp": result["ids"][i] if result["ids"] else ""}
                for i, doc in enumerate(result["documents"])
            ]
        except Exception:
            return []

    def load_entries(self, entries: list[dict]) -> int:
        if not self._available:
            return 0
        count = 0
        for e in entries:
            try:
                _id = e.get("timestamp", str(__import__("uuid").uuid4()))
                self._collection.add(
                    documents=[e["content"]],
                    metadatas=[{"tier": "long", "tags": ",".join(e.get("tags", []))}],
                    ids=[_id],
                )
                count += 1
            except Exception:
                pass
        return count
```

**Commit:**
```bash
git add helos/memory/long_term.py
git commit -m "feat: add entries/load_entries to LongTermMemory"
```

---

## Task 4: Add `entries()` and `load_entries()` to ReflectiveMemory

**Files:** `helos/memory/reflective.py` (same pattern as LongTermMemory, but `"tier": "reflective"`)

```python
    def entries(self) -> list[dict]:
        if not self._available:
            return []
        try:
            result = self._collection.get()
            return [
                {"content": doc,
                 "tags": (result["metadatas"][i].get("tags", "").split(",")
                          if result["metadatas"] and result["metadatas"][i].get("tags") else []),
                 "timestamp": result["ids"][i] if result["ids"] else ""}
                for i, doc in enumerate(result["documents"])
            ]
        except Exception:
            return []

    def load_entries(self, entries: list[dict]) -> int:
        if not self._available:
            return 0
        count = 0
        for e in entries:
            try:
                _id = e.get("timestamp", str(__import__("uuid").uuid4()))
                self._collection.add(
                    documents=[e["content"]],
                    metadatas=[{"tags": ",".join(e.get("tags", []))}],
                    ids=[_id],
                )
                count += 1
            except Exception:
                pass
        return count
```

**Commit:**
```bash
git add helos/memory/reflective.py
git commit -m "feat: add entries/load_entries to ReflectiveMemory"
```

---

## Task 5: Add `to_dict()`/`load_from_dict()` and context fields to HelosConfig

**Files:** `helos/kernel/config.py`

Add fields to `HelosConfig`:
```python
    context_file: Path = helos_home / "helos_context.json"
    autosave_interval_sec: int = 300
    context_enabled: bool = True
```

Replace `ensure_dirs` with:
```python
    def to_dict(self) -> dict:
        return {
            "helos_home": str(self.helos_home),
            "vault_path": str(self.vault_path),
            "obsidian_vault_path": str(self.obsidian_vault_path),
            "agents_path": str(self.agents_path),
            "architectures_path": str(self.architectures_path),
            "tools_path": str(self.tools_path),
            "research_path": str(self.research_path),
            "context_file": str(self.context_file),
            "autosave_interval_sec": self.autosave_interval_sec,
            "context_enabled": self.context_enabled,
            "log_level": self.log_level,
        }

    def load_from_dict(self, d: dict) -> None:
        for key in ("helos_home", "vault_path", "obsidian_vault_path",
                     "agents_path", "architectures_path", "tools_path",
                     "research_path", "context_file"):
            if key in d:
                setattr(self, key, Path(d[key]))
        for key in ("autosave_interval_sec", "context_enabled", "log_level"):
            if key in d:
                setattr(self, key, d[key])

    def ensure_dirs(self):
        for p in [self.vault_path, self.architectures_path, self.agents_path,
                  self.tools_path, self.research_path]:
            p.mkdir(parents=True, exist_ok=True)
```

**Commit:**
```bash
git add helos/kernel/config.py
git commit -m "feat: add to_dict, load_from_dict, context fields to HelosConfig"
```

---

## Task 6: Create `helos/context.py`

**Files:** Create `helos/context.py`

See full implementation in the plan document above. Key design decisions:
- Atomic writes via `.tmp` + `rename`
- SHA-256 checksum embedded in JSON
- Lazy imports to avoid circular deps
- Graceful degradation (Chromadb unavailable = empty entries, not crash)

**Commit:**
```bash
git add helos/context.py
git commit -m "feat: add context serialization engine"
```

---

## Task 7: Create CLI entry point

**Files:** Create `helos/cli/__init__.py` (empty) + `helos/cli/context_load.py`

The CLI supports `save`, `load`, and `status` subcommands with optional `--file` path override.

**Commit:**
```bash
git add helos/cli/__init__.py helos/cli/context_load.py
git commit -m "feat: add CLI entry point for context save/load"
```

---

## Task 8: Create shorthand `helos.ctx` + Cortex CLI commands

**Files:** Create `helos/ctx.py`, Modify `helos/cortex.py`

`helos/ctx.py`:
```python
from helos.cli.context_load import main
main()
```

In `helos/cortex.py` `_cli()`, add:
```python
        elif command == "save-context":
            from helos.context import save_context
            result = save_context(file_path=kwargs.get("file"))
        elif command == "load-context":
            from helos.context import load_context
            result = load_context(file_path=kwargs.get("file"))
```

In the `reflect` method, add autosave hook after storing:
```python
        try:
            from helos.kernel.config import config as _cfg
            if _cfg.context_enabled:
                save_context()
        except Exception:
            pass
```

**Commit:**
```bash
git add helos/ctx.py helos/cortex.py
git commit -m "feat: add save-context/load-context to Cortex CLI + reflect hook"
```

---

## Task 9: Add autosave thread and shutdown hook to boot

**Files:** Modify `helos/kernel/boot.py`

Add to `boot()` function:
```python
    import atexit, threading
    _start_autosave(cfg)
    atexit.register(_shutdown_hook, cfg)
```

If `load_context_path` is provided or `helos_context.json` exists:
```python
    if load_context_path or (cfg.context_file.exists() and cfg.context_enabled):
        from helos.context import load_context
        load_context(load_context_path or str(cfg.context_file))
```

Add helper functions:
```python
_autosave_timer = None

def _start_autosave(cfg):
    global _autosave_timer
    if not cfg.context_enabled or cfg.autosave_interval_sec <= 0:
        return
    def _tick():
        global _autosave_timer
        try:
            save_context()
        except Exception:
            pass
        _autosave_timer = threading.Timer(cfg.autosave_interval_sec, _tick)
        _autosave_timer.daemon = True
        _autosave_timer.start()
    _autosave_timer = threading.Timer(cfg.autosave_interval_sec, _tick)
    _autosave_timer.daemon = True
    _autosave_timer.start()

def _shutdown_hook(cfg):
    try:
        save_context()
    except Exception:
        pass
    if _autosave_timer:
        _autosave_timer.cancel()
```

**Commit:**
```bash
git add helos/kernel/boot.py
git commit -m "feat: add autosave thread and shutdown hook"
```

---

## Task 10: Write round-trip tests

**Files:** Create `tests/test_context.py`

Tests cover:
1. `test_save_creates_file` — basic save produces valid JSON with checksum
2. `test_checksum_verification` — tampered file fails checksum on load
3. `test_memory_round_trip` — working + short-term entries survive save/load
4. `test_config_round_trip` — config values restored
5. `test_agent_registry_round_trip` — agent list preserved
6. `test_knowledge_graph_round_trip` — nodes + edges preserved

Each test uses `tempfile.TemporaryDirectory` for isolation.

**Commit:**
```bash
git add tests/test_context.py
git commit -m "test: add round-trip context persistence tests"
```

---

## Key Design Decisions (vs. Original Plan)

| Aspect | Original Plan | Improved Plan |
|--------|--------------|---------------|
| **Dispatch serialization** | Serialized `dispatch_object` as JSON (calles are not serializable) | Only serialize action names + aliases; handlers are re-registered at import time by agent modules |
| **Vault index** | Full `vault_index` mapping in context file | Vault index lives in ChromaDB (already persisted); context file stores only memory tiers |
| **Encryption** | Mentioned Fernet encryption | Omitted for v1 — can be added later; file permissions are sufficient for single-user local setup |
| **Migration** | Separate migration module for each version | Version field checked at load; graceful degradation for missing fields |
| **Autosave** | Background thread with temp file rename | Same, but daemon timer (no join needed) + `atexit` for guaranteed shutdown save |
| **Reflect hook** | "Add hook" (vague) | Concrete: `save_context()` called after every `cortex.reflect()` call |
| **Checksum** | SHA-256 mentioned but placement unclear | Checksum computed on entire payload minus `__checksum` field, verified before any state mutation |
| **Session block** | Serialized session logs | Omitted — sessions are ephemeral; memory tiers already capture meaningful state |

## Security Notes

- File written with restrictive permissions where possible (Windows ACL inherited)
- SHA-256 checksum prevents silent corruption
- For multi-user or cloud deployments, wrap with `cryptography.Fernet` (v2 enhancement)

## Estimated Effort

| Phase | Tasks | Time |
|-------|-------|------|
| Memory serialization helpers | 1-4 | 30 min |
| Config serialization | 5 | 10 min |
| Context engine | 6 | 30 min |
| CLI + Cortex integration | 7-8 | 20 min |
| Autosave + boot integration | 9 | 20 min |
| Tests | 10 | 30 min |
| **Total** | | **~2.5 hours** |
