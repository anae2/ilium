---
type: moc
domain: AI-Systems
tags: [moc, domain/ai]
updated: 2026-06-01T02:30:00+00:00
---

# MOC: AI Systems

> Map of Content for **AI Systems** knowledge domain.
> Covers: agent architecture, infrastructure, memory systems, knowledge graphs, local LLMs, PKM integration.

## Overview

This domain captures all knowledge related to AI agent systems, including Helos's own architecture and research on external frameworks, infrastructure patterns, and integration strategies.

## Key Notes

### Architecture & Infrastructure
- [[Helos-System-Architecture]] — Full system architecture (10-layer stack, agent registry, data flow)
- [[AI-Agent-Infrastructure-2026]] — Production infrastructure stack (6 layers), orchestration frameworks, security
- [[Self-Improving-AI-Agents]] — Self-evolving agent patterns (SEAgent, EvoAgentX, AgentEvolver)

### Memory & Retrieval
- [[AI-Agent-Memory-Systems]] — 2026 memory landscape (Mem0, Zep, Letta, Cognee), 4-tier architecture
- [[Knowledge-Graph-RAG]] — KG + RAG hybrid approaches, multi-agent knowledge sharing

### Integration & Tools
- [[Obsidian-Ilium-Integration]] — MCP server, hybrid search, real-time indexing, diff-before-apply blueprint
- [[PKM-Obsidian-Knowledge-Management]] — PARA + Zettelkasten hybrid, vault structure, AI-PKM ecosystem
- [[Local-AI-LLM-Resources]] — USB-LLM, free models, WebClipping workflow, local-first policy

## Subtopic Clusters

### Agent Frameworks
- LangGraph (state machines), OpenAI Agents SDK (minimal), CrewAI (role-based), AutoGen (conversational)
- VibeServe (agent-synthesized infrastructure, 2026)

### Memory Systems
- Production: Mem0, Zep, Letta, Cognee, Hindsight, LangMem
- Helos: 4-tier (working/short/long/reflective) → Graphiti temporal KG

### Infrastructure
- MI9 Runtime Governance, graduated containment, circuit breakers
- Sandboxing: subprocess → Docker → VM (progressive)
- Model routing: premium for orchestration, CPU for tools, edge for classification

### Local AI
- USB-Uncensored-LLM: portable, air-gapped, cross-platform
- Free tier policy: OWL-Alpha → Local Ollama → Paid (last resort)

## Key Sources
- [[_Links-Index]] — Cross-reference of all sources

## Open Questions
- How to implement per-agent tool permissions without breaking existing workflows?
- Best approach for model gateway with failover + cost tracking?
- How to integrate WebClipper captures into the research pipeline automatically?

## Related MOCs

- [[MOC-Enochian-Magic]] — Esoteric system with computational parallels
- [[MOC-Esoteric-Studies]] — Broader esoteric context
- [[MOC-Ceremonial-Magic]] — Ceremonial practice

---
*Last updated: 2026-06-01*
*Thoth Research Daimon → Wiki Synthesis*
