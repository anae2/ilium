---
type: wiki
topic: AI Agent Infrastructure 2026
tags: [wiki, ai-systems, infrastructure, agents, orchestration]
created: 2026-06-01T02:00:00+00:00
source_vault: C:\Ilium\helos\vault\research\ai-agent-infrastructure-2026.md
---

# AI Agent Infrastructure — Platforms, Orchestration, Deployment & Runtime (2026)

> *Part of the [[MOC-AI-Systems]] knowledge map.*
> *See also: [[Helos-System-Architecture]] | [[Multi-Agent-Orchestration-Patterns]] | [[AI-Agent-Memory-Systems]]*
> *Source: Thoth research vault, 18 sources, 2026-05-29*

## Executive Summary

AI agent infrastructure has matured from experimental prototypes into production-grade systems in 2025-2026. Key players (LangGraph, OpenAI Agents SDK, CrewAI, AutoGen) converge on common patterns while diverging on philosophy: **low-level orchestration** (state machines, explicit control) vs **high-level autonomous** (goal-driven self-planning).

**Helos position**: Strong multi-agent architecture and tiered memory, but lacks production infrastructure — runtime governance, structured observability, sandbox execution, heterogeneous compute optimization.

## The Agent Infrastructure Stack (6 Layers)

```
Application Layer     → User interfaces, chat, voice, API
Orchestration Layer   → Multi-agent dispatch, planning, handoffs
Agent Runtime         → Execution loop, state management, memory
Tool & Integration   → APIs, sandboxes, MCP servers, filesystem
Model Serving         → LLM inference, model routing, caching
Infrastructure        → Containers, GPU, networking, observability, security
```

Helos has strong layers 2-4, partial layer 5, minimal layers 1 and 6.

## Orchestration Frameworks

| Framework | Approach | Key Feature | Helos Relevance |
|-----------|----------|-------------|-----------------|
| **LangGraph** | State machines | Checkpoints, human-in-the-loop | Session durability pattern |
| **OpenAI Agents SDK** | Minimal model-centric | Handoffs, guardrails, tracing | Handoff pattern cleaner than delegation |
| **CrewAI** | Role-based collaboration | Sequential/hierarchical/consensual | Maps to Harness orchestrator |
| **AutoGen** | Conversational | GroupChat with manager | Structured > free-form for reliability |
| **VibeServe** | Agent-synthesized infra | Per-workload specialization | Different agents need different runtimes |

## Production Runtime Requirements

1. State persistence (checkpoints, replay)
2. Timeout management (per step, per agent, per workflow)
3. Retry logic (exponential backoff)
4. Circuit breakers (disable failing tools/models)
5. Error propagation (structured error types)
6. Graceful degradation (partial results > hard failures)

### MI9: Runtime Governance (2025)
arXiv:2508.03858 — Six integrated components:
- Agency-Risk Index (quantify autonomy risk)
- Agent-Semantic Telemetry (capture goals, not just actions)
- Continuous Authorization (re-verify permissions mid-execution)
- FSM Conformance Engine (verify allowed patterns)
- Goal-Conditioned Drift Detection (detect deviation from intent)
- Graduated Containment (warn → constrain → pause → terminate)

**Helos application**: Token budget = terminate. Quality threshold = warn. Destructive git = pause for approval.

## Sandboxing

| Method | Isolation | Overhead | Use Case |
|--------|-----------|----------|----------|
| Docker container | Process + filesystem | Medium | Code execution, web scraping |
| WASM sandbox | Memory-only | Low | Data transformation |
| VM | Full OS | High | Untrusted code |
| Subprocess | Process | Very low | Simple tools (current Helos) |

**Recommendation**: Progressive sandboxing — subprocess → Docker → VM as risk increases.

## Model Routing (Heterogeneous Compute)

- Orchestration → Premium LLM on cloud GPU
- Tool execution → Fast CPU (local llama.cpp)
- Classification → Cheap edge models
- Research synthesis → Premium model
- Monitoring → Budget CPU model

## Multi-Agent Communication Topologies

| Topology | Best For | Risk |
|----------|----------|------|
| Hub-and-spoke | Hierarchical tasks | Single point of failure |
| Peer-to-peer | Creative collaboration | Unpredictable, token-heavy |
| Pipeline | Linear workflows | Slow, no parallelism |
| Event-driven | Async, reactive | Debugging difficulty |

**Helos**: Hub-and-spoke with event-driven elements. Solid choice.

## Human-in-the-Loop Patterns

- **Approval gate**: Destructive actions → pause for user
- **Quality gate**: Low confidence → human review
- **Ambiguity gate**: Low confidence → ask user
- **Escalation gate**: Agent stuck → transfer to human
- **Periodic checkpoint**: Every N turns → confirm direction

## Security: Agent-Specific Threats

- **Prompt injection**: Malicious input hijacks agent → input validation, output sanitization
- **Tool poisoning**: Malicious tool returns crafted output → tool result validation
- **Privilege escalation**: Agent uses tools beyond role → per-agent allowlists
- **Data exfiltration**: Agent sends data externally → output filtering, egress controls
- **Resource exhaustion**: Infinite loop → token/time budgets, circuit breakers

## Helos Infrastructure Assessment

### Strengths
- Agent registry & discovery (`helos.cortex discover`)
- 4-tier memory (ChromaDB + in-memory)
- Knowledge graph (NetworkX → now Graphiti)
- Research pipeline (Thoth 10-mode, up from 7-phase)
- Git governance (Kali)
- Autonomous cycles (Cron + Vishwakarma)
- Vault integration (Obsidian + MCP)

### Top Gaps & Recommendations

| Gap | Priority | Effort | Impact |
|-----|----------|--------|--------|
| Per-agent tool permissions | High | Medium | Security |
| Token/time budgets + circuit breakers | High | Medium | Reliability |
| Model gateway (failover + tiering) | High | Medium | Cost + reliability |
| Agent sandboxing (Docker) | High | Medium | Security |
| Structured observability (OTel) | Medium | Medium | Debuggability |
| Graduated containment | Medium | High | Safety |
| Agent health monitoring | Medium | Low | Reliability |
| HITL approval gates | Medium | Medium | Control |

### Top 3 Recommended Implementations

1. **Model Gateway** (~200 lines Python): Unified API, failover, tiering, cost tracking
2. **AgentRuntime class**: Wrap execution loop with timeouts, budgets, checkpoints, error handling
3. **Per-agent permission profiles**: YAML-defined capability profiles per agent

## Key References

1. VibeServe (Kamahori et al., 2026) — arXiv:2605.06068
2. Heterogeneous Agentic AI (Asgar et al., 2025) — arXiv:2507.19635
3. MI9 Runtime Governance (Wang et al., 2025) — arXiv:2508.03858
4. Semantic Kernel Multi-Agent (A.V. et al., 2025) — ICECA 2025
5. LangGraph — LangChain, 2024-2026
6. OpenAI Agents SDK — OpenAI, 2025
7. CrewAI — CrewAI Inc, 2024-2026
8. AutoGen — Microsoft, 2023-2025
9. Agentic Harness Engineering — arXiv:2604.25850
10. MemGPT — arXiv:2310.08560

## Navigation

- **Up**: [[MOC-AI-Systems]]
- **Home**: [[_Home]]
- **Index**: [[_Index]]

---
*Integrated from Helos research vault | 18 sources | 2026-05-29*
*Thoth Research Daimon → Wiki Synthesis*
