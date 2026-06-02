# Future-Facing Research: Evolving Helos' Front-End User Interface

*Date: 2026-06-03*
*Status: Research Report — Pending Architecture Decisions*

---

## Executive Summary

Helos' current frontend (React 18 + Zustand + ReactFlow, ~150 LOC App.jsx, ~5 components) is a functional proving ground that demonstrates the core agent-dashboard concept. However, it lacks the interactive depth, real-time richness, generative intelligence, and encyclopedia-grade knowledge presentation that Helos' sophisticated backend (5 Daimons, Graphiti temporal knowledge graph, 13 research modes, language module with voice evolution, workflow reflection engine) deserves.

This report analyzes the 2025-2026 state of AI agent front-ends, identifies exactly where Ilium leads and lags, and proposes a phased evolution plan across 8 capability areas: chat, context harnessing, memory visualization, automated reports, encyclopedia pages, workflow editing, project dashboards, and the reflection UI.

---

## 1. Current State Assessment

### What Ilium Has (Strengths)

| Component | Implementation | Assessment |
|-----------|---------------|------------|
| React + Zustand store | 156 LOC, 5 Daimon models | Functional but basic; no TypeScript |
| WebSocket event bus | 231 LOC useAGUIEvents | AG-UI compatible event types already |
| ReactFlow workflow canvas | AgentNode per Daimon | Static; no live execution overlay |
| Dashboard panels | Metrics, Recommendations, Detail | Placeholder panels with polling |
| 5 Daimon system | Thoth/Ptah/Seshat/Maat/Anpu | Industry-leading multi-agent orchestration |
| Soul persistence | JSON + Graphiti episodes | Unique; no competitor has this |
| Language module | 5 voices, translation, reports | Advanced for an agent backend |
| Workflow reflection engine | Event-driven breakpoints | Novel; published 2025-2026 research |

### What Ilium Lacks (Gaps)

| Gap | Impact | Severity |
|-----|--------|----------|
| No streaming chat | Helen can't have real-time conversations with Daimons | Critical |
| No context harnessing UI | Can't see what context Diumons are using | High |
| No memory visualization | Graphiti knowledge is invisible to Helen | High |
| No automated report viewer | Reports written to vault but not rendered in-app | High |
| No encyclopedia UI | Knowledge graph has no browsable interface | Medium |
| No workflow editor | Workflows are code-only; no visual editing | Medium |
| No project dashboards | Projects exist in backend but have no UI | Medium |
| No reflection visibility | Self-reflection runs silently; no feedback loop | Medium |
| No TypeScript | Maintenance risk as codebase grows | Low |

---

## 2. Industry Landscape (2025-2026)

### 2.1 CopilotKit / AG-UI Protocol (31.9k stars)

**What they do**: The de facto standard agent-frontend protocol.

**AG-UI Event Types** (Ilium already implements these semantics):
```
run_started     → Daimon begins execution
run_finished    → Daimon completes
run_error       → Daimon encounters error
text_message_start   → Streaming text begins
text_message_delta   → Token-by-token streaming
text_message_end     → Streaming text ends
tool_call_start      → Daimon invokes a tool
tool_call_end        → Tool call completes
state_snapshot       → Full Daimon state
state_delta          → Incremental state update
custom               → Domain-specific events
```

**CopilotKit React SDK features**:
- `<CopilotKit>` — provider wrapping the app with agent runtime
- `useCopilotAction()` — register actions agents can invoke from UI
- `useCopilotReadable()` — expose React state to agents
- `<CopilotTextarea>` — AI-powered rich text editor
- `<CopilotTask>` — Daimon-executable tasks that render as UI cards
- `<CopilotChat>` — streaming chat with human-in-the-loop

**A2UI Protocol** (AI-to-UI): Agents generate structured JSON that renders as interactive UI components (charts, forms, tables) — enables Daimons to create their own dashboards.

**Verdict for Ilium**: Ilium's event system is already AG-UI compatible at the semantic level. Adopting the CopilotKit protocol formally would enable plug-and-play with the $31.9k-star ecosystem. **Recommended for Tier 3 migration.**

### 2.2 Vercel AI SDK (ai package, 35k+ stars)

