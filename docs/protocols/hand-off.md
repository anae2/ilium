# Hand‑off Protocol

## Purpose
Define the JSON payload structure exchanged between agents when a task hand‑off occurs.

## Payload Schema (JSON)
```json
{
  "feature": "string",            // e.g. "ilium-search-api"
  "stage": "planning|research|synthesis",
  "context_file": "string",      // absolute path to generated context markdown
  "metadata": {
    "generated_at": "ISO8601 timestamp",
    "source_notes": ["path/to/vault/note.md"],
    "relevant_backlog": ["C:/Ilium/backlog/feature_search_api.md"]
  }
}
```

## Usage
Agents pass this payload via the `--context` flag when invoking another agent with `python -m helos.cortex ask`.

## Validation
All agents must validate the payload against the schema using `jsonschema` before processing.
