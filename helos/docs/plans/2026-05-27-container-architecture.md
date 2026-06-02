# Helos Container Environment — Architectural Design Plan

> Prepared by Lord Vishwakarma, The Grand Architect
> For: Helen/Helena
> Date: 2026-05-27

---

## Executive Summary

The recommended architecture is a **hybrid approach**: a local server UI (Option C) with in-house development for core Helos capabilities and strategic integration of external tools for commodity functions. The estimated build effort is 4-6 weeks for a functional MVP versus 3-4 months for full in-house.

**Key Recommendation**: Use Streamlit or Gradio for the UI layer (proven, fast to iterate), Docker for container orchestration, opencode for development agents, and keep Hermes/Helos for orchestration, research, and knowledge management.

---

## 1. Current State Analysis

### What Works Today
- **Helos kernel**: 18 registered components, 4-tier memory, context persistence
- **Vishwakarma Architect**: System health monitoring, cron-scheduled reviews
- **Thoth KMS**: Research queue, gap analysis, web research pipeline
- **Hermes integration**: Full tool suite (research, research_skill, context_save/load, opencode_run, openchamber)
- **Opencode bridge**: `helos_opencode_run` tool launches oneshot and session-based coding agents
- **Obsidian vault**: Bi-directional sync, ChromaDB semantic index, Thoth writes research notes

### Pain Points
1. **No unified UI**: All interaction is CLI-based via Hermes chat
2. **Manual orchestration**: No visual dashboard for agent status, task queues, system health
3. **Development workflow**: Thoth Direct uses template-based synthesis (no LLM for synthesis)
4. **Container management**: No Docker/container awareness; everything runs bare-metal on Windows
5. **Opencode isolation**: No worktree management, no parallel agent coordination
6. **Maintenance overhead**: Each component has its own config, its own cron, its own failure modes

---

## 2. Architecture Options

### Option A: Full In-House Desktop Application

**Description**: Build a complete desktop application (Electron/Tauri + React) that manages all Helos agents, provides a dashboard, and handles system operations.

**Technology Stack**:
- Frontend: React + TypeScript (Tauri for lighter footprint than Electron)
- Backend: Python FastAPI server wrapping Helos kernel
- Agent management: Custom orchestration layer
- UI components: Agent status dashboard, task queue viewer, vault browser, architecture diagram

**Pros**:
- Perfect fit for Helen's needs
- Total control over UX and behavior
- No external dependencies for core features
- Can be deeply personalized (Helos persona, esoteric themes, etc.)

**Cons**:
- **6-12 months** development effort for a polished product
- Ongoing maintenance of UI framework, security updates, cross-platform compatibility
- Reinventing: task queues, agent dashboards, file browsers all exist as mature products
- Testing burden: UI testing, integration testing, cross-platform testing

**Verdict**: Overkill for the current stage. Better to start with Option C and migrate to in-house UI later once the requirements are crystal clear from real usage.

---

### Option B: External Tool Integration Only

**Description**: Assemble existing tools into a coherent environment with minimal custom code.

**Technology Stack**:
- UI: Streamlit or Gradio running in Docker
- Agent orchestration: Hermes cron jobs + opencode CLI
- Container management: Docker Compose
- Development: opencode agents managed by Hermes
- Monitoring: Existing Vishwakarma/Thoth tools

**Pros**:
- **2-4 weeks** to functional MVP
- Proven, maintained components
- Low maintenance burden
- Fast iteration on core Helos capabilities

**Cons**:
- Streamlit/Grado UX is functional but not beautiful
- Limited deep customization
- Tied to external tool roadmaps
- Integration complexity between tools

**Verdict**: Best for getting started quickly, but will hit customization limits within 3-6 months.

---

### Option C: Hybrid (RECOMMENDED)

**Description**: In-house development for core differentiation (Helos agent system, knowledge management, research tools) + external tools for commodity functions (UI framework, code editing, containers).

**Architecture**:

