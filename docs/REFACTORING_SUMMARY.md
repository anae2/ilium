# Documentation Refactoring Summary

> Completed: 2026-05-31

## What Was Done

### New Documentation Structure

```
docs/
  index.md                          # Unified entry point (REWRITTEN)
  architecture/
    overview.md                     # System-wide architecture map (NEW)
    daimon-system.md                # Spirit/Soul/Body anatomy (NEW)
    helos-backend.md                # Python backend reference (NEW)
    event-system.md                 # Event types and protocol (NEW)
    frontend.md                     # React dashboard architecture (NEW)
    architecture-analysis.md        # Research module analysis (EXISTING)
    README.md                       # Architecture index (EXISTING - stub)
  daimons/
    thoth.md                        # Thoth reference (NEW)
    ptah.md                         # Ptah reference (NEW)
    seshat.md                       # Seshat reference (NEW)
    maat.md                         # Maat reference (NEW)
    anpu.md                         # Anpu reference (NEW)
  guides/
    development.md                  # Coding standards + backlog (NEW)
    setup.md                        # Installation guide (NEW)
    quickstart.md                   # First 5 minutes (NEW)
    frontend-launch.md              # Launch protocol (MOVED from root)
  protocols/
    documentation-standards.md      # Living doc standards (EXISTING)
    hand-off.md                     # Hand-off JSON schema (EXISTING)
    coding-standards.md             # Code style standards (NEW)
  agents/                           # Agent specs (EXISTING - unchanged)
  components/                       # Component specs (EXISTING - unchanged)
  sdl/                              # SDL schema (EXISTING - unchanged)
  usage/                            # Usage guides (EXISTING - unchanged)
  backlog/                          # Feature backlog (EXISTING - unchanged)
```

### mkdocs.yml
- Expanded from 6 nav entries to 30+
- All documentation directories now included
- Added Daimon reference section, Guides section, Coding Standards

### Structural Fixes
- **AG-UI event types unified**: Moved from `server.js` into `daimon-events.js` as `AGUI_EVENTS` — single source of truth
- **Port conflict identified**: AG-UI `server.js` and `daimon-server.js` both bind 3001 — Daimon server subsumes AG-UI
- **Frontend dual WebSocket fixed**: `NotificationCenter` now consumes from `useAGUIEvents` hook instead of opening its own connection
- **ReactFlowProvider added**: `WorkflowCanvas` now wrapped in `<ReactFlowProvider>`
- **Frontend launch protocol moved**: From `FRONTEND_LAUNCH_PROTOCOL.md` (root) to `docs/guides/frontend-launch.md`

## What Remains (Per Development Guide)

### Critical
1. Strip BOM characters from Python files (`hermes_plugin.py`, `context.py`, `cortex.py`, `bridge.py`)
2. Remove duplicate `Profile` class in `agents/profile.py` or consolidate
3. Merge `core/` into `kernel/` (overlapping responsibilities)
4. Delete or integrate legacy `src/event-bus/server.js` (AG-UI bus superseded by Daimon bus)

### High
5. Implement real Daimon handlers (currently all console.log stubs)
6. Wire up actual tool invocation in Daimon body handlers
7. Add Daimon persistence (toJSON → file, boot → restore)
8. Refactor `SystemAdminAgent` god object (1075 lines)
9. Fix WorkflowCanvas deprecated ReactFlow API

### Medium
10. Remove dead self-development code (5 files)
11. Remove/integrate dead Kali agent code (31KB)
12. Split PersonaEngine into submodules
13. Consolidate duplicate documentation (`context-compression.md` vs `ilium-context-compression-engine.md`)
14. Make ModuleRegistry the single bootstrap path
15. Wire up or remove 8 dead trusted frontend components
