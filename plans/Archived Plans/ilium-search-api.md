# Ilium Search API

## Overview
Expose a RESTful search API for Ilium that queries the Helos vector store and returns ranked results.

## Dependencies
- Helos long‑term memory module (`helos/memory/long_term.py`)
- FastAPI server (`helos/api/fastapi_server.py`)
- Opencode CLI (`opencode`)
- Existing authentication middleware

## Implementation Steps
1. **Create the module**
   ```bash
   opencode create module ilium_search_api
   ```
2. **Add endpoint** in `api/fastapi_server.py`
   ```python
   @app.get("/ilium/search")
   def search(query: str, limit: int = 10):
       results = long_term.search(query, limit=limit)
       return {"results": results}
   ```
3. **Wire authentication** – reuse `auth.verify_user` decorator.
4. **Update OpenAPI spec** – ensure the new endpoint appears.
5. **Write unit tests** in `tests/test_ilium_search_api.py`.
6. **Run integration test** against a populated vector store.
7. **Deploy** – restart the FastAPI service.

## Testing Strategy
- Unit test: mock `long_term.search` and verify response schema.
- Load test: simulate 100 concurrent queries, assert latency < 200 ms.
- End‑to‑end: real vector store query with known dataset, check ranking relevance.

## Documentation
- Add a section to `C:/Ilium/docs/api.md` with usage examples.
- Update the Helos knowledge base note `Research/ilium_search_api_feature_design_and_impl.md` with a link to this plan.

## Kanban Integration
```bash
hermes kanban create "Implement Ilium Search API" --description "See C:/Ilium/plans/ilium-search-api.md"
hermes kanban create "Write tests for Ilium Search API"
hermes kanban create "Update docs for Ilium Search API"
```