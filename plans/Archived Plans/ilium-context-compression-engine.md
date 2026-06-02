# Ilium Context Compression Engine

## Overview
Create a pipeline that evaluates incoming content, retains the most relevant verbatim passages, and compresses the remainder into concise summaries, thereby reducing token usage for downstream agents.

## Dependencies
- Helos long‑term memory vector store (`helos/memory/long_term.py`)
- Relevance scoring module (`helos/agents/kali.md` provides relevance functions)
- Summarization model (local LLM or OpenRouter fallback)
- Opencode CLI for creating the pipeline module

## Implementation Steps
1. **Scaffold the module**
   ```bash
   opencode create module ilium_context_compression
   ```
2. **Add relevance scoring function** `compression/relevance.py`
   ```python
   from helos.agents.kali import score_relevance
   def top_verbatim(chunks, k=5):
       scores = [score_relevance(c) for c in chunks]
       top_idxs = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
       return [chunks[i] for i in top_idxs]
   ```
3. **Add summarization function** `compression/summary.py`
   ```python
   from helos.models import local_llm
   def summarize(text):
       return local_llm.summarize(text, max_tokens=200)
   ```
4. **Create pipeline orchestrator** `compression/pipeline.py`
   ```python
   def compress(content):
       chunks = split_into_chunks(content)
       verbatim = top_verbatim(chunks)
       remainder = [c for c in chunks if c not in verbatim]
       summary = summarize(' '.join(remainder))
       return '\n'.join(verbatim) + '\n\n' + summary
   ```
5. **Expose as utility function** for other agents to call.
6. **Write unit tests** covering relevance ranking and summary length.
7. **Integrate with Helos dispatch**: modify `helos/dispatcher.py` to call `compress` on large payloads before sending to agents.
8. **Deploy**: ensure the module is imported in Helos startup (`helos/__init__.py`).

## Testing Strategy
- Unit tests for `top_verbatim` (mock scores) and `summarize` (stub LLM).
- Property test: output token count should be < original token count by at least 30%.
- Integration test: run a sample large document through the pipeline and verify that verbatim sections are preserved.

## Documentation
- Add a section to `C:/Ilium/docs/context_compression.md` describing usage and configuration.
- Update the vault note `Research/ilium_context_compression_engine_design.md` with a link to this plan.

## Kanban Integration
```bash
hermes kanban create "Implement Context Compression Engine" --description "See C:/Ilium/plans/ilium-context-compression-engine.md"
hermes kanban create "Write tests for Context Compression Engine"
hermes kanban create "Integrate compression into Helos dispatcher"
```