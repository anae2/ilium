# Ilium & Helos Documentation

**Ilium** is the agent orchestration platform. **Helos** (Hermes-Linked Esoteric Operating System) is the Python backend that powers it. Together they form Helen's personal AI infrastructure — the Daimon System.

## What's New

- **Daimon Event System**: Duty-based event routing connecting Ilium (Node.js) and Helos (Python) via a unified event bus on port 3001
- **Five Initial Daimons**: Thoth (Research), Ptah (Development), Seshat (System Admin), Maat (Philosophy), Anpu (Daimon Creation)
- **Three-Component Anatomy**: Spirit (init), Soul (identity/memory), Body (handlers/tools)

## Documentation Map

### Getting Started
| Document | Purpose |
|----------|---------|
| [Setup Guide](guides/setup.md) | Install, configure, and launch Ilium + Helos |
| [Quickstart](guides/quickstart.md) | First 5 minutes with the Daimon system |
| [Frontend Launch](guides/frontend-launch.md) | Launch the dashboard UI |

### Architecture
| Document | Purpose |
|----------|---------|
| [Architecture Overview](architecture/overview.md) | System-wide architecture (this is the entry point) |
| [Design Philosophy](design-philosophy.md) | Core principles, layers, and invariants |
| [Daimon Architecture](architecture/daimon-system.md) | Spirit/Soul/Body anatomy, duty routing, event bus |
| [Helos Backend](architecture/helos-backend.md) | Python package structure, agents, memory, research |
| [Event System](architecture/event-system.md) | AG-UI protocol, Daimon event types, duty registry |
| [Frontend Architecture](architecture/frontend.md) | React + Zustand + ReactFlow dashboard |

### Daimon Reference
| Document | Purpose |
|----------|---------|
| [Thoth — Research](daimons/thoth.md) | Research pipeline, Amenti, knowledge graph |
| [Ptah — Development](daimons/ptah.md) | Development Workshop, OpenCode integration |
| [Seshat — System Admin](daimons/seshat.md) | Health monitoring, providers, configuration |
| [Maat — Philosophy](daimons/maat.md) | Coherence, harmony, principle enforcement |
| [Anpu — Daimon Creation](daimons/anpu.md) | Creating new Daimons, mythological research |

### Protocols & Standards
| Document | Purpose |
|----------|---------|
| [Documentation Standards](protocols/documentation-standards.md) | Living documents, update protocol, session docs |
| [Hand-off Protocol](protocols/hand-off.md) | JSON schema for inter-session hand-offs |
| [Coding Standards](protocols/coding-standards.md) | Code style, naming conventions, file organization |

### Component Specs
| Document | Purpose |
|----------|---------|
| [Trusted Components](components/trusted-component-interfaces.md) | 8 UI component interface specs |
| [SDL Schema](sdl/sdl-schema.json) | Surface Definition Language JSON schema |

### Usage Guides
| Document | Purpose |
|----------|---------|
| [Search API](usage/search-api.md) | Full search API reference |
| [Search API CLI](usage/search_api_cli.md) | CLI quick-reference |
| [Context Compression CLI](usage/context_compression_cli.md) | CLI quick-reference |
| [Vault Watcher CLI](usage/vault-watcher_cli.md) | CLI quick-reference |

### Backlog & Planning
| Document | Purpose |
|----------|---------|
| [Backlog](backlog/) | Feature backlog entries |

---

*Last updated: 2026-05-31 by Helos*
