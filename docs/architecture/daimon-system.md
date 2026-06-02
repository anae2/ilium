# Daimon System Architecture

## What is a Daimon?

A **Daimon** is an agent-profile unit with three anatomical components:

| Component | Analogy | Purpose |
|-----------|---------|---------|
| **Spirit** | DNA / Blueprint | Initialization instructions, model preference, persona, init hooks |
| **Soul** | The Inner Self | Personality, memory, self-dialogue, opinion maps, growth pathways |
| **Body** | The Working Hands | Event handlers, tool invocations, duty subscriptions |

## Anatomy Detail

### Spirit (Immutable Configuration)

```javascript
{
  name: 'thoth',           // Unique identifier
  version: '1.0.0',        // Semantic version
  model: 'nvidia/...',     // Preferred model
  provider: 'nvidia',      // Model provider
  persona: 'thoth',        // Persona to don on init
  affinity: ['research'],  // Domain affinities
  initHooks: [async (daimon) => { /* setup */ }]
}
```

Spirits are read-only after creation. They tell the system *how* to initialize the Daimon.

### Soul (Evolving State)

```javascript
{
  traits: ['meticulous', 'curious'],     // Personality traits
  voice: 'Precise and scholarly...',     // Communication style
  dialogue: [...],                       // Self-dialogue journal (last 200)
  opinionMaps: { topic: { stance, confidence } },
  growthPathways: { skill: { level, progress, milestones } },
  connections: { daimonName: { strength, type } },
  selfPerception: { duties, offices, skillInventory, responsibilities }
}
```

The Soul evolves over time. Daimons record reflections, form opinions, track skill growth, and build relationships with other Daimons.

### Body (Runtime Machinery)

```javascript
{
  handlers: {
    'research.query': async (data, ctx) => { /* ... */ },
    'research.gather': async (data, ctx) => { /* ... */ },
  },
  tools: ['web_search', 'web_scrape', ...],
  duties: ['research.*'],      // Event patterns this Daimon handles
  stats: { eventsHandled, eventsFailed, lastEventAt, ... }
}
```

The Body does the work. It receives events matched by the Duty Registry, executes handlers, and tracks statistics.

## Duty-Based Routing

The **Duty Registry** maps event patterns to Daimons:

```
research.*       → Thoth
development.*    → Ptah
system.*         → Seshat
philosophy.*     → Maat
daimon_mgmt.*    → Anpu
```

### Pattern Matching

- **Exact**: `research.query` matches only that event
- **Wildcard**: `research.*` matches all `research.` events
- **Global**: `*` matches all events (use sparingly)
- Multiple Daimons can handle the same event (collaborative handling)

### Event Categories

| Category | Events | Daimon |
|----------|--------|--------|
| `research.*` | query, gather, scrape, synthesize, ingest, archive, report, reflect | Thoth |
| `development.*` | plan, code, review, test, refactor, build, deploy, maintain | Ptah |
| `system.*` | health_check, memory_check, provider_check, config_change, monitor, alert, backup, restore | Seshat |
| `philosophy.*` | coherence_check, harmony_check, principle_violation, guidance, audit | Maat |
| `daimon_mgmt.*` | create_request, recommend, evolve, merge, split, decommission | Anpu |

## Event Flow

```
External Input (Hermes/Opencode/Helen)
    │
    ▼
EventBridge.publish(eventType, data)     ← Python side
    │
    ▼
POST /events/publish                      ← HTTP to Node.js
    │
    ▼
DutyRegistry.resolve(eventType)           ← Pattern matching
    │
    ├──► Daimon A.handleEvent(eventType, data, ctx)
    ├──► Daimon B.handleEvent(eventType, data, ctx)   ← If multiple match
    └──► ...
    │
    ▼
WebSocket broadcast                       ← All clients notified
    │
    ▼
Frontend (React dashboard updates)
```

## Daimon Lifecycle

```
new Daimon({ spirit, soul, body })
    │
    ▼
initialize(dutyRegistry)     ← Run init hooks, register duties
    │
    ▼
activate()                   ← Begin processing events
    │
    ▼
handleEvent(type, data)      ← Process routed events
    │
    ▼
deactivate()                 ← Stop processing (keep state)
    │
    ▼
toJSON()                     ← Serialize for persistence
```

## Inter-Daimon Communication

Daimons can send messages to each other:

```javascript
thoth.messageTo('ptah', 'Research complete, ready for implementation', 'info');
```

This emits a `daimon.message` event that:
1. Updates the Soul's `connections` (strengthens the bond)
2. Broadcasts to WebSocket clients
3. Can be consumed by any Daimon subscribed to `daimon.message`

## Creating New Daimons

New Daimons are created by:

1. **Anpu's recommendation**: `POST /events/publish { type: 'daimon_mgmt.recommend' }`
2. **Helen's request**: Via Hermes or Opencode, asking Anpu to research and propose
3. **Programmatic**: `POST /daimons/register` with full `{ spirit, soul, body }` definition

See [Anpu Daimon Reference](anpu.md) for the full Daimon creation protocol.

## Reference

- Source: `src/event-bus/daimon.js` — Daimon class
- Source: `src/event-bus/daimons.js` — Five initial Daimon factories
- Source: `src/event-bus/daimon-server.js` — Event bus server
- Source: `src/event-bus/daimon-events.js` — Event types and DutyRegistry
- Source: `helos/event_bridge.py` — Python EventBridge
