# Helos — Hermes-Linked Esoteric Operating System

> "The temple bends but does not break."

Helos is a self-cultivating personal AI operating system. It bridges the Hermes AI agent
with local knowledge management (Obsidian), coding agents (Opencode), and containerized
services — all orchestrated through a unified kernel with persistent memory.

## Architecture

```
Hermes Agent ←→ Helos Plugin ←→ Helos Kernel
                                      ├── Agent System (Harness, Memory, Vault, Implementation)
                                      ├── Obsidian Vault (C:\helos\vault)
                                      ├── Memory Tiers (working/short/long/reflective)
                                      ├── Thoth Research Engine
                                      └── Container Interface (Docker → helapi + helcon)
```

## Quick Start

```bash
# Clone and install
git clone https://github.com/yourname/helos.git
cd helos
pip install -e ".[all]"

# Boot the kernel
python -m helos boot

# Run tests
pytest tests/ -x
```

## Project Structure

| Path | Purpose |
|------|---------|
| `helos/` | Core Python package — kernel, agents, memory, knowledge, persona |
| `helapi/` | FastAPI backend service (containerized) |
| `helcon/` | Streamlit UI (containerized) |
| `bridge/` | Hermes ↔ Opencode ↔ OpenChamber bridge protocols |
| `agents/` | Standalone agent scripts (Helen, Research, System) |
| `tools/` | CLI utilities and launchers |
| `tests/` | Test suite |
| `docs/` | Architecture decision records and planning docs |
| `architectures/` | Versioned architecture specifications |
| `personas/` | Persona definitions and masks |
| `vault/` | Helos Obsidian vault (gitignored by default) |

## Integrations

- **Hermes Agent** — Plugin entry point at `helos.hermes_plugin`
- **Opencode** — Config at `opencode.json`, bridge via `helos.cortex.opencode_*`
- **Obsidian** — Vault at `vault/`, indexed into ChromaDB
- **Docker** — `docker-compose.yml` for helapi + helcon services

## Configuration

```bash
# Copy and edit environment
cp .env.example .env
# Set: OPENROUTER_API_KEY, HELIOS_VAULT_PATH, etc.

# Or set via Hermes
hermes config set helos.vault_path C:\helos\vault
```

## License

MIT — Build your own temple.
