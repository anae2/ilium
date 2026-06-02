---
type: wiki
topic: Personal Knowledge Management with Obsidian
tags: [wiki, pkm, obsidian, knowledge-management, ai-systems]
created: 2026-06-01T02:00:00+00:00
source_vault: C:\Ilium\helos\vault\research\ (multiple PKM files)
---

# Personal Knowledge Management with Obsidian

> *Part of the [[MOC-AI-Systems]] knowledge map.*
> *See also: [[Obsidian-Ilium-Integration]] | [[AI-Agent-Memory-Systems]]*
> *Source: Thoth research vault — multiple PKM research files*

## Overview

This note synthesizes research from multiple PKM/Obsidian knowledge management studies conducted by Thoth. It covers the AI integration landscape, plugin ecosystem, and best practices for AI-augmented personal knowledge management.

## The Three-Layer AI-PKM Ecosystem (2025-2026)

### Layer 1: AI-Native PKM Apps
- **khoj** — Local-first LLM with multi-modal ingest, citation-rich chat
- **Smart Connections** — Semantic note connections via embeddings
- **Obsidian Copilot** — In-vault AI assistant with cited answers
- **SurfSense** — AI-powered knowledge surfacing

### Layer 2: MCP Bridge Servers
- **mcpvault** — Read-only vault access via MCP
- **obsidian-mcp-server** — Full read/write MCP server
- **obsidian-mcp** — GraphQL-like vault queries

### Layer 3: Agent-Native Tools
- **obsidian-claude-pkm** — Claude-integrated PKM workflows
- **DrDisc/obsidian-ai-agent** — Agent orchestration for vault operations
- **Helos** — Full agent system with tiered memory + knowledge graph

## Key PKM Patterns

### PARA + Zettelkasten Hybrid
The Ilium Vault uses a hybrid approach:
- **PARA** (Projects, Areas, Resources, Archive) for top-level organization
- **Zettelkasten** (atomic notes, links, MOCs) for knowledge structure
- **Numeric prefixes** (00-99) for folder ordering
- **MOCs** (Maps of Content) as primary navigation layer

### Vault Structure Best Practices
- **00 Inbox** — Quick capture, process daily
- **01 Daily** — Journal + work log (`YYYY-MM-DD.md`)
- **02 Projects** — Active projects with goals
- **03 Areas** — Ongoing responsibilities
- **04 Topics** — Knowledge domains with MOCs
- **05 People** — People notes
- **06 Sources** — Source references
- **07 Templates** — Note templates
- **08 Attachments** — Images, PDFs
- **09 Reports** — Research reports (mode_YYYYMMDD_slug.md)
- **99 Archive** — Inactive items

### AI Integration Best Practices
1. **Citation-rich answers** — Every AI-generated answer includes `[[note links]]`
2. **Diff-before-apply** — Review AI modifications before committing
3. **Hybrid search** — Vector + BM25 for best relevance
4. **Real-time indexing** — File-watcher + incremental updates
5. **Local-first models** — Privacy-sensitive users prefer Ollama/llama.cpp

## WebClipping Workflow

The Clippings folder uses the **WebClipper browser extension** to quickly capture webpages into Obsidian. This is a key workflow for:
- Capturing articles, blog posts, and research papers
- Preserving web content that may disappear
- Building a personal web archive
- Feeding captured content into the research pipeline

**Future direction**: WebClipper captures → Inbox processing → Thoth research synthesis → Wiki notes

## AI-Driven Vault Organization

Emerging patterns for AI-augmented vault management:
- **Auto-tagging** — AI suggests tags based on content
- **Auto-linking** — AI discovers connections between notes
- **Folder suggestions** — AI recommends organizational structure
- **Knowledge curator agent** — Background agent that periodically organizes and deduplicates

## Related Notes

- [[Obsidian-Ilium-Integration]]
- [[AI-Agent-Memory-Systems]]
- [[Helos-System-Architecture]]
- [[Knowledge-Graph-RAG]]

## Navigation

- **Up**: [[MOC-AI-Systems]]
- **Home**: [[_Home]]
- **Index**: [[_Index]]

---
*Integrated from multiple PKM research files in Helos vault*
*Thoth Research Daimon → Wiki Synthesis*
