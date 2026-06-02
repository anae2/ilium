# Full Implementation Plan – Redesigning Helos for Better Integration with Ilium and New Research

## 1. Rationale

The current Helos architecture was built around a simple *cascade of agent processes* and a *single‑file snap‑shooter*.  Ilium introduces:

1. **Structured research workflows** (auto‑reviewer, systematic‑reviewer).
2. **A unified knowledge graph** (Neo4j & SQLite) that stores agents, projects, and all research artefacts.
3. **A dynamic UI surface** that displays agent status, research progress, and context snapshots.
4. **Live token‑budget accounting** and audit logging to avoid runaway LLM costs.

To fully leverage these capabilities Helos needs the following redesign:

* *Context from a graph*: Pull agent/project context from the knowledge graph rather than a flattened JSON file.
* *Research orchestration*: Allow Helos to spawn *research agents* that tie into the knowledge graph, return structured outcomes, and influence the next launch.
* *UI integration*: Expose a low‑latency WebSocket/REST API so that the Ilium admin UI can request real‑time maps of active agents, swap scheduling policies on the fly, and trigger context backups.
* *Audit & token ledger*: The Helm‑style audit trail is now a persistent SQLite table with a strict schema and an accompanying WAL.

---

## 2. High‑Level Architecture (after redesign)

```
+----------------------------------------------+
|                     Ilium                    |
|  (Node + React + MCP broker + Satellite UI)   |
+----------------------------------------------+
            |                     |           
            v                     v
+-------------------+    +----------------------+
|  Helos Core (Rust) |<--|  Helos Heap (SQLite) |
+-------------------+    +----------------------+
            |   
            v
+-------------------+   +-----------------+
|  Project Scheduler |   |  Research Engine|
+-------------------+   +-----------------+
            |                     |
            +-->|  Agent Registry |--+
                +----------------+   
                        |             
+-----------+   +-----------+   +-----------+
|  LLM Client |   |  Planner  |   |  Telemetry |
+-----------+   +-----------+   +-----------+
```

### Core Changes
| Function | Old | New | Why |
|----------|-----|-----|-----|
| **Context Persistence** | `helos_context.json` (single atomic write) | `Helos Heap` table in SQLite + `audit_log` table | ACID, partial failure resilience, fast queries |
| **Agent Launch** | Hard‑coded `spawn_agent(name, cmd)` | `Rust Agent` struct with async CLI wrapper | Strong typing, thread safety, better error handling |
| **Scheduling** | Simple loop in `main.rs` | Dedicated `Project Scheduler` with cron‑style expressions + event queue | Enables micro‑second precision and dynamic re‑schedulable tasks |
| **Research Integration** | Absence of formal research hooks | `Research Engine` that registers *research agents* and stores results in the knowledge graph |
| **UI Exposure** | No public API | `Helos API` (FastAPI + WebSocket) for real‑time agent status & audit logs |
| **Token Ledger** | Polled by each agent | Central `token_usage` table, updated via single function call; persists to disk | Easier chargeback and forecasting |

---

## 3. New Data Model (SQLite + Neo4j)

```
Table: agents
    id TEXT PRIMARY KEY
    name TEXT NOT NULL
    status TEXT NOT NULL     -- pending|running|completed|failed
    created_at DATETIME
    updated_at DATETIME
    start_cmd TEXT NOT NULL
    token_budget INTEGER
    current_tokens INTEGER
    scheduler_id TEXT
    project_id TEXT

Table: projects
    id TEXT PRIMARY KEY
    name TEXT NOT NULL
    created_at DATETIME
    updated_at DATETIME
    owner TEXT

Table: audit_log
    id INTEGER PRIMARY KEY AUTOINCREMENT
    agent_id TEXT
    event TEXT      -- start, stop, heartbeat, error, token_update
    payload TEXT    -- JSON blob
    ts DATETIME

Table: research_tasks
    id TEXT PRIMARY KEY
    project_id TEXT
    description TEXT
    status TEXT
    result JSON
    created_at DATETIME
    updated_at DATETIME
```

**Neo4j** remains the *united knowledge graph*.
* `(:Project)-[:HAS_AGENT]->(:Agent)`
* `(:Agent)-[:GENERATES]->(:ResearchResult)`

---

## 4. Implementation Phases (Revised – 8 weeks)

| Phase | Duration | Key Deliverables | Responsible |
|-------|----------|------------------|------------|
| Phase 0 – Environment & Repo | 2 days | New repo `helos_rs/`, Dockerfile, CI config | <YourName> |
| Phase 1 – Core Architecture | 6 days | Rust Agent struct, SQLite helper, MCP bindings | <YourName> |
| Phase 2 – Scheduler & Project Engine | 7 days | Croniter‑based scheduler, agent registry | <YourName> |
| Phase 3 – Research Engine | 6 days | Research agent registry, graph integration | <YourName> |
| Phase 4 – UI API | 5 days | FastAPI endpoints + WebSocket, JWT auth | <YourName> |
| Phase 5 – Token Ledger & Audit | 4 days | Central token ledger updates, audit API | <YourName> |
| Phase 6 – Integration Tests & CI | 5 days | Repo test suite, Docker compose integration | <YourName> |
| Phase 7 – Docs & Release | 3 days | README, API spec, Helm chart | <YourName> |
| Phase 8 – Deployment & Rollback | 2 days | Canary deploy, rollback plan | <YourName> |

---

## 5. Detailed Module Design

