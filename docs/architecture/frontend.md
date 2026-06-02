# Frontend Architecture

## Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| UI Framework | React 18 | Component-based UI |
| State | Zustand | Global state management |
| Graph Viz | ReactFlow | Agent workflow canvas |
| HTTP | Axios | REST API calls |
| Build | Webpack 5 | Module bundling |
| Styling | CSS Modules | Scoped component styles |

## Component Tree

```
App.jsx
├── Header
│   ├── Title: "Ilium — Daimon System"
│   ├── Connection status dot (WebSocket)
│   └── Daimon Status Bar (5 Daimon badges with glyphs)
│
├── Main Content
│   ├── WorkflowCanvas (ReactFlow)
│   │   └── AgentNode (custom node per Daimon)
│   │
│   └── NotificationCenter
│       └── Notification items
│
└── (Trusted Components — not currently rendered)
    ├── AgentStatusBadge
    ├── ConversationThread
    ├── EntityCard
    ├── FactList
    ├── GraphMiniView
    ├── MetricGauge
    ├── SearchInput
    └── TimelineStrip
```

## State Management

### `useAgentStore` (Zustand)

```javascript
{
  daimons: {
    thoth:  { id, name, type, status, activity, color, glyph, duties, domain },
    ptah:   { ... },
    seshat: { ... },
    maat:   { ... },
    anpu:   { ... },
  },
  setDaimonStatus(id, status),
  updateDaimonActivity(id, activity),
  syncDaimons(daimonList),      // From REST API
  resetAllDaimons(),
  getDaimonsByDomain(domain),
}
```

### `useAGUIEvents` (React Hook)

Connects to WebSocket on port 3001:

```
State:
  events[]              — Last 200 events
  connectionStatus      — 'connected' | 'disconnected' | 'error'
  error                 — Last error message
  daimons[]             — Live Daimon list from bus

Methods:
  publishEvent(data)        — POST to /events/publish
  refreshDaimons()          — GET /daimons
  getDaimonStatus(name)     — GET /daimons/:name
  activateDaimon(name)      — POST /daimons/:name/activate
  deactivateDaimon(name)    — POST /daimons/:name/deactivate
```

Auto-reconnects every 3 seconds on disconnect.

## Event-to-Status Mapping

The frontend maps Daimon events to status indicators:

| Event | Status | Color |
|-------|--------|-------|
| `daimon.activated` | active | Green |
| `duty.dispatched` | executing | Orange |
| `daimon.deactivated` | inactive | Gray |
| `daimon.error` | error | Red |

## Known Issues

1. **Missing ReactFlowProvider** — `useReactFlow()` will throw without a `<ReactFlowProvider>` wrapper
2. **Dual WebSocket** — `NotificationCenter` opens its own WS connection instead of consuming from `useAGUIEvents`
3. **Dead trusted components** — 8 components in `components/trusted/` are never rendered
4. **Duplicate AgentStatusBadge** — One in `components/`, one in `components/trusted/`
5. **BOM characters** — Several JSX files have UTF-8 BOM markers

## Build & Run

```bash
cd C:\Ilium\frontend
npm install
npm start
# → http://localhost:3000
```

Requires the Daimon Event Bus running on port 3001.
