# Development Guide

> How to work on Ilium + Helos. Standards, patterns, and the prioritized refactoring backlog.

## Repository Structure

```
C:\Ilium\                          # Root — Ilium (Node.js) + docs + config
  src\                             # Node.js source
    event-bus\                     # Daimon Event Bus (NEW)
      daimon-events.js             # Event types, categories, DutyRegistry
      daimon.js                    # Daimon class (Spirit/Soul/Body)
      daimons.js                   # 5 initial Daimon factories
      daimon-server.js             # Express + WS server (port 3001)
      bootstrap.js                 # Boot sequence
      server.js                    # AG-UI event bus (legacy, to be merged)
      index.js                     # Public API
    agents\                        # AgentManager + TaskScheduler (legacy)
    modules\                       # Module registry + modules
      system-admin\                # BaseAgent, SystemAdministratorAgent
      ilium-context-compression\   # Context compression module
      ilium-obsidian-module\       # Obsidian vault operations
      ilium-search-api\            # Search API
      vault-watcher\               # File watcher
      mcp-broker\                  # Event emitter wrapper
    self-development\              # Self-dev pipeline (dead code — pending removal)
  frontend\                        # React dashboard
    src\
      App.jsx                      # Main app (Daimon dashboard)
      hooks\useAGUIEvents.js       # WebSocket hook
      store\useAgentStore.js       # Zustand store
      components\                  # UI components
  docs\                            # Documentation (MkDocs)
  helos\                           # Python backend (separate package)
    helos\                         # Python package
      event_bridge.py              # Python ↔ Node.js bridge
      agents\                      # Agent registry, dispatch, profiles
      research\                    # Thoth research pipeline
      memory\                      # 4-tier memory system
      persona\                     # Persona engine
      kernel\                      # Boot, config, scheduler
      hermes_plugin.py             # Hermes tool registration
```

## Coding Standards

### File Naming
- **Node.js**: camelCase (`daimonServer.js`, `eventBridge.js`)
- **Python**: snake_case (`event_bridge.py`, `daimon_events.py`)
- **React**: PascalCase (`AgentStatusPanel.jsx`)
- **Docs**: lowercase with hyphens (`daimon-system.md`)

### Code Style
- Use `from __future__ import annotations` in all Python files
- Prefer modern union syntax (`str | None` over `Optional[str]`) in new Python code
- Use `async/await` over raw Promises in Node.js
- Every public function gets a docstring
- Every module gets a module-level docstring

### Documentation Standard
- Every subdirectory with >2 files gets a `README.md`
- Every public API function gets a docstring with Args/Returns
- Architecture decision records go in `helos/architectures/v1/decisions/`
- Update `docs/index.md` when adding new top-level docs

### BOM Characters
- **Never** save files with UTF-8 BOM. Use UTF-8 without BOM.
- Affects: `helos_plugin.py`, `context.py`, `cortex.py`, `bridge.py`, several `.jsx` files

## Setup

### Prerequisites
- Node.js ≥ 18
- Python ≥ 3.11
- Obsidian vault at `C:\Ilium\Ilium Vault`

### Install

```bash
# Node.js dependencies
cd C:\Ilium
npm install

# Python dependencies
cd C:\Ilium\helos
pip install -e .
```

### Run

```bash
# Start the Daimon Event Bus + all 5 Daimons
cd C:\Ilium
node src/index.js

# Verify
curl http://localhost:3001/health
curl http://localhost:3001/daimons

# Start the frontend (separate terminal)
cd C:\Ilium\frontend
npm start
# → http://localhost:3000
```

## Prioritized Refactoring Backlog

### Critical (Do Now)

| # | Issue | File(s) | Effort |
|---|-------|---------|--------|
| 1 | **Port collision**: AG-UI server and Daimon server both bind 3001 | `src/event-bus/server.js`, `daimon-server.js` | Low |
| 2 | **BOM characters** in Python and JSX files cause encoding issues | `hermes_plugin.py`, `context.py`, 4 `.jsx` files | Low |
| 3 | **Duplicate Profile classes** — `registry.py` vs `profile.py` | `helos/agents/` | Low |
| 4 | **`core/` vs `kernel/` confusion** — overlapping responsibilities | `helos/core/`, `helos/kernel/` | Medium |

### High (This Week)

| # | Issue | File(s) | Effort |
|---|-------|---------|--------|
| 5 | **Daimon handlers are all stubs** — need real tool invocation | `src/event-bus/daimons.js` | High |
| 6 | **Missing ReactFlowProvider** — WorkflowCanvas crashes at runtime | `frontend/src/App.jsx` | Low |
| 7 | **Dual WebSocket connections** — NotificationCenter opens its own WS | `NotificationCenter.jsx` | Low |
| 8 | **SystemAdminAgent god object** — 1075-line switch-case tree | `systemAdminAgent.js` | High |
| 9 | **Dead self-development code** — 5 files, never invoked | `src/self-development/` | Low |
| 10 | **Daimon persistence** — `toJSON()` exists but nothing reads/writes it | `daimon.js`, `daimon-server.js` | Medium |

### Medium (This Month)

| # | Issue | File(s) | Effort |
|---|-------|---------|--------|
| 11 | **Two agent systems** — BaseAgent/TaskScheduler vs Daimons, no integration | `src/agents/`, `src/event-bus/` | High |
| 12 | **Module registry unused by CLI** — index.js bypasses it | `src/index.js`, `moduleRegistry.js` | Medium |
| 13 | **No real tool invocation** — all agent tasks are console.log stubs | `system-admin/agents/*.js` | High |
| 14 | **Dead前端code** — 8 trusted components never rendered | `frontend/src/components/trusted/` | Low |
| 15 | **Orphaned docs** — architecture-analysis, components, sdl not in nav | `mkdocs.yml` | Low |

## Known Issues

### Event Bus
- AG-UI event types are duplicated between `server.js` and `daimon-events.js` — should be a single source of truth
- No adapter between AG-UI events and Daimon events — parallel systems with no translation
- `Daimon.toJSON()` exists but no persistence layer reads/writes it

### Frontend
- `WorkflowCanvas` stores ReactFlow instance in a variable (deprecated API)
- No ReactFlowProvider wrapper at the app root
- `NotificationCenter` creates its own WebSocket instead of consuming from `useAGUIEvents` hook
- Duplicate `AgentStatusBadge` component (root vs trusted/)

### Python
- Kali agent (31KB) is dead code — no registration, no CLI entry, no dispatch
- ResearchPipeline.run() is ~200 lines of deeply nested logic
- PersonaEngine is 370+ lines in a single `__init__.py`
- Dual vault paths confusing (`vault_path` vs `obsidian_vault_path`)

## Testing

```bash
# Node.js tests
cd C:\Ilium
npm test

# Python tests
cd C:\Ilium\helos
python -m pytest
```

## Contributing

1. Pick a refactoring item from the backlog above
2. Create a branch or work directly on main (this is a single-developer project)
3. Update relevant documentation
4. Run tests before committing
5. Update `docs/index.md` if adding new pages
