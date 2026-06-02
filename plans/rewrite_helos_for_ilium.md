# Full Implementation Plan – Rewriting Helos for Optimized Use with Ilium

## 1. Executive Summary

The goal of this project is to **modernise Helos**, the internal agent orchestration and context‑persistence framework, so that it is tightly integrated with the Ilium stack.  The result will be a streamlined, single‑source‑of‑truth system for:

* **Agent orchestration** – a central Helos Coordinator that creates, monitors, and kills autonomous sub‑agents.
* **Context persistence** – a **Helos Context Store** that safely serialises and restores the current machine state across restarts.
* **Task and project engine** – project‑level context management that feeds the Harness and Implementation agents.
* **Shared tooling** – unified log, token‑budget, and telemetry across all agents.
* **User interface** – an optional dashboard that visualises active agents, dependencies, and context snapshots.

The overall architecture will preserve Helos’ core design pattern while eliminating legacy, hard‑coded glue logic and replacing it with **MCP‑based message passing** and **Python‑client common library** calls.

---

## 2. High‑Level Architecture

```
+-----------------------------------------------------------------+
|                     Ilium Top‑Level Service                  |
|   (Node.JS + Express app, WebSocket UI, MCP broker)           |
+-----------------------------------------------------------------+
            |                       |                         
            v                       v                         
+-------------------+      +--------------------------------+   
|  Helos Core (Rust/Python) |---+   Helos Context Store (SQLite) |   
+-------------------+      +--------------------------------+   
            |                                   |            
            +------------+          +------------+          
            |            |          |            |          
       +-------------+          +-------------+          
       |  Helos Auth |          |  Helos Telemetry |          
       +-------------+          +-------------+          
            |                                   | 
            +------------+          +------------+          
            |            |          |            |          
       +-------------+          +-------------+          
       |  Helos Agent |          |  Helos Scheduler |        
       +-------------+          +-------------+          
            |                                   | 
          +-----------+                +-----------+ 
          |  Autonomous  |            | Mission Control |
          |  Helm Agents |            |  (Admin UI)    |
          +-----------+                +-----------+ 
```

### Key Components
| Component | Technology | Purpose |
|-----------|------------|---------|
| **Helos Core** | Rust (async runtime) + PyO3 bindings | Executes high‑performance scheduling logic and exposes a Python API. |
| **Python Bridge** | `pydantic`, `asyncio` | Provides declarative agent definitions that are compiled to Rust via `pyO3`. |
| **Helos Context Store** | SQLite bundled with `sqlalchemy` | Persist `helos_context.json` (atomic writes) and undo logs. |
| **Helos Scheduler** | `croniter` | Launches projects and task agents based on expiration & `heartbeats`. |
| **Telemetry API** | FastAPI | Exposes `/api/telemetry` for app dashboards. |
| **Authentication** | JWT + OAuth2 (via FastAPI) | Secures Helos API calls. |
| **Admin UI** | React, Next.js | Visualises active agents, logs, and dynamic context snapshots. |
| **MCP Broker** | Custom WebSocket broker (Python) | All inter‑agent messaging. |

---

## 3. Scope & Deliverables

1. **Rust core** – rewrite Helos in Rust for performance and safety.
2. **Python API wrappers** – maintain existing script interface while delegating heavy work to Rust.
3. **Context persistence layer** – consolidating the old `helos_context.json` logic into a fully ACID SQLite store.
4. **Scheduler & Project Engine** – dynamic project and task creation, with time‑based triggers.
5. **Telemetry & Metrics** – unify token‑budget, CPU, memory, and agent lifetimes.
6. **Admin Dashboard** – optional visualisation of agents, RAM usage, and real‑time logs.
7. **Testing suite** – unit tests in Rust (`cargo test` + integration tests in Python).
8. **CI/CD pipeline** – Build, test, and deploy to Docker Hub.

---

## 4. Implementation Phases

### Phase 0 – Foundation
| Task | Owner | Duration | Notes |
|------|-------|----------|-------|
| Initialise repo structure (Rust + Python) | <YourName> | 1 day | Use `cargo new helos_rs` + `setup.py`. |
| Scaffold MCP broker (Python) | <YourName> | 2 days | Existing architecture – just expose new topics. |
| Define Pydantic models for Agent & Project | <YourName> | 1 day | Use `beanie` for async IO. |
| Attach SQLite persistence (Helos Context Store) | <YourName> | 2 days | Use `sqlalchemy` or `icqlite`. |