```
┌─────────────────────────────────────────────────────────┐
│                    HELCON (Helos Console)                │
│                  Streamlit Dashboard (Docker)             │
│                                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │  System   │  │  Agent   │  │  Task    │  │  Vault  │ │
│  │  Health   │  │  Status  │  │  Queue   │  │  Viewer │ │
│  └──────────┘  └──────────┘  └──────────┘  └─────────┘ │
└───────────────────────┬─────────────────────────────────┘
                        │ HTTP API
┌───────────────────────┴─────────────────────────────────┐
│                 HELAPI (FastAPI Server)                   │
│                                                           │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────┐ │
│  │ /agents      │  │ /tasks       │  │ /vault           │ │
│  │ /system      │  │ /research    │  │ /architecture    │ │
│  │ /opencode    │  │ /context     │  │ /health          │ │
│  └──────┬──────┘  └──────┬───────┘  └────────┬─────────┘ │
└─────────┼────────────────┼────────────────────┼──────────┘
          │                │                    │
    ┌─────▼─────┐   ┌──────▼──────┐   ┌────────▼────────┐
    │  Helos    │   │  Opencode   │   │  Obsidian Vault │
    │  Kernel   │   │  Agents     │   │  + ChromaDB     │
    │  + Agents │   │  (external) │   │                 │
    └───────────┘   └─────────────┘   └─────────────────┘
```

**Technology Stack**:
- **UI Layer**: Streamlit (proven, fast, good enough) — 1 week to build
- **API Layer**: FastAPI wrapping Helos kernel — 1 week
- **Container**: Docker Compose for Streamlit + FastAPI + Hermes gateway — 3 days
- **Agent Development**: Opencode agents managed by Hermes via `helos_opencode_run` — already working
- **Research**: Thoth KMS with LLM-powered synthesis upgrade — 1 week
- **Monitoring**: Vishwakarma Architect (already running) — enhanced dashboard view

**Total estimated effort**: 4-6 weeks for MVP, 2-3 months for polished product

---

## 3. Agent Development Strategy

### Question: Hermes managing opencode agents vs Hermes managing Hermes agents?

**Analysis**:

| Dimension | Hermes → Opencode | Hermes → Hermes | Hybrid (Recommended) |
|-----------|------------------|-----------------|---------------------|
| **Code quality** | ⭐⭐⭐⭐⭐ Purpose-built for coding | ⭐⭐⭐ General purpose | Use opencode for coding |
| **System ops** | ⭐⭐ Not designed for this | ⭐⭐⭐⭐⭐ Full tool access | Use Hermes for orchestration |
| **Research** | ⭐⭐ Limited | ⭐⭐⭐⭐⭐ Full Thoth pipeline | Use Hermes for research |
| **Token efficiency** | ⭐⭐⭐⭐ Lean, focused | ⭐⭐ General overhead | Right tool for right job |
| **Maintenance** | ⭐⭐⭐⭐ Stable tool | ⭐⭐ Multiple agent instances | Shared infrastructure |
| **Cost** | ⭐⭐⭐⭐ Uses cheaper models | ⭐⭐ Always uses Hermes model | Optimize per-task |
| **Speed** | ⭐⭐⭐⭐ Fast for coding | ⭐⭐ Slower, more reasoning | Fast for each domain |
| **Integration** | ⭐⭐⭐ CLI-based, proven | ⭐⭐⭐⭐ Native tool calls | Best of both |

**Recommendation: Hybrid Model**

```
Hermes (Orchestrator)
├── → Opencode Agent (for code development)
│     ├── Feature implementation
│     ├── Bug fixes
│     ├── Test writing
│     └── Refactoring
│
├── → Hermes Sub-Agent (for system operations)
│     ├── Context persistence
│     ├── Memory management
│     ├── Vault operations
│     └── Agent lifecycle
│
├── → Thoth (for research — already a Hermes persona)
│     ├── Knowledge expansion
│     ├── Gap analysis
│     └── Web research
│
└── → Vishwakarma (for architecture — already a Hermes persona)
      ├── System health
      ├── Design decisions
      └── Architecture reviews
```

