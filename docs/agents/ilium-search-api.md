---
title: Ilium Search API – Agent Specification
agent: thoth
version: 0.3.0
tags: [api, search, vector-store]
vault_path: Research/ilium_search_api_feature_design_and_impl.md
---

# Purpose
Expose a RESTful endpoint that accepts a query string and returns the top‑k ranked results from the Helos long‑term vector store.

# API Contract (OpenAPI)
```yaml
openapi: 3.0.0
info:
  title: Ilium Search API
  version: 0.3.0
paths:
  /ilium/search:
    get:
      summary: Search the vector store
      parameters:
        - in: query
          name: query
          schema:
            type: string
          required: true
        - in: query
          name: limit
          schema:
            type: integer
            default: 10
      responses:
        '200':
          description: Ranked results
          content:
            application/json:
              schema:
                type: object
                properties:
                  results:
                    type: array
                    items:
                      $ref: '#/components/schemas/ResultItem'
```

# Dependencies
- `helos/memory/long_term.py`
- `helos/api/fastapi_server.py`
- Auth middleware (`helos/middleware/auth.py`)

# Deployment
- Added to `helos/services/api.yaml` under `services:`
- Restart FastAPI via `hermes daemon restart fastapi`

# Testing
- Unit tests in `tests/test_ilium_search_api.py`
- Load test script `scripts/load_test_search_api.sh`

# Related Documentation
- `docs/protocols/hand-off.md`
- `docs/usage/search_api_cli.md`
- Research report: `C:/Ilium/research/ilium_search_api_feature_design_and_impl.md`
