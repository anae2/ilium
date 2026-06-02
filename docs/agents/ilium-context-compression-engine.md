---
title: Ilium Context Compression Engine \u2013 Agent Specification
agent: thoth
version: 0.2.0
tags: [compression, relevance, summarization]
vault_path: Research/ilium_context_compression_engine_design.md
---

# Purpose
Provide a pipeline that scores incoming content chunks for relevance, retains top verbatim passages, and compresses the remainder into concise summaries, reducing token usage for downstream agents.

# Core Functions
- `score_relevance(chunk)`: wrapper around `helos.agents.kali.score_relevance`.
- `top_verbatim(chunks, k=5)`: returns the k highest‑scoring chunks.
- `summarize(text)`: calls the local LLM summarizer (fallback to OpenRouter if needed).
- `compress(content)`: orchestrates the above, outputting verbatim + summary.

# Dependencies
- `helos/memory/long_term.py`
- Relevance module from `helos/agents/kali.md`
- Local LLM inference (`helos/models/local_llm`)

# Integration Points
- Modified `helos/dispatcher.py` to invoke `compress` on large payloads before routing to agents.
- Exposed as Opencode module `ilium_context_compression`.

# Testing
- Unit tests for relevance ranking and summary length reduction (target >30% token cut).
- Property test: verbatim sections are preserved verbatim.

# Deployment
- Imported in `helos/__init__.py` for auto‑load.
- Configurable via `config/context_compression.yaml` (k, max_tokens).

# Related Documentation
- `docs/protocols/hand-off.md`
- `docs/usage/context_compression_cli.md`
- Research report: `C:/Ilium/research/ilium_context_compression_engine_design.md`