### Phase 1 – Core Rewrite
| Sub‑Task | Owner | Duration | Notes |
|---------|-------|----------|-------|
| Write `Agent` struct in Rust with async start/stop API | <YourName> | 3 days | Must expose `start`, `stop`, `status`, `ping`. |
| Implement `Scheduler` that polls agent heartbeats and decides on restarts | <YourName> | 3 days | Use `tokio::time::interval`. |
| Convert existing Python Helos commands to Python wrappers around Rust API | <YourName> | 2 days | Keep the `helios` CLI intact. |
| Implement context snapshot logic (serialize to SQLite) | <YourName> | 2 days | Thread‑safe, with `SAVEPOINT` transaction. |
| Add token‑budget accounting to the Rust core | <YourName> | 1 day | Shared data structure – `AtomicUsize`. |

### Phase 2 – Agent & Project Engine
| Sub‑Task | Owner | Duration | Notes |
|---------|-------|----------|-------|
| Design `Project` struct – project name, state, dependency graph | <YourName> | 2 days | Use `petgraph`. |
| Implement `Project` loader that reads `project.yaml` from disk | <YourName> | 2 days | Validate schema with `serde`. |
| Implement `Task` struct – command, dependencies, schedule | <YourName> | 2 days | Use `chrono` for schedules. |
| Add `Project`‑level APIs – spawn, list, kill, pause | <YourName> | 2 days | Exposed via MCP topics. |
| Ensure Helos can restart a failed task after rate‑limit recovery | <YourName> | 1 day | Exponential back‑off logic. |

### Phase 3 – Telemetry & Admin UI
| Sub‑Task | Owner | Duration | Notes |
|---------|-------|----------|-------|
| FastAPI Web Socket endpoint for agent telemetry | <YourName> | 2 days | Mirror existing `ai-telemetry` API. |
| Implement React‑based Dashboard – list agents, logs, token budget | <YourName> | 4 days | Use `next.js` + `material‑ui`. |
| Dashboard auto‑refresh via WebSocket subscription | <YourName> | 1 day | Use `socket.io-client`. |
| Expose “kill‑agent” and “re‑launch” on dashboard | <YourName> | 1 day | Use Meteor‑style POST/GET. |
| Implement CSS‑Grid auto‑layout preview for UI spec | <YourName> | 2 days | For Helos UI authoring. |

### Phase 4 – Testing & Deployment
| Sub‑Task | Owner | Duration | Notes |
|---------|-------|----------|-------|
| Rust unit tests – test scheduling, heartbeats | <YourName> | 2 days | Use `cargo test`. |
| Python integration tests – verify helos CLI | <YourName> | 2 days | Use `pytest`. |
| CI pipeline (GitHub Actions) – build, test, push Docker images | <YourName> | 2 days | Tag with Git tag. |
| Deploy to test environment (Docker Compose) | <YourName> | 1 day | Test inter‑agent communication. |
| Security audit – JWT, rate‑limit, resource isolation | <YourName> | 1 day | Review ACLs. |

### Phase 5 – Documentation & Deployment
| Sub‑Task | Owner | Duration | Notes |
|---------|-------|----------|-------|
| Update Helos docs (README, CONTRIBUTING) | <YourName> | 1 day | Add usage guide. |
| Create `role`‑specific FAQs and troubleshooting | <YourName> | 1 day | Cover common pitfall. |
| Release version‑1.0.0 – tag, create release notes | <YourName> | 1 day | Push to GitHub. |
| Publish Helm chart for Kubernetes (optional) | <YourName> | 2 days | Add `values.yaml`. |

---

## 5. Detailed Module Descriptions

### 5.1 Rust Core – `helos_rs`

* **Agent Rust struct**
  ```rust
  #[derive(Clone, Debug)]
  pub struct Agent {
      id: Uuid,
      name: String,
      state: AgentState,
      heartbeat: Instant,
      token_budget: AtomicUsize,
      command: Arc<dyn Command + Send + Sync>,
  }
  ```

* **Core RPC interface** – all functions exposed to Python via `PyO3`.
  * `start_agent(name, cfg) -> Result<Uuid, Error>`
  * `stop_agent(id) -> Result<(), Error>`
  * `list_agents() -> Vec<AgentInfo>`
  * `update_token_budget(id, delta)`

* **Scheduler** – runs in a background task.
  ```rust
  async fn scheduler_loop() {
      let mut interval = tokio::time::interval(Duration::from_secs(15));
      loop {
          interval.tick().await;
          // check heartbeats
          // restart scheduled tasks
      }
  }
  ```

### 5.2 Python API Layer – `helos_py`

* `AgentBuilder` – declarative builder pattern.
  ```python
  AgentBuilder('task_runner')
      .command(['python', 'run_task.py', 'arg1'])
      .token_limit(3_000)
      .heartbeat_interval(30)
      .build()
  ```

* These builders internally call the Rust core via PyO3.

