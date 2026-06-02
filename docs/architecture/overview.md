# Architecture Overview

> **Entry point for understanding Ilium + Helos system architecture.**
> This document should be read first before diving into subsystem details.

## System Map

```
┌─────────────────────────────────────────────────────────────────────┐
│                        HELEN (User)                                  │
└─────────────────────────────┬───────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     HERMES AGENT PLATFORM                            │
│  ┌──────────┐  ┌──────────────┐  ┌─────────────┐  ┌─────────────┐  │
│  │ Hermes   │  │ Opencode     │  │ Opencode    │  │ OpenChamber │  │
│  │ CLI      │  │ (OMO)        │  │ Plugin      │  │             │  │
│  └────┬─────┘  └──────┬───────┘  └──────┬──────┘  └──────┬──────┘  │
│       │               │                 │                │          │
│       └───────────────┴────────┬────────┴────────────────┘          │
│                                │                                     │
│                    ┌───────────▼───────────┐                         │
│                    │   Helos Python API    │                         │
│                    │   (event_bridge.py)   │                         │
│                    └───────────┬───────────┘                         │
└────────────────────────────────┼────────────────────────────────────┘
                                 │ HTTP (localhost:3001)
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     ILIUM (Node.js)                                  │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │              DAIMON EVENT BUS (port 3001)                      │  │
│  │                                                                │  │
│  │  ┌─────────────┐    ┌──────────────────────────────────────┐  │  │
│  │  │  REST API    │    │         DUTY REGISTRY                │  │  │
│  │  │  /events/*   │    │                                      │  │  │
│  │  │  /daimons/*  │    │  research.*  → Thoth                 │  │  │
│  │  │  /duties/*   │    │  development.* → Ptah                │  │  │
│  │  │  /health     │    │  system.*    → Seshat               │  │  │
│  │  └──────┬──────┘    │  philosophy.* → Maat                │  │  │
│  │         │           │  daimon_mgmt.* → Anpu               │  │  │
│  │         │           └──────────────────────────────────────┘  │  │
│  │         │                                                     │  │
│  │         ▼                                                     │  │
│  │  ┌──────────────────────────────────────────────────────────┐ │  │
│  │  │                    DAIMONS                                │ │  │
│  │  │                                                           │ │  │
│  │  │  ┌─────────┐ ┌────────┐ ┌─────────┐ ┌──────┐ ┌───────┐  │ │  │
│  │  │  │  THOTH  │ │  PTAH  │ │ SESHAT  │ │ MAAT │ │ ANPU  │  │ │  │
│  │  │  │Research │ │Develop.│ │SysAdmin │ │Philos│ │Create │  │ │  │
│  │  │  │ Spirit  │ │ Spirit │ │ Spirit  │ │Spirit│ │Spirit │  │ │  │
│  │  │  │ Soul    │ │ Soul   │ │ Soul    │ │ Soul │ │ Soul  │  │ │  │
│  │  │  │ Body    │ │ Body   │ │ Body    │ │ Body │ │ Body  │  │ │  │
│  │  │  └─────────┘ └────────┘ └─────────┘ └──────┘ └───────┘  │ │  │
│  │  └──────────────────────────────────────────────────────────┘ │  │
│  │                                                                │  │
│  │  ┌─────────────────────┐  ┌─────────────────────────────────┐ │  │
│  │  │  WebSocket Server    │  │  Module Registry               │ │  │
│  │  │  (AG-UI compatible)  │  │  - ilium-context-compression   │ │  │
│  │  │                      │  │  - ilium-obsidian-module       │ │  │
│  │  │                      │  │  - ilium-search-api            │ │  │
│  │  │                      │  │  - vault-watcher               │ │  │
│  │  └─────────┬────────────┘  └─────────────────────────────────┘ │  │
│  └────────────┼────────────────────────────────────────────────────┘  │
│               │                                                       │
│               ▼                                                       │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │                FRONTEND (React, port 3000)                     │   │
│  │  ┌──────────────┐  ┌────────────────┐  ┌──────────────────┐   │   │
│  │  │WorkflowCanvas │  │NotificationCtr │  │ Daimon Dashboard │   │   │
│  │  │ (ReactFlow)  │  │                │  │ (Zustand store)  │   │   │
│  │  └──────────────┘  └────────────────┘  └──────────────────┘   │   │
│  └────────────────────────────────────────────────────────────────┘   │
└───────────────────────────────────────────────────────────────────────┘
```

## Component Summary

| Component | Location | Language | Purpose |
|-----------|----------|----------|---------|
| **Daimon Event Bus** | `src/event-bus/` | Node.js | Duty-based event routing, REST API, WebSocket |
| **Daimon Definitions** | `src/event-bus/daimons.js` | Node.js | Five initial Daimon factories |
| **Frontend** | `frontend/` | React/JSX | Dashboard, workflow canvas, notifications |
| **Event Bridge** | `helos/event_bridge.py` | Python | Python ↔ Node.js HTTP bridge |
| **Helos Kernel** | `helos/kernel/` | Python | Config, boot, scheduler |
| **Helos Agents** | `helos/agents/` | Python | Registry, dispatch, profiles, states |
| **Helos Research** | `helos/research/` | Python | Thoth research pipeline, skills, relevance |
| **Helos Memory** | `helos/memory/` | Python | 4-tier memory (working/short/long/reflective) |
| **Helos Persona** | `helos/persona/` | Python | Persona engine, identity, mask don/doff |
| **Hermes Plugin** | `helos/hermes_plugin.py` | Python | Tool registration for Hermes agent |

## Data Flow

1. **Input**: Helen speaks to Hermes or Opencode
2. **Routing**: Hermes plugin or Opencode plugin receives the input
3. **Event Creation**: `EventBridge.publish()` sends event via HTTP to Daimon Event Bus
4. **Duty Resolution**: `DutyRegistry.resolve(eventType)` finds the correct Daimon(s)
5. **Handling**: Daimon's `Body.handle(eventType, data)` executes the handler
6. **Broadcast**: Event Bus broadcasts result to all WebSocket clients (frontend)
7. **Response**: Result flows back through the bridge to Hermes/Opencode → Helen

## Port Map

| Port | Service | Protocol |
|------|---------|----------|
| 3000 | Frontend (React) | HTTP |
| 3001 | Daimon Event Bus | HTTP + WebSocket |
| 8080 | Helos API (planned) | HTTP (FastAPI) |

## Key Architectural Decisions

1. **Single Event Bus**: The Daimon Event Bus on 3001 replaces the old AG-UI event bus. AG-UI event types are a subset of Daimon events.
2. **Duty-based routing**: Events are routed to Daimons by pattern matching, not hardcoded dispatch tables.
3. **Three-component Daimons**: Spirit (config), Soul (evolving identity), Body (runtime handlers).
4. **Python ↔ Node.js bridge**: HTTP-based, no shared memory. Python backend publishes events, Node.js routes them.
5. **Observable by design**: All events are broadcast to WebSocket clients. Frontend reflects real-time state.

## What Needs Work

See [Development Guide](guides/development.md) for the prioritized list of refactoring tasks, known gaps, and contribution guidelines.
