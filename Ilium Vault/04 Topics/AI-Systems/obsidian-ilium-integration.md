---
type: wiki
topic: Obsidian Ilium Integration Blueprint
tags: [wiki, ai-systems, obsidian, mcp, integration]
created: 2026-06-01T02:00:00+00:00
source_vault: C:\Ilium\helos\vault\research\Ilium\obsidian_integration_report.md
---

# Obsidian-Ilium Integration Blueprint

> *Part of the [[MOC-AI-Systems]] knowledge map.*
> *See also: [[Helos-System-Architecture]] | [[AI-Agent-Infrastructure-2026]]*
> *Source: Ilium research vault, 2026*

## Executive Summary

The Obsidian-AI integration landscape has crystallized into a **three-layer ecosystem**:
1. **AI-native PKM apps** (khoj, Smart Connections, Obsidian Copilot)
2. **MCP bridge servers** (mcpvault, obsidian-mcp-server)
3. **Agent-native tools** (Helos, DrDisc/obsidian-ai-agent)

Helos currently implements layers 2-3 but lacks many UI/UX features that top-ranked tools provide. The blueprint below provides a concrete integration path.

## Landscape (2025-2026)

| Layer | Projects | Core Capabilities | Relevance to Ilium |
|-------|----------|-------------------|--------------------|
| AI-Native PKM | khoj, Smart Connections, Obsidian Copilot, SurfSense | Local-first LLMs, multi-modal ingest, citation-rich chat | **UX bar** Helos must match |
| MCP Bridge | mcpvault (read-only), obsidian-mcp-server (read/write), obsidian-mcp (GraphQL) | Structured vault access via `obsidian://` URIs | Helos has native-MCP skill; extend to full MCP server |
| Agent-Native | obsidian-claude-pkm, DrDisc, Helos | Agent orchestration, tiered memory, knowledge graph | **Helos is most advanced** in this layer; gap is UX and real-time sync |

## Key Findings

1. **MCP is the de-facto standard** for vault-to-AI communication. All modern tools expose `obsidian://` resource URIs.
2. **Real-time indexing** (file-watcher + incremental vector updates) outperforms periodic full scans.
3. **Hybrid search** (vector + BM25 keyword) yields the best relevance for mixed-type content.
4. **Citation-rich answers** are the top user-valued feature; every AI-generated answer should include note links.
5. **Diff-before-apply** reduces accidental overwrites and aligns with "safe write" patterns.
6. **Relevance panel** (suggested related notes) drives knowledge discovery.
7. **Local-first models** (Ollama, llama.cpp) are now the default for privacy-sensitive users.

## Architectural Blueprint

```
+---------------------------+        +---------------------------+        +-------------------+
|   Ilium Container (Docker)|        |  Helos Kernel (Agents)    |        |  Obsidian Vault   |
|  - Opencode CLI           |◄──────►│  - Tiered Memory (4 tiers)|◄──────►│  - Markdown notes |
|  - FastAPI Service        |   MCP  │  - Knowledge Graph (NX)   |   MCP  │  - PDFs, images   |
|  - File-watcher (watchdog)|        │  - Agent Harness (Memory) |        |  - Attachments    |
+---------------------------+        +---------------------------+        +-------------------+
          ▲   ▲   ▲                               ▲   ▲   ▲
          │   │   │                               │   │   │
          │   │   └─► Hybrid Search (Vector+BM25) │   │   └─► Real-time Indexer
          │   └─────► MCP Server (read-only + safe write)
          └─────────► UI Extensions (Cited answers, Relevance, Diff-Apply)
```

### Key Components

- **MCP Server** (`obsidian-mcp-server`): Read-only URIs + controlled write endpoint (requires explicit permission)
- **Incremental Indexer**: Triggers on `watchdog` events, updates ChromaDB and BM25 index
- **Hybrid Search Service** (FastAPI `/search`): Returns ranked notes with scores and citations
- **Composer Service**: Receives AI-generated modifications, produces unified diff, returns for user approval
- **Relevance Engine**: Runs after each write, scans for semantically similar notes, pushes suggestions

## Implementation Roadmap

| Day | Milestone | Deliverable |
|-----|-----------|-------------|
| 1-2 | MCP Server – fork + permission flags | `services/mcp_server.py` + Dockerfile |
| 3 | File Watcher – watchdog integration | `services/watcher.py` |
| 4 | Incremental Indexer | `services/indexer.py` |
| 5 | Hybrid Search API | `api/search.py` |
| 6 | Citation Layer – `[[path#heading]]` | Updated `response_formatter.py` |
| 7 | Diff-Before-Apply workflow | `services/composer.py` |
| 8 | Relevance Panel – WebSocket | `ui/relevance.js` |
| 9 | Docker Compose – all services | `ilium.yml` |
| 10 | Testing & Documentation | End-to-end scenario |

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| MCP version drift | Pin MCP schema version; nightly compatibility tests |
| File-watcher overload (>10k notes) | Debounce (500ms), batch updates, monitor with psutil |
| Citation accuracy | Validate note existence before citing; fallback to plain text |
| Diff-review fatigue | Modal with clear Apply/Cancel; log every change for audit |
| Write endpoint security | Require `--grant-write` flag per session; log with user/timestamp |

## Future Exploration

1. **Cross-Vault Knowledge Synthesis** — unify Helos internal vault with Helen's personal vaults via shared embedding space
2. **Semantic Memory Compression** — auto-collapse older, redundant notes into higher-level "insight" notes
3. **Proactive Relevance Engine** — background agent that surfaces "you may have forgotten this" notes
4. **AI-Driven Vault Organization** — auto-tagging, auto-linking, folder suggestions via `knowledge-curator` agent

## Navigation

- **Up**: [[MOC-AI-Systems]]
- **Home**: [[_Home]]
- **Index**: [[_Index]]

---
*Integrated from Ilium research vault | 2026*
*Thoth Research Daimon → Wiki Synthesis*