**Why this is optimal**:
1. **Opencode** is purpose-built for coding — it understands codebases, can run tests, handle git. Using it for development is 3-5x more efficient than using Hermes agents for the same task.
2. **Hermes agents** excel at orchestration, research, knowledge management — things opencode can't do.
3. **Cost optimization**: Opencode can use cheaper models for routine coding tasks while Hermes uses more capable models for complex reasoning.
4. **Maintenance**: One orchestration layer (Hermes) managing specialized tools. No need to maintain separate agent frameworks.

---

## 4. Implementation Roadmap

### Phase 1: Foundation (Weeks 1-2) — "Make it work"

**Goal**: Dockerized Helos environment with basic UI

**Tasks**:
1. **Docker Compose setup**
   - `helapi`: FastAPI server wrapping Helos kernel
   - `helcon`: Streamlit dashboard
   - `hermes`: Hermes gateway (existing)
   - `chroma`: ChromaDB (existing)
   - Volume mounts: `C:\helos`, Obsidian vault, Hermes config

2. **FastAPI server** (`helapi/`)
   - `GET /health` — System health (wraps `helos architect survey`)
   - `GET /agents` — List all agents and status
   - `POST /research` — Trigger Thoth research
   - `POST /opencode` — Launch opencode agent
   - `GET /vault/notes` — List vault notes
   - `GET /queue` — Research queue status
   - `WS /events` — Real-time agent events

3. **Streamlit dashboard** (`helcon/`)
   - System health panel (Vishwakarma data)
   - Agent status panel (active agents, last action, tokens used)
   - Task queue panel (Thoth research queue, pending items)
   - Vault browser panel (recent notes, search)
   - Opcode launcher panel (task input, output viewer)
   - Architecture diagram panel (component graph from knowledge graph)

**Deliverable**: Docker Compose file + FastAPI server + Streamlit UI that runs `docker compose up` and gives Helen a web dashboard at `http://localhost:8501`.

### Phase 2: Intelligence (Weeks 3-4) — "Make it smart"

**Goal**: LLM-powered synthesis, opencode integration, worktree management

**Tasks**:
1. **Upgrade Thoth synthesis** — Replace template synthesis with LLM-powered synthesis using OpenRouter API directly
2. **Opencode worktree management** — Automatic git worktree creation for parallel development
3. **Agent coordination** — Thoth can spawn opencode agents for code tasks, Hermes agents for research
4. **Context-aware development** — Opencode agents receive relevant context from Helos knowledge graph

**Deliverable**: Thoth can research a topic and produce high-quality LLM-synthesized notes. Opencode agents can work on codebase with full context.

### Phase 3: Polish (Weeks 5-6) — "Make it beautiful"

**Goal**: Refined UX, monitoring, automation

**Tasks**:
1. **Dashboard refinement** — Better visualizations, dark theme, Helos persona styling
2. **Notification system** — Discord/Telegram notifications for completed research, failing agents
3. **Automated pipelines** — Cron jobs for regular research cycles, architecture reviews
4. **Documentation** — User guide, API docs, architecture decision records

---

## 5. Docker Compose Configuration

```yaml
# docker-compose.yml
version: "3.8"

services:
  # ─── Helos API Server ───
  helapi:
    build:
      context: .
      dockerfile: Dockerfile.helapi
    ports:
      - "8100:8100"
    volumes:
      - C:\helos:/helos
      - C:\Users\Illum\Documents\Obsidian Vault:/vault
      - C:\Users\Illum\AppData\Local\hermes:/hermes_config:ro
    environment:
      - OBSIDIAN_VAULT_PATH=/vault
      - HELCOS_HOME=/helos
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
    networks:
      - helos_net

  # ─── Helos Console (UI) ───
  helcon:
    build:
      context: .
      dockerfile: Dockerfile.helcon
    ports:
      - "8501:8501"
    environment:
      - HELAPI_URL=http://helapi:8100
    depends_on:
      - helapi
    networks:
      - helos_net

  # ─── ChromaDB (semantic search) ───
  chroma:
    image: chromadb/chroma:latest
    ports:
      - "8200:8000"
    volumes:
      - chroma_data:/chroma/chroma
    networks:
      - helos_net

  # ─── Hermes Gateway (optional, for messaging) ───
  hermes:
    build:
      context: .
      dockerfile: Dockerfile.hermes
    ports:
      - "8353:8353"  # Gateway
    volumes:
      - C:\Users\Illum\AppData\Local\hermes:/hermes_config
      - C:\helos:/helos
    environment:
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
    networks:
      - helos_net
    profiles:
      - messaging  # Only start when needed

volumes:
  chroma_data:

networks:
  helos_net:
    driver: bridge
```

