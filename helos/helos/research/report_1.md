# Research Project: Extending Helos → Ilium – “Self‑Managing Container / Full‑Stack Development Toolkit"

**Owner:** Helen (Helena)
**Location of core codebase:** `C:\Ilium` (under active Opencode development)
**Start date:** 2026‑05‑28
**Target “first report” delivery:** 2026‑06‑07 (10 working days)

---

## 1. Purpose & Goals

| Goal | Why it matters for Helos/Ilium | Success metric |
|------|--------------------------------|----------------|
| **Identify the most useful extension apps** for the Helos environment (MCP‑based vault sync, context compression, AI‑native knowledge‑graph, UI plugins, container orchestration, etc.) | Extends Helos’s core capabilities without re‑inventing existing work; ensures Ilium can consume proven components. | ≥ 8‑item shortlist with clear relevance rating (high/medium/low). |
| **Define methodologies to build Ilium** as a self‑managing container/full‑stack development platform that runs *inside* Helos. | Ilium will host the Opencode toolchain, agent harnesses, and CI/CD pipelines while being managed by Helos’s memory/knowledge graph. | Architectural blueprint + 3 concrete implementation paths (container, worktree, native service). |
| **Produce a first research report** that synthesises findings, recommends concrete next steps, and links each recommendation to a source note in the vault. | Provides Helen with an actionable deliverable to start implementation and aligns with Helos’s “knowledge‑first” workflow. | Delivered markdown in `C:\Ilium\research\report_1.md` and a linked Obsidian note. |

---

## 2. Scope & Boundaries

* **In‑scope:**
  * Survey of open‑source Helos‑adjacent projects (OpenClaw, MorphLLM, Froots.ai, Dave Drach’s Personal OS, MCPVault, etc.).
  * MCP‑based resource design (`obsidian://`, `helos://` URIs).
  * Real‑time vault watching (Python `watchdog`).
  * Context‑compression pipelines (Compact Verbatim, WarpGrep).
  * Container orchestration patterns (Docker/Podman worktrees, Helos‑kernel service registration).
* **Out‑of‑scope:**
  * Full production CI/CD pipeline (will be tackled in Phase 2).
  * Deep UI/UX redesign of the Obsidian plugin (outside the “extension app” shortlist).
  * Commercial SaaS licensing considerations (focus on OSS).

---

## 3. Methodology (derived from **Agent Context Engineering & Harness Agents** and **Similar Projects to Helos**)

1. **Literature & Vault Mining** – Use the Helos search API (`python -m helos.cortex vault search`) to retrieve all notes that mention: `MCP`, `obsidian://`, `context compression`, `watchdog`, `container`, `worktree`. Store results in the Short‑term memory tier.
2. **Source Triangulation** – For each candidate extension, collect at least two independent sources (GitHub repo, blog post, academic paper). Rank by relevance (high = ≥ 0.9 score, medium = 0.7‑0.9, low < 0.7).
3. **Capability Gap Mapping** – Build a Feature‑Coverage Matrix (see below) comparing Helos current state vs. each candidate. Identify *missing* capabilities that Ilium must implement.
4. **Prototype‑First Validation** –
   * Spin a minimal Opencode project in `C:\Ilium\proto`.
   * Plug one high‑value extension (e.g., MCP resource server) and run a quick sanity test (`hermes kanban list`).
   * Record outcome in a Kanban card (auto‑created via `hermes kanban create`).
5. **Iterative Synthesis** – After each validation step, the MemoryHarness records episode metadata (phase, duration, success). At session close the harness compresses the context (future work: implement Compact Verbatim) and stores a concise synthesis in the Long‑term memory tier (ChromaDB).
6. **Report Generation** – Using the `report_writer` skill, auto‑populate this markdown report and store it in `C:\Ilium\research\report_1.md`.

---

## 4. Shortlist of Extension Apps

