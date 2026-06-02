# Event System Architecture

## Overview

The Ilium event system follows the **AG-UI protocol** (Agent-User Interaction), extended with Daimon-specific events for duty-based routing, lifecycle management, and inter-Daimon communication.

## AG-UI Event Types

The base protocol defines 9 event types across 4 categories:

### Lifecycle
| Event | Direction | Purpose |
|-------|-----------|---------|
| `run_started` | Agent → UI | Agent run began |
| `run_finished` | Agent → UI | Agent run completed successfully |
| `run_error` | Agent → UI | Agent run failed |

### Text Messages
| Event | Direction | Purpose |
|-------|-----------|---------|
| `text_message_start` | Agent → UI | Streaming text began |
| `text_message_content` | Agent → UI | Text content chunk |
| `text_message_end` | Agent → UI | Streaming text ended |

### Tool Calls
| Event | Direction | Purpose |
|-------|-----------|---------|
| `tool_call_start` | Agent → UI | Tool invocation began |
| `tool_call_args` | Agent → UI | Tool arguments (streaming) |
| `tool_call_end` | Agent → UI | Tool result returned |

### State
| Event | Direction | Purpose |
|-------|-----------|---------|
| `state_snapshot` | Bidirectional | Full state sync |
| `state_delta` | Bidirectional | Incremental state change |
| `step_started` | Agent → UI | Step began |
| `step_finished` | Agent → UI | Step completed |
| `custom` | Bidirectional | Application-specific events |

## Daimon Event Extensions

The Daimon system adds 5 categories on top of AG-UI:

### Lifecycle Events
| Event | Source | Purpose |
|-------|--------|---------|
| `daimon.initialized` | Daimon | Daimon registered and ready |
| `daimon.activated` | Daimon | Daimon began processing events |
| `daimon.deactivated` | Daimon | Daimon stopped processing |
| `daimon.error` | Daimon | Daimon handler threw an error |

### Duty Events
| Event | Source | Purpose |
|-------|-----------|---------|
| `duty.registered` | DutyRegistry | New duty assignment |
| `duty.revoked` | DutyRegistry | Duty removed |
| `duty.dispatched` | EventBus | Event routed to Daimon |

### Research Events (`research.*`)
| Event | Direction | Payload |
|-------|-----------|---------|
| `research.query` | → Thoth | `{query, depth}` |
| `research.gather` | → Thoth | `{sources}` |
| `research.scrape` | → Thoth | `{url}` |
| `research.synthesize` | → Thoth | `{findings}` |
| `research.ingest` | → Thoth | `{graph_data}` |
| `research.archive` | → Thoth | `{path}` |
| `research.report` | → Thoth | `{report}` |
| `research.reflect` | → Thoth | `{quality_score}` |

### Development Events (`development.*`)
| Event | Direction | Payload |
|-------|-----------|---------|
| `development.plan` | → Ptah | `{task, steps}` |
| `development.code` | → Ptah | `{spec}` |
| `development.review` | → Ptah | `{target}` |
| `development.test` | → Ptah | `{target}` |
| `development.refactor` | → Ptah | `{target}` |
| `development.build` | → Ptah | `{target}` |
| `development.deploy` | → Ptah | `{target}` |
| `development.maintain` | → Ptah | `{}` |

### System Events (`system.*`)
Event, Direction, Payload:
- `system.health_check` → Seshat `{}`
- `system.memory_check` → Seshat `{}`
- `system.provider_check` → Seshat `{}`
- `system.config_change` → Seshat `{key, value}`
- `system.monitor` → Seshat `{metrics}`
- `system.alert` → Seshat `{message, severity}`
- `system.backup` → Seshat `{target}`
- `system.restore` → Seshat `{source}`

### Philosophy Events (`philosophy.*`)
Event, Direction, Payload:
- `philosophy.coherence_check` → Maat `{}`
- `philosophy.harmony_check` → Maat `{}`
- `philosophy.principle_violation` → Maat `{principle, detail}`
- `philosophy.guidance` → Maat `{topic}`
- `philosophy.audit` → Maat `{}`

### Daimon Management Events (`daimon_mgmt.*`)
Event, Direction, Payload:
- `daimon_mgmt.create_request` → Anpu `{name}`
- `daimon_mgmt.recommend` → Anpu `{}`
- `daimon_mgmt.evolve` → Anpu `{daimon}`
- `daimon_mgmt.merge` → Anpu `{source, target}`
- `daimon_mgmt.decommission` → Anpu `{daimon}`

### Inter-Daimon Events
| Event | Source | Payload |
|-------|--------|---------|
| `daimon.message` | Any Daimon | `{from, to, type, content}` |

## Event Envelope

All events share a common envelope:

```json
{
  "type": "research.query",
  "timestamp": "2026-05-31T12:00:00Z",
  "id": "evt-abc123",
  "correlationId": "corr-xyz789",
  "source": "heles",
  "data": { "query": "...", "depth": "deep" }
}
```

Fields `timestamp`, `id`, `correlationId` are auto-added by the Event Bus if missing.

## Transport

| Transport | Port | Purpose |
|-----------|------|---------|
| HTTP REST | 3001 | Event publishing, Daimon management |
| WebSocket | 3001 | Real-time broadcast to frontend |
| HTTP (Python) | — | EventBridge publishes via urllib |

## Reference

- Source: `src/event-bus/daimon-events.js` — Event types and categories
- Source: `src/event-bus/daimon-server.js` — Event bus server
- Source: `helos/event_bridge.py` — Python HTTP client
