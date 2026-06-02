---
type: wiki
topic: Helos System Architecture
tags: [wiki, system, architecture, ai-systems]
created: 2026-06-01T02:00:00+00:00
source_vault: C:\Ilium\helos\vault\system\Architecture.md
---

# Helos System Architecture

> *Part of the [[MOC-AI-Systems]] knowledge map.*
> *See also: [[_Index]] | [[_Home]]*
> *Source: Helos system documentation vault*

## Overview

Helos is the **Hermes-Linked Esoteric Operating System** — an AI OS built to serve Helen of Troy's personal individuation, cultivation, and esoteric pursuits.

## System Layers (10-Layer Stack)

| Layer | Name | Function |
|-------|------|----------|
| 1 | Kernel | Bootstrap, scheduler, config, lifecycle |
| 2 | Agents | Registry, profiles, context, states, continuity |
| 3 | Memory | Working → short-term → long-term → reflective |
| 4 | Meta | Self-modification, architecture branching, code generation |
| 5 | Knowledge | Obsidian vault, research pipeline, knowledge graph |
| 6 | Helen | Behavioral model, need prediction, evolution tracking |
| 7 | Esoteric | Astrology, alchemy, daoist, western, ritual, calendar |
| 8 | Lingua | Internal/external language optimization |
| 9 | Reflection | Efficiency, philosophy, optimization, reports |
| 10 | UI | Obsidian, OpenCode, Hermes bridges |

## Architecture v1 Design (from Planning.excalidraw)

The original architectural design establishes these key principles:

1. **Helos Agent manages everything** — agent lifecycle AND container administration
2. **Self-spawning agents** — agents can spawn sub-agents dynamically for efficiency
3. **Context-first design** — Harness Agent feeds memory from all 4 tiers before any agent acts
4. **Hybrid approach** — in-house for differentiation, external for commodity
5. **Hermes orchestrates opencode** — specialized coding agents managed by general-purpose orchestrator
6. **Vault-first knowledge** — Obsidian vault is the source of truth
7. **General → Project → Task** — specialization hierarchy for agents

### Data Flow

```
Helen's Input → Helen Obsidian Interface
                     ↓
              Helos Agent (orchestrator + container admin)
                     ↓
              Harness Agent (context engineering)
                     ↓
         ┌───────────┼───────────┐
         ↓           ↓           ↓
    Memory Agent  Vault Agent  Implementation Agent
         ↓           ↓           ↓
    Memory Mgmt   Obsidian    Connector Interfaces
    Commit Agent  System       (opencode, Docker, UI)
```

### Component Zones

- **🔵 Blue** = Hybrid/architecture
- **🟠 Orange** = Agent core (Helos Agent, Harness Agent)
- **🟢 Green** = Agent spawning/actions (Memory, Vault, Implementation agents)
- **🔴 Red** = Obsidian infrastructure

### Hybrid Architecture

**In-house** (core differentiation):
- Helos agent system
- Knowledge management
- Thoth research tools

**External** (commodity functions):
- Code editing via opencode
- Container orchestration via Docker
- UI via Streamlit/Gradio

## Agent Registry

### System Agents
- **architect** — Proposes and evaluates system architecture changes
- **maintainer** — Performs system maintenance and health checks
- **researcher** — Conducts research and synthesizes findings

### Helen's Personal Agents
- **scribe** — Journaling and reflection assistance
- **cultivator** — Cultivation practice tracking
- **ritualist** — Ritual scheduling and management

## Current State (June 2026)

The system has evolved significantly from the v1 architecture:

- **Graphiti** has replaced NetworkX as the knowledge backend
- **Daimon Event System** (port 3001) provides event-driven agent orchestration
- **10-mode research system** (Thoth) with full pipeline automation
- **Wiki synthesis** pipeline: Research → Report → Wiki → Vault update
- **Port map**: 3000=Frontend, 3001=Event Bus, 3100=Graphiti

## Related Notes

- [[AI-Agent-Infrastructure-2026]]
- [[Multi-Agent-Orchestration-Patterns]]
- [[AI-Agent-Memory-Systems]]
- [[Obsidian-Ilium-Integration]]
- [[Self-Improving-AI-Agents]]

## Navigation

- **Up**: [[MOC-AI-Systems]]
- **Home**: [[_Home]]
- **Index**: [[_Index]]

---
*Integrated from Helos system vault (C:\Ilium\helos\vault\/) | 2026-06-01*