**What they do**: Streaming-first React hooks for AI chat.

**Key APIs**:
- `useChat()` — streaming chat with tool calling, attachments, multi-modal
- `useCompletion()` — streaming text completion
- `useObject()` — streaming structured JSON generation
- `streamUI()` — Server Components that stream React elements

**Streaming patterns**:
- Token-by-token rendering (feels alive)
- Tool call visualization (inline progress)
- Interrupt/resume (human-in-the-loop)
- Multi-step reasoning display

**Verdict for Ilium**: The `useChat` pattern maps directly to Ilium's Daimon dialogue modes (inner_monologue, daimon_dialogue, helen_dialogue). **Recommended for Tier 1 (streaming thoughts) and Tier 2 (chat interface).**

### 2.3 LangGraph (33.6k stars)

**What they do**: Production-grade agent orchestration with React SDK.

**React SDK features** (`@langchain/langgraph-sdk-react`):
- `useStream()` — streaming graph execution with checkpoints
- Interrupt/resume — human-in-the-loop at any graph node
- Time-travel — navigate state history
- Subgraphs — nested agent workflows

**Verdict for Ilium**: LangGraph's interrupt pattern maps to Ilium's duty dispatch + Helen approval workflow. The checkpoint/resume model maps to Daimon soul persistence. **Ilium's backend is more ambitious than LangGraph's frontend; we should build our own visualization.**

### 2.4 AgentOps (5.6k stars)

**What they do**: Agent observability and debugging.

**Key features**:
- Trace every LLM call, tool invocation, agent step
- Cost tracking per agent
- Latency profiling
- Human-in-the-loop approval gates

**Verdict for Ilium**: Ilium's workflow reflection breakpoints + study_log + improvement_proposals provide deeper self-analysis than AgentOps' observability. But the visualization patterns (waterfall traces, cost dashboards) are worth adopting. **Recommended for Tier 2 (MetricsPanel upgrade).**

### 2.5 Generative UI (Vercel, OpenAI, Anthropic)

**What it is**: AI-generated React components rendered in real-time.

**Patterns**:
- Server Components that stream from LLM output
- Structured JSON → React component mapping
- Daimons create their own UI (charts, summaries, action cards)
- Self-improving UI based on reflection results

**Verdict for Ilium**: This is the killer feature. Imagine Thoth generating a live research dashboard with charts, citation graphs, and action items — all from a single `reflection.breakpoint` event. **Recommended for Tier 3 (category-defining capability).**

---

## 3. Capability Areas for Evolution

### 3.1 Streaming Chat Interface

**Current state**: Helen interacts via terminal text commands. No real-time dialogue.

