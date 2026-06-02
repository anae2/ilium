---
type: wiki
topic: Knowledge Graph RAG for Agents
tags: [wiki, ai-systems, knowledge-graph, rag, retrieval]
created: 2026-06-01T02:00:00+00:00
source_vault: C:\Ilium\helos\vault\research\knowledge_graph_embeddings_agents_retrie.md
---

# Knowledge Graph + RAG for AI Agents

> *Part of the [[MOC-AI-Systems]] knowledge map.*
> *See also: [[AI-Agent-Memory-Systems]] | [[Helos-System-Architecture]]*
> *Source: Thoth research vault, 5 sources, 2026-05-27*

## Overview

Research on combining Knowledge Graphs with Retrieval-Augmented Generation for improved agent knowledge retrieval.

## Key Papers

### 1. Open-World RAG on Knowledge Graph (Multi-Agent)
**arXiv:2509.01238** — "Towards Open-World Retrieval-Augmented Generation on Knowledge Graph: A Multi-Agent Collaboration Framework"

- Multi-agent collaboration for KG-guided RAG
- Open-world knowledge graph expansion
- Agents discover and add new knowledge during retrieval

### 2. KG-Guided RAG (ACL Anthology)
Xiangrong Zhu et al. — "Knowledge Graph-Guided Retrieval Augmented Generation"

- KG-guided RAG outperforms pure vector retrieval
- Structured knowledge improves factual accuracy
- Hybrid approach: graph relations + semantic similarity

### 3. KG vs RAG Comparison
"Building AI Agents with Knowledge Graphs vs Retrieval-Augmented Generation"

- **Vector RAG**: Better for fuzzy semantic matching, unstructured content
- **Knowledge Graph**: Better for relationships, structured facts, reasoning
- **Hybrid (Best)**: KG for relationships + vector for semantic search

## Key Findings

1. KG-guided RAG provides more accurate citations
2. Multi-agent collaboration improves knowledge coverage
3. Open-world expansion allows agents to extend the KG during operation
4. Hybrid search (vector + graph) yields best results

## Helos Implementation

Helos uses **Graphiti** temporal knowledge graph:
- **Episodes**: Research findings stored as temporal facts with validity windows
- **Entities**: People, concepts, systems with typed relationships
- **Search**: Hybrid vector + graph traversal
- **Reflection**: Obsidian vault as read-optimized mirror

The trend toward **knowledge graph + vector hybrid** validates Helos's Graphiti-based architecture.

## Future Research Directions

- Multi-agent protocols for decentralized knowledge sharing and verification
- Dynamic, user-specific ontology generation from unstructured data
- Knowledge representation for evolving agent knowledge

## Related Notes

- [[AI-Agent-Memory-Systems]]
- [[AI-Agent-Infrastructure-2026]]
- [[Obsidian-Ilium-Integration]]
- [[Personal-Knowledge-Management]]

## Navigation

- **Up**: [[MOC-AI-Systems]]
- **Home**: [[_Home]]
- **Index**: [[_Index]]

---
*Integrated from Helos research vault | 5 sources | 2026-05-27*