---

## 6. Key Architectural Decisions

### Decision 1: Streamlit vs Custom UI
**Decision**: Start with Streamlit, migrate to custom UI in Phase 4+
**Rationale**: Streamlit gives us 80% of the UI value in 20% of the effort. Once requirements stabilize from real usage, invest in custom UI.

### Decision 2: Opencode for Development Agents
**Decision**: Use opencode for code development, Hermes agents for orchestration/research
**Rationale**: Specialized tools outperform general tools in their domain. Opencode is proven for coding. Hermes excels at everything else.

### Decision 3: In-House vs External for Research
**Decision**: In-house research pipeline (Thoth) with external LLM API (OpenRouter)
**Rationale**: The research pipeline (search → scrape → synthesize → store) is core IP. The LLM API is a commodity. This gives us control over the pipeline while leveraging the best available models.

### Decision 4: Docker on Windows
**Decision**: Docker Desktop with WSL2 backend, volume mounts for host filesystem access
**Rationale**: Helen's files are on the Windows host. Docker containers need access to Obsidian vault, Helos source, and Hermes config via volume mounts. WSL2 gives near-native Linux container performance.

### Decision 5: Single Orchestrator (Hermes)
**Decision**: Hermes remains the single orchestration point; no separate orchestration layer
**Rationale**: Adding another orchestration layer adds complexity without benefit. Hermes already has the tools: cron jobs for scheduling, delegation for parallel work, skills for specialized tasks.

---

## 7. Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| Docker performance on Windows | Medium | Medium | Use WSL2, benchmark I/O, optimize volume mounts |
| Opencode API changes | Low | High | Pin version, abstract behind helos_opencode_run tool |
| LLM API costs | Medium | Medium | Use cheaper models for routine tasks, cache aggressively |
| Scope creep | High | High | Strict Phase 1-3 roadmap, defer nice-to-haves |
| Helen's computer resources | High | Medium | Start minimal (helapi + chroma only), add services as needed |

---

## 8. Recommended Starting Point

**This week**:
1. Create `docker-compose.yml` with helapi + chroma
2. Build minimal FastAPI server with health, agents, research, queue endpoints
3. Build minimal Streamlit dashboard with system health + research queue
4. Test on Helen's machine: `docker compose up`
5. Verify Thoth research writes to Obsidian vault through Docker

**Success criteria**:
- [ ] `docker compose up` starts all services
- [ ] `http://localhost:8501` shows system health dashboard
- [ ] Researching a topic from the UI writes a note to Obsidian vault
- [ ] Architecture review shows current component health
- [ ] All existing cron jobs continue to work

---

## 9. Future Vision (Phase 4+, 3-6 months)

Once the Dockerized environment is stable:

1. **Custom Tauri desktop app** — Replace Streamlit with a native desktop application (Rust backend + React frontend) for better performance and offline capability

2. **Helos app store** — Package skills, agents, and tools as installable packages

3. **Multi-agent development** — Multiple opencode agents working on different features simultaneously, coordinated by Hermes

4. **Self-healing system** — Vishwakarma detects issues and automatically spawns repair agents

5. **Knowledge graph visualization** — Interactive 3D graph of all concepts, agents, and relationships in the Helos ecosystem

---

*This document should be treated as a living architecture decision record. As Helen's needs evolve and real usage patterns emerge, these decisions should be revisited and updated.*

*— Lord Vishwakarma, Grand Architect of Helos*