**Target state**: Multi-modal chat with Daimons featuring:
- Token-by-token streaming text (WebSocket `text_message_delta` events)
- Tool call visualization (inline progress bars per tool execution)
- Multi-turn conversations with context threading
- Voice profile rendering (each Daimon's styled output)
- Thinking/reasoning chain view (expandable thought streams)

**Implementation path**:
```
Phase 1: Add useChat-style hook that subscribes to daimon.soul_entry events
Phase 2: Render streaming tokens with Daimon voice styling (from Language Module)
Phase 3: Add tool call cards (show tool name, args, progress, result)
Phase 4: Add conversation threading (session_id → message history)
Phase 5: Add multi-selector (chat with any Daimon or Daimon-group)
```

**Events needed** (already available):
- `daimon.soul_entry` — Daimon thoughts/opinions
- `duty.dispatched` — Tool call events
- `memory.stored` — Knowledge storage events

### 3.2 Context Harnessing UI

**Current state**: Helen has no visibility into what context Daimons use for decisions.

**Target state**: Real-time context visualization showing:
- Active working memory (last 20 entries, FIFO)
- Short-term memory window (sliding 100 entries)
- Graphiti queries and results (semantic knowledge lookup)
- Source library (quality-ranked sources being referenced)
- Search queries active in the pipeline

**Implementation path**:
```
Phase 1: Add "Context" tab to DaimonDetailPanel
Phase 2: Fetch working/short memories via REST API
Phase 3: Show Graphiti search queries and results in real-time
Phase 4: Add source library panel (quality tiers, study status)
Phase 5: Add memory tier visualization (4-tier pyramid diagram)
```

### 3.3 Memory Visualization

**Current state**: Graphiti is a backend-only knowledge graph. No UI exists.

**Target state**: Interactive knowledge graph browser featuring:
- Entity relationship diagram (nodes = entities, edges = relationships)
- Temporal timeline (time-travel through knowledge states)
- Entity pages (click any entity to see all facts, sources, Daimon opinions)
- Memory tier inspector (see what's in working/short/long/reflective)
- Source-to-knowledge tracing (click a fact → see its source chain)

**Implementation path**:
```
Phase 1: Add Graphiti REST endpoints (entity list, entity detail, timeline)
Phase 2: Build entity relationship view (ReactFlow or D3 force graph)
Phase 3: Add entity detail panel (facts, sources, opinions, related entities)
Phase 4: Add time-travel slider (see knowledge state at any point in time)
Phase 5: Add memory tier inspector (4-tier visualization with drill-down)
```

### 3.4 Automated Report Viewer

**Current state**: Research reports are written to Obsidian vault as markdown. Not rendered in-app.

**Target state**: Rich report viewer with:
- Live report generation (watch Daimons write reports in real-time)
- Report browser (all 13 research modes, searchable, filterable)
- Quality badges (S/A/B/C/D tier per source)
- Citation graphs (visualize source → claim relationships)
- Report comparison (side-by-side comparison mode)
- Export to Obsidian (one-click vault sync)

**Implementation path**:
```
Phase 1: Add report fetching REST API (list, detail, search)
Phase 2: Build markdown renderer with Obsidian syntax support
Phase 3: Add source quality indicators (tier badges, authority scores)
Phase 4: Build comparison view (side-by-side report diff)
Phase 5: Add live report streaming (token-by-token report generation)
```

### 3.5 Helos Encyclopedia

**Current state**: Obsidian vault is the only knowledge UI. No browsable encyclopedia.

**Target state**: Built-in encyclopedia featuring:
- Wiki-style pages for every knowledge domain (AI-Systems, Enochian-Magic, etc.)
- Auto-generated from Graphiti entities + Obsidian vault
- Daimon-curated (each Daimon writes/maintains pages in their domain)
- Cross-referenced (automatic [[wiki-linking]] between pages)
- Quality-scored (show source quality, freshness, citation count)
- Timeline view (evolution of knowledge over time)

**Implementation path**:
```
Phase 1: Build encyclopedia page component (markdown w/ frontmatter)
Phase 2: Generate pages from Graphiti entities (auto-summarize)
Phase 3: Add domain MOC (Map of Content) for each topic area
Phase 4: Add Daimon authorship (show which Daimon wrote/updated each page)
Phase 5: Add knowledge gap indicators (highlight under-researched areas)
```

### 3.6 Workflow Editor

**Current state**: Agent workflows are defined in code (ReactFlow nodes). No visual editing.

**Target state**: Visual workflow builder featuring:
- Drag-and-drop workflow creation (Daimon nodes, tool nodes, decision nodes)
- Live execution overlay (animate active workflow steps)
- Breakpoint visualization (pause/inspect at reflection points)
- Workflow optimization (AI-suggested improvements from reflection data)
- Template library (research_task, error_recovery, etc.)

**Implementation path**:
```
Phase 1: Add workflow JSON import/export (save/load workflows)
Phase 2: Add node palette (Daimon nodes, tool nodes, conditional nodes)
Phase 3: Build workflow properties panel (edit node config)
Phase 4: Add live execution overlay (highlight active node, show data flow)
Phase 5: Add AI optimization suggestions (from workflow reflection proposals)
```

### 3.7 Project Dashboard

**Current state**: Projects exist in backend store. Dedicated UI panels imported but not rendered.

**Target state**: Rich project management featuring:
- Project cards (title, status, assigned Daimon, progress)
- Research pipeline (sources → reading → synthesis → report)
- Timeline view (project milestones, research sessions)
- Knowledge contributions (what the project added to Graphiti)
- Daimon assignments (which Daimon works on what subtask)

**Implementation path**:
```
Phase 1: Restore DashboardPanel rendering (currently imported but not shown)
Phase 2: Add project CRUD (create, update, archive projects)
Phase 3: Add research pipeline visualization (source → study → synthesize)
Phase 4: Add timeline view (research sessions, milestones, reflections)
Phase 5: Add knowledge contribution metrics (entities added, sources studied)
```

### 3.8 Reflection & Self-Improvement UI

**Current state**: Self-reflection runs silently. No UI for Daimon growth.

**Target state**: Complete reflection transparency featuring:
- Live reflection feed (Daimon self-assessment in real-time)
- Growth pathway tracker (visualize skill level progression over time)
- Improvement proposal cards (proposed changes with apply/reject)
- Voice evolution monitor (see how Daimon personality drifts)
- Knowledge gap heatmap (what the Daimon doesn't know yet)
- Session reflection summary (after each work session)

**Implementation path**:
```
Phase 1: Add "Reflection" tab to DaimonDetailPanel
Phase 2: Feed reflection.breakpoint events into live stream
Phase 3: Add growth pathway visualization (skill level over time)
Phase 4: Build improvement proposal cards (priority, effort, impact)
Phase 5: Add voice evolution monitor (drift visualization)
```

---

## 4. Recommended Architecture Evolution

### Phase 1: Immediate (Weeks 1-2) — No Framework Change

**Add these features using existing React + Zustand stack:**

1. **Streaming thought display** — Subscribe to `daimon.soul_entry` events, render as live feed in DaimonDetailPanel
2. **Tool call visualization** — Show `duty.dispatched` events as inline progress cards
3. **Report browser** — Fetch reports from API, render as styled markdown pages
4. **Reflection feed** — Show `reflection.breakpoint` events as collapsible cards
5. **Connection quality indicator** — Show WebSocket health, polling status

**Effort**: ~200 LOC new components, ~100 LOC store additions

### Phase 2: Enhancement (Weeks 3-6) — Component Library

**Add new panels and upgrade existing ones:**

6. **Context harnessing panel** — Working/short/live memories, Graphiti queries
7. **Memory tier inspector** — 4-tier visualization with drill-down
8. **Project dashboard** — Full CRUD, research pipeline, timeline
9. **Metrics upgrade** — AgentOps-style waterfall traces, cost/latency
10. **Chat interface** — useChat-style hook, streaming tokens, tool call cards

**Effort**: ~1000 LOC new components, new REST API endpoints

### Phase 3: Transformation (Months 2-3) — Platform

**Major architecture improvements:**

11. **TypeScript migration** — Incremental, component-by-component
12. **Knowledge graph browser** — D3/ReactFlow entity relationship visualization
13. **Encyclopedia** — Wiki pages auto-generated from Graphiti
14. **Workflow editor** — Drag-and-drop visual workflow builder
15. **Generative UI** — Daimon-generated dashboard components (A2UI-style)
16. **CopilotKit/AG-UI integration** — Formal protocol adoption, plug-and-play ecosystem

**Effort**: ~3000 LOC, new infrastructure (Graphiti REST APIs, TS config)

---

## 5. Detailed Component Specifications

### 5.1 Streaming Chat: `ChatPanel.jsx`

```
Props: { daimonName, sessionId, onClose }
State: { messages, streamingMessage, toolCalls, context }
Events:
  — Subscribes to: daimon.soul_entry, duty.dispatched, workflow.step_complete
  — Publishes: chat.message (Helen's input to Daimon)
Features:
  — Token-by-token streaming with Daimon voice styling
  — Tool call cards (expandable: args → execution → result)
  — Context sidebar (what the Daimon knows right now)
  — Memory recall (search past conversations)
  — Multi-Daimon group chat
```

### 5.2 Context Harnessing: `ContextPanel.jsx`

```
Props: { daimonName }
State: { workingMemory, shortMemory, graphitiQueries, activeSources }
Data:
  — GET /api/daimon/:name/memory?tier=working → last 20 entries
  — GET /api/daimon/:name/memory?tier=short → last 100 entries
  — GET /api/graphiti/search?q=... → semantic knowledge
  — GET /api/source-library?topic=... → ranked sources
Features:
  — Live memory feed (new entries appear at top)
  — Memory tier selector (working/short/long/reflective tabs)
  — Source quality badges (S/A/B/C/D tier indicators)
  — Graphiti query inspector (see what the Daimon searched for)
```

### 5.3 Knowledge Graph: `KnowledgeGraph.jsx`

```
Props: { entityId, onEntitySelect }
State: { nodes, edges, selectedEntity, timelinePosition }
Data:
  — GET /api/graphiti/entities → list of all entities
  — GET /api/graphiti/entity/:id → entity detail + relationships
  — GET /api/graphiti/timeline?entity=:id → temporal facts
Features:
  — Force-directed graph (D3 or ReactFlow)
  — Entity detail panel (facts, sources, Daimon opinions)
  — Time-travel slider (see knowledge at any point)
  — Search and filter (by entity type, topic, quality)
  — Source tracing (click fact → see source chain)
```

### 5.4 Encyclopedia: `EncyclopediaPage.jsx`

```
Props: { domain, pageSlug }
State: { page, relatedPages, editMode }
Data:
  — GET /api/encyclopedia/:domain/:slug → page content
  — GET /api/encyclopedia/:domain → MOC (Map of Content)
Features:
  — Markdown rendering (Obsidian syntax compatible)
  — YAML frontmatter display (title, date, tags, quality)
  — Wiki-linking ([[PageName]] → clickable links)
  — Daimon authorship (who wrote/updated)
  — Quality indicators (source tier, freshness, citation count)
  — Knowledge gap highlights (under-researched sections)
```

### 5.5 Reflection Panel: `ReflectionPanel.jsx`

```
Props: { daimonName }
State: { reflections, selectedReflection, growthPathways }
Data:
  — GET /api/reflection/:daimon → recent reflections
  — GET /api/reflection/:daimon/growth → growth pathway data
  — GET /api/reflection/:daimon/voice-evolution → drift report
Features:
  — Live reflection feed (new breakpoints appear in real-time)
  — Reflection cards (trigger, findings, proposals, applied status)
  — Growth pathway visualization (skill levels over time)
  — Improvement proposal cards (priority/effort/impact matrix)
  — Voice evolution monitor (drift visualization)
  — Apply/reject proposals (send to SelfImprovementModule)
```

---

## 6. Backend API Requirements

The frontend evolution requires these new REST endpoints on the Node.js Event Bus (port 3001):

### Memory & Context
```
GET  /api/daimon/:name/memory
     ?tier=working|short|long|reflective
     &limit=20
     → [{id, content, timestamp, source, tags, metadata}]

GET  /api/daimon/:name/context
     → {working: [...], short: [...], graphiti_queries: [...], active_sources: [...]}
```

### Knowledge Graph
```
GET  /api/graphiti/entities
     ?topic=&limit=50
     → [{id, name, type, fact_count, last_updated}]

GET  /api/graphiti/entity/:id
     → {id, name, type, facts: [...], relationships: [...], sources: [...]}

GET  /api/graphiti/timeline?entity=:id&start=&end=
     → [{timestamp, fact, action, daimon}]
```

### Encyclopedia
```
GET  /api/encyclopedia/:domain
     → {domain, moc: [...], pages: [...]}

GET  /api/encyclopedia/:domain/:slug
     → {title, content, frontmatter: {...}, last_updated, daimon_author}
```

### Reports
```
GET  /api/reports
     ?mode=&topic=&limit=20
     → [{id, title, mode, date, sources_count, quality_summary}]

GET  /api/reports/:id
     → {title, content, frontmatter, sources: [...], quality_scores: {...}}
```

### Reflection
```
GET  /api/reflection/:daimon
     ?limit=20
     → [{id, trigger, timestamp, findings, proposals, applied}]

GET  /api/reflection/:daimon/growth
     → {checkpoints: [...], drift: {...}, pathways: {...}}

POST /api/reflection/:daimon/proposal/:id/apply
     → {success, changes_made}
```

### Projects
```
GET  /api/projects
     ?status=&domain=
     → [{id, title, status, assigned_daimon, progress, timeline: [...]}]

GET  /api/projects/:id
     → {title, description, status, timeline, research_sessions, knowledge_contributions}
```

---

## 7. Frontend Technology Decisions

### Stay vs. Migrate

| Component | Current | Recommended | Rationale |
|-----------|---------|-------------|-----------|
| React | 18 | Keep 18, add feature hooks | Stable, no migration cost |
| State | Zustand | Add TanStack Query for server state | Zustand fine for UI state; Query for API |
| Visualization | ReactFlow | Keep + add D3 for knowledge graph | ReactFlow for workflows; D3 for entity graphs |
| Styling | CSS Modules | Consider Tailwind for new components | Faster iteration on new panels |
| TypeScript | None | Migrate incrementally (Phase 3) | Maintenance safety as codebase grows |
| Build | Webpack 5 | Consider Vite for Phase 3 | Faster HMR during rapid development |

### New Dependencies to Consider

```
@tanstack/react-query   — Server state management, caching, background refetch
marked + highlight.js   — Markdown rendering with syntax highlighting
d3                     — Knowledge graph force-directed visualization
zustand/middleware      — Persist store to localStorage (Daimon state survives refresh)
date-fns               — Relative time formatting ("2 minutes ago")
```

---

## 8. Existing Frontend Strengths to Preserve

During any evolution, these patterns are worth keeping:

1. **AG-UI event subscription** — `useAGUIEvents` hook with auto-reconnect is solid
2. **Zustand store** — Simple, effective state container. Only add Query for server state.
3. **Per-Daimon status tracking** — The 5-badge status bar with glyphs is distinctive
4. **Notification center** — Works; just needs filtering and persistence
5. **ReactFlow workflow canvas** — Already exists; just needs live execution overlay
6. **Dark theme** — Default dark mode is correct for a "temple" interface
7. **Component isolation** — Each panel is a standalone component; easy to iterate

---

## 9. Ilium's Competitive Advantages in Frontend

These are things no competitor does — the frontend should showcase them:

1. **Multi-Daimon orchestration visualization** — 5 Daimons with real-time status, duty dispatch animation, inter-Daimon message flow
2. **Soul/personality display** — Each Daimon's voice, opinions, growth pathways, voice evolution
3. **Live self-reflection** — Watch Daimons think about their own improvement in real-time
4. **Workflow breakpoints as UI** — Pause/resume/inspect at reflection points (unique to Ilium)
5. **Temporal knowledge navigation** — Time-travel through what the system knew at any point
6. **Automated improvement proposals** — Daimons suggest their own code/workflow changes
7. **Quality-scored everything** — Sources, knowledge, reports all have S/A/B/C/D tiers
8. **Voice-styled output** — Every Daimon writes differently; frontend should render accordingly

---

## 10. Summary & Recommendation

**Do not rewrite. Evolve.**

Ilium's frontend architecture (React + Zustand + WebSocket event bus) is sound and matches industry patterns. The event system is already AG-UI compliant. The backend (Daimons, Graphiti, reflection engine, language module) is more sophisticated than what most open-source projects attempt.

**Recommended priority order**:

1. **Streaming chat** (Phase 1) — Highest Helen impact, lowest implementation cost
2. **Report viewer** (Phase 1) — Unlocks the research pipeline's output
3. **Reflection feed** (Phase 1) — Showcase Ilium's unique self-improvement capability
4. **Context panel** (Phase 2) — Debug and trust the system
5. **Project dashboard** (Phase 2) — Complete the management layer
6. **Knowledge graph** (Phase 3) — Visualize Graphiti's power
7. **Encyclopedia** (Phase 3) — The "vault" comes alive
8. **Workflow editor** (Phase 3) — Visual agent orchestration
9. **Generative UI** (Phase 3) — Daimon-created dashboards (category-defining)

Each phase builds on the previous. Phase 1 can be deployed in 2 weeks with the existing stack. Phase 3 is a 2-3 month effort that transforms Ilium from a command-line AI system into a living, self-improving, visually rich agent platform.

---

*Report compiled from: GitHub repository analysis (CopilotKit, LangGraph, AgentOps, Vercel AI SDK), AG-UI Protocol specification, Ilium codebase analysis, and 2025-2026 agent frontend research.*