* **Project** – loads `project.yaml`.
  ```yaml
  name: DemoProject
  agents:
    - task1:
        command: ['bash', 'scripts/task1.sh']
        schedule: '0 3 * * *'
    - task2:
        command: ['python', 'scripts/task2.py']
        schedule: '@daily'
  ```

```python
project = Project.load('project.yaml')
project.start()
``` 

### 5.3 Helos Context Store

* SQLite database with two tables:
  * `context_snapshots` (id, json_data, created_at, checksum)
  * `audit_log` (id, operation, agent_id, timestamp, details)

* Write‑through cache is only in-memory; real data is flushed to SQLite on `save()`.

* Function `serialize_to_vault(file_path: &Path)` that copies the latest snapshot to `C:\Ilium\Ilium Vault\History\<timestamp>_snapshot.json`.

### 5.4 Scheduler & Project Engine

* Uses `cron` style strings (via `croniter`) to schedule agent launches.
* Supports two scheduling modes:
  * **Absolute** – e.g., `2026-06-01 08:00:00`
  * **Relative** – `@daily`, `@every 10m`

* When a task is scheduled, the Scheduler constructs the Python agent, passes it to the Rust API, and records the `agent_id` in the SQLite table.

### 5.5 Telemetry & Metrics

* FastAPI endpoint `/telemetry/stream` opens a Server‑Sent Events (SSE) stream that emits events like:
  ```json
  {
    "type": "heartbeat",
    "agent_id": "8493-xyz",
    "tokens_used": 321,
    "cpu": 0.12,
    "mem": 32
  }
  ```

* The dashboard consumes this stream via `fetchEventSource`.

* Token‑budget is re‑balanced every minute.

### 5.6 Admin Dashboard (React + Next.js)

* Pages:
  * `/agents` – list, view logs, kill/restart.
  * `/projects` – list projects, view progress.
  * `/telemetry` – realtime CPU/Memory charts.
  * `/history` – view saved snapshots.
* Data fetching via `swr` and WebSocket subscriptions.
* Authentication via JWT – same token used by Helos CLI.

---

## 6. Migration Checklist

| Item | Status | Notes |
|------|--------|-------|
| Existing `helos` folder moved to `src/helos_rs` | ⬜ | Keep old code in `legacy/` for reference |
| All `helos` commands tested in the new Python API | ⬜ | Verify `helos init`, `helos deploy`, `helos status` |
| Context snapshots convertible to SQLite format | ⬜ | Use script `scripts/convert_snapshots.py` | 
| Scheduler tick interval tuned to 15 s | ⬜ | Adjust in `scheduler.rs` |
| Helm chart tested on Minikube | ⬜ | Optional |

---

## 7. Risks & Mitigation

| Risk | Severity | Mitigation |
|------|----------|------------|
| Rust memory safety may hide concurrency bugs | Medium | Use `cargo test`, add integration tests covering agent state transitions |
| Integration with existing Python agents may break existing behaviour | High | Keep a compatibility layer in Python that forwards uncaught calls to the Rust core |
| Token‑budget logging may lag behind real usage | Medium | Batch updates every second and persist to SQLite |
| Admin UI may cause performance bottlenecks under many agents | Low | Use pagination and SSE for logs |
| Tight coupling to a specific SQLite version | Low | Keep compatibility layer and test across 3.x and 4.x |

---

## 8. Timeline (Assuming 5‑minute sprint cadence)

| Phase | Duration | Sprint # |
|-------|----------|----------|
| Foundation | 4 days | 1-2 |
| Core Rewrite | 10 days | 3-6 |
| Agent & Project Engine | 8 days | 7-9 |
| Telemetry & UI | 8 days | 10-12 |
| Tests & CI | 5 days | 13-15 |
| Docs & Release | 3 days | 16 |

---

## 9. Deliverables

1. **Helos GitHub repo** – containing `helos_rs/`, `helos_py/`, `docs/`, `scripts/`.
2. **Docker images** – `helos:latest` (runtime) and `helos-cli:latest` (CLI). |
3. **Helos Helm chart** – optional deployment for Kubernetes. |
4. **Automation scripts** – `convert_snapshots.py`, `benchmarks.py`. |
5. **Documentation** – README, `docs/quickstart.md`, `docs/api.md`, `docs/security.md`. |
6. **Automated tests** – `cargo test`, `pytest`. |

---

## 10. Contact & Approval

* **Lead** – <YourName> (italia@example.com)
* **Reviewers** – Team Lead, DevOps Lead, Security Officer
* **Expected Sign‑Off** – 2026‑06‑30

---

*Please review the plan and provide any additional constraints or feature requests.  Once approved, I will kick off Phase 0.*
