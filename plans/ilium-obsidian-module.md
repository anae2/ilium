# Ilium Obsidian Module Implementation Plan

## Overview
Create a comprehensive **Obsidian Module** for Ilium that consolidates the three in‑development sub‑modules (Search API, Real‑time Vault Watcher, Context Compression Engine) into a single, AI‑ready service. The module will expose high‑level operations to Helos/Ilium agents:
1. **Search** – query the vector store via the Ilium Search API.
2. **Live Sync** – automatically re‑index vault changes using the Real‑time Vault Watcher.
3. **Compression** – compress large note payloads before they are processed by downstream agents.

The module will also incorporate the latest research on Obsidian vault organization (see `C:/helos/vault/Research/Ilium/obsidian_management_for_ilium.md`) to enforce metadata‑driven relevance weighting and front‑matter standards.

---

## Dependencies
| Category | Dependency | Reason |
|---|---|---|
| **Core** | `opencode` CLI | Scaffold the module and its service entry point. |
| | `helos` Python package | Access vault sync, memory, and relevance utilities. |
| | `FastAPI` | Provide HTTP endpoints for search and compression. |
| **Sub‑Modules** | `ilium_search_api` (module) | Exposes `/ilium/search` endpoint. |
| | `ilium_vault_watcher` (service) | Watches `/c/Users/Illum/helos/vault` and triggers `helos.cortex vault sync`. |
| | `ilium_context_compression` (module) | Provides `compress(content)` utility. |
| **Plugins / Research** | `obsidian_management_for_ilium.md` | Provides folder hierarchy, front‑matter schema, and plugin recommendations. |
| | `watchdog` library | File‑system events for the watcher service. |
| | `dataview` & `Obsidian Git` plugins (user‑side) | Guarantees versioned, queryable notes for agents. |
| **Testing** | `pytest` & `httpx` | Unit & integration tests for FastAPI routes. |
| | `redis` (optional) | Event queue for watcher notifications (if needed). |

---

## Implementation Steps
### 1. Scaffold the top‑level module
```bash
opencode create module ilium_obsidian_module
cd ilium_obsidian_module
```
Create the package structure:
```
ilium_obsidian_module/
│   __init__.py
│   api.py               # FastAPI app
│   watcher.py           # Wrapper to start ilium_vault_watcher service
│   compression.py       # Thin wrapper around ilium_context_compression.compress
│   search.py            # Proxy to ilium_search_api.search endpoint
│   config.yaml          # Paths, auth, optional Redis config
│   tests/
│       test_api.py
│       test_watcher.py
│       test_compression.py
```
### 2. Integrate sub‑modules
- **Search Wrapper (`search.py`)**
  ```python
  import requests
  from .config import CONFIG
  def search(query: str, limit: int = 10):
      resp = requests.get(
          f"{CONFIG['search_url']}/ilium/search",
          params={"query": query, "limit": limit},
          headers={"Authorization": f"Bearer {CONFIG['auth_token']}"},
      )
      resp.raise_for_status()
      return resp.json()
  ```
- **Compression Wrapper (`compression.py`)**
  ```python
  from ilium_context_compression.pipeline import compress as _compress
  def compress(content: str) -> str:
      return _compress(content)
  ```
- **Watcher Control (`watcher.py`)**
  ```python
  import subprocess
  def start_watcher():
      # Launch the existing ilium_vault_watcher service as a background process
      subprocess.Popen(["hermes", "daemon", "start", "ilium_vault_watcher"])
  ```
### 3. Build the FastAPI service (`api.py`)
```python
from fastapi import FastAPI, HTTPException, Depends
from .config import CONFIG
from .search import search as _search
from .compression import compress as _compress
from .watcher import start_watcher

app = FastAPI(title="Ilium Obsidian Module")

def verify(token: str = CONFIG['auth_token']):
    if token != CONFIG['auth_token']:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True

@app.on_event("startup")
async def startup():
    # Ensure the real‑time watcher is running
    start_watcher()

@app.get("/obsidian/search")
async def api_search(query: str, limit: int = 10, _: bool = Depends(verify)):
    return await _search(query, limit)

@app.post("/obsidian/compress")
async def api_compress(content: str, _: bool = Depends(verify)):
    return {"compressed": _compress(content)}
```
### 4. Configuration (`config.yaml`)
```yaml
search_url: "http://localhost:8000"   # Ilium Search API service
auth_token: "{{ENV.ILIUM_OBSIDIAN_TOKEN}}"
redis_url: "redis://localhost:6379"   # optional, for future event queues
```
### 5. Documentation & Knowledge‑Base Links
- Add a section to `C:/Ilium/docs/obsidian_module.md` describing the HTTP API, usage examples, and required Obsidian plugins.
- Update the vault note `Research/obsidian_management_for_ilium.md` with a link to this new plan.
- Cross‑link the plan from the existing **Ilium Architecture** note (`C:/Ilium/docs/agentic_engineering_documentation.md`).
### 6. Testing Strategy
1. **Unit Tests** (`tests/test_api.py`)
   - Mock `requests.get` for the search wrapper; assert correct payload and error handling.
   - Directly call `compress` with a large markdown sample; verify output token count < 70% of input.
2. **Integration Tests**
   - Spin up the FastAPI app with `uvicorn` in a subprocess, send real HTTP requests via `httpx`, and confirm responses.
   - Start the watcher service, edit a temporary note in the vault, then query the vector store to ensure the note is re‑indexed.
3. **Load Tests**
   - Use `locust` or a simple async script to fire 100 concurrent `/obsidian/search` requests; assert average latency < 250 ms.
4. **Security Tests**
   - Attempt requests with an invalid token; expect 401.
### 7. CI/CD Integration
- Add the module to the Helos CI pipeline (`scripts/ci.yml`). Steps:
  1. `opencode lint ilium_obsidian_module`
  2. `pytest ilium_obsidian_module/tests`
  3. Build a Docker image `ilium/obsidian-module:latest` exposing port 8000.
  4. Deploy to the local Helos container orchestrator.
### 8. Deployment & Runtime
- Register the service in `helos/services/__init__.py` under the name `ilium_obsidian_module`.
- Provide a Helm‑style Helmfile entry (or simple systemd unit) to start the container on host boot.
- Ensure the module logs to the Helos central logging facility (`log_level: INFO`).

---

## Kanban Integration
```bash
hermes kanban create "Implement Ilium Obsidian Module" --description "See C:/Ilium/plans/ilium-obsidian-module.md"
hermes kanban create "Write unit & integration tests for Obsidian Module"
hermes kanban create "Add documentation to Ilium docs and vault"
hermes kanban create "Configure CI/CD pipeline for Obsidian Module"
hermes kanban create "Deploy Obsidian Module container and verify end‑to‑end"
```
Link the plan to the feature cards via comments (example for the first card):
```bash
hermes kanban comment <card_id> "Plan: C:/Ilium/plans/ilium-obsidian-module.md"
```

---

## References
- **Implementation plans**: `ilium-search-api.md`, `ilium-real-time-vault-watcher.md`, `ilium-context-compression-engine.md`
- **Research note**: `C:/helos/vault/Research/Ilium/obsidian_management_for_ilium.md`
- **Helos architecture**: `C:/Ilium/docs/agentic_engineering_documentation.md`
- **Obsidian plugins**: Dataview, Obsidian Git, Smart Connections, Obsidian MCP Server (see research note).

---

*Prepared on 2026‑05‑28. This plan assumes the three sub‑modules are near‑complete and that the Helos vault is already indexed.*