| # | Extension / Project | Core Function | Relevance to Helos/Ilium | Provenance (Vault note) |
|---|----------------------|---------------|---------------------------|--------------------------|
| 1 | **OpenClaw + Obsidian MCP server** | Real‑time bidirectional sync via MCP (`obsidian://` URIs) | **High** – Provides the exact protocol Helos already partially supports; can be wrapped as a native‑mcp skill. | `similar-projects-to-helos.md` (lines 24‑27) |
| 2 | **MorphLLM Obsidian MCP + Compact Verbatim** | Fast vault search (WarpGrep) + context compression | **High** – Supplies the missing compression pipeline; source code is open‑source and integrates via MCP. | `similar-projects-to-helos.md` (lines 30‑34) |
| 3 | **Froots.ai memory‑routine framework** | Tiered memory routines + skill‑based agent composition | **Medium** – Offers patterns for “memory routines” that map onto Helos’s four‑tier system. | `similar-projects-to-helos.md` (lines 65‑68) |
| 4 | **Dave Drach’s Personal OS** | Event‑driven vault‑change callbacks, modular component design | **Medium** – Closest conceptual match; provides a blueprint for the **event‑driven sync** pattern. | `similar-projects-to-helos.md` (lines 72‑76) |
| 5 | **MCPVault (Claude skill)** | Live memory injection via MCP, simple API | **Low** – Claude‑only, but useful as a reference implementation for a minimal MCP skill. | `similar-projects-to-helos.md` (lines 79‑84) |
| 6 | **Phase Transitions AI** | Knowledge‑state “phase transition” modeling | **Low** – Research‑oriented; useful for future knowledge‑graph enrichment. | `similar-projects-to-helos.md` (lines 86‑91) |
| 7 | **Watchdog‑based file watcher (Python)** | Real‑time detection of vault file changes | **High** – Directly replaces Helos’s periodic `vault scan`. | `agent-context-engineering-and-harness-agents.md` (lines 103‑109) |
| 8 | **NetworkX knowledge‑graph enhancer** | Auto‑link extraction from `[[wikilinks]]` → graph edges | **Medium** – Extends Helos’s existing graph with richer semantics. | `agent-context-engineering-and-harness-agents.md` (lines 111‑113) |
| 9 | **Docker/Podman worktree orchestrator** | Containerised development environment aligned with Helos‑worktree model | **High** – Provides the “self‑managing container” core for Ilium. | `agent-context-engineering-and-harness-agents.md` (lines 95‑100) |
|10| **Helos‑native MCP skill (`native‑mcp`)** | Exposes memory tiers & knowledge graph as MCP resources | **High** – Already present; must be extended to `helos://` URIs for full interoperability. | `agent-context-engineering-and-harness-agents.md` (line 36) |

---

## 5. Architectural Blueprint (text diagram)

```
+-------------------+      MCP (obsidian://)      +---------------------+
|   Helos Kernel    |<--------------------------->|  OpenClaw / MorphLLM |
| (memory tiers,    |                              |  MCP server         |
|  knowledge graph) |      +-------------------+   +---------------------+
+--------+----------+      |   Real‑time File   |
         |                 |   Watcher (watchdog) |
         v                 +-------------------+
+-------------------+               |
|   Ilium Engine    |<--------------+
| (C:\Ilium)        |   Context Compression (Compact Verbatim)
|  - Opencode CLI   |   & Fast Search (WarpGrep)
|  - Container svc  |
|  - Agent Harness  |
+--------+----------+
         |
         v
+-------------------+
|   Agent Harness   |
| (MemoryHarness)   |
| - Session mgmt    |
| - Episode logging |
| - Consolidation   |
+-------------------+
```

*Ilium runs as a **self‑managing container** (Docker/Podman) registered with the Helos kernel. It consumes the MCP endpoints, receives real‑time vault events, compresses context, and writes back to the vault via `helos://` URIs.*

---

## 6. First‑Report Deliverables (to be generated on 2026‑06‑07)

