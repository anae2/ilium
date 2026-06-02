# Helos Backend Architecture

> Python backend for the Daimon System. Runs as a standalone package, communicates with Ilium via HTTP.

## Package Structure

| Module | Files | Purpose |
|--------|-------|---------|
| `kernel/` | 4 | Config, boot, lifecycle, scheduler |
| `agents/` | 7 | Registry, dispatch, loader, profiles, states, Kali (dead code) |
| `memory/` | 9 | 4-tier memory (working/short/long/reflective) + consolidation |
| `research/` | 22 | Thoth research pipeline, skills, protocols, relevance |
| `persona/` | 1 | Persona engine (identity, mask, memory) — 370+ lines |
| `knowledge/` | 5 | Obsidian vault integration, knowledge graph |
| `helen/` | 5 | Helen model, journal, evolution, timeline |
| `esoteric/` | 6 | Astrology, alchemy, ritual, calendar, elements |
| `meta/` | 4 | Architect (Vishwakarma), code generation, diff, review |
| `lingua/` | 4 | Translation, optimization |
| `reflection/` | 4 | Philosophy, reports, optimization, efficiency |
| `projects/` | 4 | Project lifecycle |
| `thoth/` | 4 | Thoth brain, gap analyzer, synthesizer, excalidraw reader |
| `api/` | 2 | REST API stubs (projects, research) |
| `event_bridge.py` | 1 | Python ↔ Node.js event bridge |
| `hermes_plugin.py` | 1 | Hermes tool registration |
| `context.py` | 1 | Context persistence (JSON snapshots) |
| `cortex.py` | 1 | AgentCortex CLI bridge |
| `bridge.py` | 1 | Tool bridge wrapper |
| `git.py` | 1 | Git governance (Kali) |

## Key Subsystems

### Event Bridge (`event_bridge.py`)

HTTP client that lets Python publish events to the Node.js Daimon Event Bus:

```python
from helos.event_bridge import get_bridge
bridge = get_bridge()
bridge.publish('research.query', {'query': '...', 'depth': 'deep'})
status = bridge.get_daimon_status('thoth')
duties = bridge.get_duties()
```

Methods: `publish()`, `get_daimon_status()`, `get_daimon_soul()`, `register_duty()`, `resolve_duty()`, `send_message()`, `get_status()`.

### Memory System (4 Tiers)

| Tier | Backend | Scope | Use |
|------|---------|-------|-----|
| Working | In-memory dict | Session | Transient context, active reasoning |
| Short-term | In-memory list | Recent sessions | Session continuity |
| Long-term | ChromaDB `helos_long_term` | Permanent | Learned facts, experiences |
| Reflective | ChromaDB `helos_reflective` | Permanent | Patterns, lessons, self-knowledge |

Plus: Obsidian vault index (`helos_obsidian_index`) for semantic search across vault notes.

### Agent System

**Registry** (`agents/registry.py`): Singleton `AgentRegistry` with `AgentProfile` objects. Supports discovery from `.json`, `.yaml`, `.md` files.

**Dispatch** (`agents/dispatch.py`): Maps `agent → action → Callable`. Registration at import time. Currently only Thoth is registered with 20+ actions.

**Loader** (`agents/loader.py`): `load_agent_manifest()` loads YAML/JSON, validates, registers, seeds memory.

### Persona Engine (`persona/__init__.py`)

- `PersonaIdentity`: Name, purpose, traits, voice, affinities, constraints
- `PersonaMask`: Don/doff mechanism with per-persona ChromaDB memory
- `PersonaEngine`: Top-level coordinator (discover, don, doff, speak, reflect)
- Active persona persisted to `.helos/active_persona.json`

### Kernel (`kernel/`)

- `config.py`: Pydantic settings with env vars (HELOS_* prefix)
- `boot.py`: Boot sequence — validate env, init memory, restore context, load agents, start scheduler
- `lifecycle.py`: Shutdown hooks

## Boot Sequence

```
1. Validate directories exist
2. Initialize 4 memory tiers (working → short → long → reflective)
3. Restore context from helos_context.json (if exists)
4. Load agent registry (discover .yaml/.md files)
5. Start scheduler (async event loop)
6. Start autosave thread (periodic context snapshots)
7. Register atexit shutdown hook
```

## Configuration

Config lives in `kernel/config.py` as a Pydantic `BaseSettings` class:

| Setting | Default | Env Var |
|---------|---------|---------|
| `helos_home` | `C:\Ilium\helos` | `HELOS_HOME` |
| `vault_path` | `helos/vault` | `HELOS_VAULT_PATH` |
| `obsidian_vault_path` | `~/Documents/Obsidian Vault` | `HELOS_OBSIDIAN_PATH` |
| `log_level` | `INFO` | `HELOS_LOG_LEVEL` |
| `hermes_provider` | `anthropic` | `HELOS_HERMES_PROVIDER` |

## Known Issues

- **BOM characters** in `hermes_plugin.py`, `context.py`, `cortex.py`, `bridge.py` — strip to prevent encoding issues
- **Duplicate Profile classes** — `registry.py::AgentProfile` (used) vs `profile.py::Profile` (unused)
- **`core/` vs `kernel/`** — overlapping responsibilities, consolidate into `kernel/`
- **Kali dead code** — 31KB pruning module, never registered or invoked
- **PersonaEngine too large** — 370+ lines in `__init__.py`, split into submodules
- **No tests directory** — referenced in docs but never created

## Integration with Ilium

```
Helos Python                    Ilium Node.js
─────────────                   ─────────────
event_bridge.py  ──HTTP POST──► daimon-server.js
                   (port 3001)   Duty Registry
                                  │
                                  ▼
                               Daimons (thoth, ptah,
                               seshat, maat, anpu)
                                  │
                                  ▼
                               WebSocket broadcast
                                  │
                                  ▼
                               Frontend (React)
```

See [Daimon Architecture](daimon-system.md) for the Node.js side.