### 5.1 Rust Core – Agent Wrapper

```rust
pub struct Agent {
    pub id: Uuid,
    pub name: String,
    pub status: AgentStatus,
    pub start_cmd: Vec<String>,
    pub token_budget: usize,
    pub current_tokens: AtomicUsize,
    pub last_heartbeat: RwLock<Instant>,
}
```

* `Agent::start()` spawns a `tokio::process::Command` with stdout/stderr piped.
* Heartbeats are sent every `heartbeat_interval` via MCP.
* Errors are logged and the agent restarts automatically on a back‑off schedule.

### 5.2 Scheduler – `ProjectScheduler`

* Maintains an in‑memory `HashMap<Uuid, SchedulerEvent>`.
* Uses `croniter` to calculate next run times.
* Supports 4 types of schedules:
  1. **Absolute** – exact timestamp
  2. **Relative** – `@daily`, `@hourly`
  3. **Daily HH:MM** – `14:30`
  4. **Custom CRON** – full 5‑field expression

A background async task checks the queue every second, launches any due agents, and updates the SQLite table.

### 5.3 Research Engine

* Built as a separate service, but kept inside Helos via the Agent registry.
* When the `Helios-Agent` receives a `research.submit` request, it creates a *ResearchTask* in SQLite and spawns a *ResearchAgent* there.
* The ResearchAgent is a *Python* process that uses the existing Ve 6.0 research skills (e.g., `arxiv`, `citation_extractor`).
* Upon completion, results are stored as **JSON** in both SQLite and Neo4j.

### 5.4 Token Ledger

* Single function `update_tokens(agent_id: &Uuid, delta: isize)`.
* Atomic `sqlite` `BEGIN TRANSACTION` that updates `current_tokens` and inserts a row in `audit_log`.
* Exposed via CLI (`helmost tokens`) and via WebSocket for dashboards.

### 5.5 API Layer

```python
class HelosAPI:
    GET /agents                      # List agents
    GET /agents/<id>                 # Details & logs
    POST /agents/<id>/terminate      # Kill agent
    GET /projects                    # List projects
    POST /projects                    # Create new
    POST /research                    # Submit research request
    GET /telemetry                    # SSE of token usage & agent health
```

All endpoints use a shared JWT token that the CLI also stores in `~/.helos/token`.

---

## 6. Cyclomatic Workflow Example

1. User submits a research request via CLI:
   ```bash
   helos research "latest state of knowledge on transformer memory systems"
   ```
2. Helos API creates a `research_tasks` entry, spawns a `ResearchAgent` process.
3. The `ResearchAgent` runs the *CLICentric research skill* stack, stores results in Neo4j and SQLite.
4. Helos updates the audit log and token ledger.
5. On success, `ProjectScheduler` can automatically create a new `Agent` that visualises the results (e.g., a static dashboard), giving a *closed feedback loop*.

---

## 7. Implementation Checklist

| Item | Owner | Status | Notes |
|------|-------|--------|-------|
| **Helos Core** | <YourName> | ☐ | Implement Rust agent struct & MCP integration |
| **SQLite DB** | <YourName> | ☐ | Create tables, migrations via `sqlx` |
| **Scheduler** | <YourName> | ☐ | `croniter`, event loop |
| **Research Engine** | <YourName> | ☐ | Python stub + callback to Helos API |
| **API** | <YourName> | ☐ | FastAPI + JWT + SSE |
| **Dashboard** | <YourName> | ☐ | Next.js, live updates |
| **CI/CD** | <YourName> | ☐ | GitHub Actions, Docker build |
| **Documentation** | <YourName> | ☐ | README, CONTRIBUTING, API spec |

---

## 8. Risk Register

| Risk | Mitigation | Owner |
|------|-------------|-------|
| Rust integration fails with legacy Python code | Use a Python wrapper (PyO3) that forwards errors to a consistent API | <YourName> |
| Scheduler drift on high agent load | Load‑balance agent launch across multi‑core, add jitter | <YourName> |
| Token ledger becomes inconsistent | All token updates go through a central async channel; DB is in WAL mode | <YourName> |
| Security loophole in API | Enforce JWT, limit request rate, audit logs | <YourName> |

---

## 9. Timeline & Milestones

| Milestone | Date (planned) | Deliverable |
|----------|----------------|------------|
| Setup repo & CI | Y-m-d | `helos_rs/` repo, GitHub Actions |
| Finish core & scheduler | Y-m-d | Working async agent launch |
| Implement research engine | Y-m-d | Research agents, Neo4j integration |
| Publish API & WebSocket | Y-m-d | Helos admin service |
| Final demo & documentation | Y-m-d | Release 1.0 + Helm chart |

---

## 10. Dependencies & Environment

| System | Version | Notes |
|--------|---------|-------|
| Rust | 1.66+ | Official `rustup` toolchain |
| Python | 3.11+ | `venv`, `pip` |
| SQLite | 3.40+ | `sqlx` compile time verification |
| Neo4j | 5.8+ | Container image `neo4j:5-ubi` |
| Node.js | 18+ | For admin UI |
| Docker | 20+ | For CI builds |

---

## 11. Next Actions

1. **Create repository** `helos_rs` and push initial skeleton.
2. Set up Docker Compose with services: `helos`, `neo4j`, `db`.
3. Commit project layout + README.
4. Assign the checklist items to the team members.

*Please review and confirm the plan, then I will proceed to create the initial scaffold.*