| File | Path | Content |
|------|------|---------|
| **Report markdown** | `C:\Ilium\research\report_1.md` | Executive summary, shortlist table, architecture diagram, actionable items (see above). |
| **Obsidian note** | `_Planning/!Ilium‑Research‑Report‑1.md` | Frontmatter (`tags: [research, ilium, helos]`) and an embed of the markdown report (`![[C:/Ilium/research/report_1.md]]`). |
| **Kanban cards** | (auto‑created via `hermes kanban create`) | One card per high‑priority item (e.g., “Implement MCP resource endpoints”, “Add watchdog sync”). Each card has a comment linking back to the report. |
| **Session log** | Helos short‑term memory tier | Full episode trace recorded by `MemoryHarness` (available via `python -m helos.cortex memory-recall --query "Ilium research"`). |

---

## 7. Actionable Items & Timeline (first 10 days)

| Day | Owner | Item | Priority | Estimated effort |
|-----|-------|------|----------|-------------------|
| 1 | Helen | Create Kanban board for the project (already done) | – | 0 h |
| 1‑2 | Helen | Pull latest notes (`similar-projects-to-helos.md`, `agent-context-engineering‑…md`) into working memory via `MemoryHarness`. | – | 1 h |
| 2‑3 | Helen | Spin a minimal Opencode prototype in `C:\Ilium\proto` (clone Helos repo, add `native‑mcp` extension). | High | 2 h |
| 3‑4 | Helen | Integrate **OpenClaw MCP** as a local service; verify `hermes kanban list` reflects notes created via `obsidian://` URIs. | High | 3 h |
| 4‑5 | Helen | Add **watchdog** file‑watcher daemon (`helos.cortex vault watch`) and replace periodic `vault scan`. Test by editing a note and confirming a Kanban comment is auto‑added. | High | 2 h |
| 5‑6 | Helen | Prototype **MorphLLM Compact Verbatim** pipeline (use existing Python module from MorphLLM repo). Run on a >8 k token session and verify compression ratio > 50 %. | Medium | 3 h |
| 6‑7 | Helen | Design **Docker worktree** for Ilium (`docker build -t ilium .`), expose a health‑check endpoint, and register with Helos (`helos architect review`). | High | 4 h |
| 7‑8 | Helen | Draft the first report (auto‑generated by `report_writer` skill) and store in `C:\Ilium\research\report_1.md`. | – | 2 h |
| 8‑9 | Helen | Create Obsidian note `_Planning/!Ilium‑Research‑Report‑1.md` linking to the markdown file. | – | 1 h |
| 9‑10| Helen | Review all Kanban cards, add `review-required` blocks where further design decisions are needed (e.g., “choose container runtime”). | – | 1 h |
| 10 | Helen | Submit the report to Helos via `hermes kanban complete …` with metadata (`{"report_path":"C:/Ilium/research/report_1.md"}`). | – | 0.5 h |

---

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| **MCP version incompatibility** between Helos native‑mcp and OpenClaw/MorphLLM. | Breaks real‑time sync. | Pin MCP schema version in `helos.cortex native-mcp` and run compatibility tests in the prototype phase. |
| **File‑watcher performance** on Windows (MSYS bash). | Missed vault changes, high CPU. | Use Python `watchdog` with `asyncio` and debounce events (≥ 500 ms). |
| **Context‑compression algorithm latency** on large vaults. | Slows down research pipelines. | Benchmark on a subset first; fallback to simple extractive summarisation if > 2 s per 4 k tokens. |
| **Docker/Podman permission issues** under user `Illum`. | Container fails to start. | Run containers as user `Illum` (`--user $(id -u):$(id -g)`) and map `C:\Ilium` via volume bind. |
| **Kanban duplication** (multiple cards for same task). | Cluttered board. | Use a pre‑flight `hermes kanban show` check before each `create`. |

---

## 9. Next Steps (Phase 2)

1. **Implement full MCP resource scheme (`helos://`)** – expose memory tiers & knowledge graph as first‑class resources.
2. **Integrate Compact Verbatim** into `helos/research/context_compressor.py`.
3. **Automated daily consolidation job** (Helos cron) that merges related session summaries into higher‑level “insight” nodes.
4. **Public‑facing Ilium CLI** (`ilium-cli`) that wraps Opencode commands, container management, and Helos‑API calls.

---

*Report generated automatically by the Helos research pipeline (Thoth engine).*