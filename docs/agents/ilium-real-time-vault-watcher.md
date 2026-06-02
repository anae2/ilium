---
title: Ilium Real-time Vault Watcher \u2013 Agent Specification
agent: thoth
version: 0.1.0
tags: [vault, watcher, sync]
vault_path: Research/ilium_real_time_vault_watcher_design_and.md
---

# Purpose
Run a background service that watches the Obsidian vault for `.md` changes, re‑indexes updated notes in Helos’s vector store, and optionally emits events for downstream agents.

# Implementation Overview
- Built with the Python `watchdog` library.
- Uses `helos.cortex vault sync` for incremental indexing.
- Emits a Redis Pub/Sub message `vault:update` with the path of the changed note.

# Dependencies
- `watchdog`
- `helos.cortex vault sync`
- Optional Redis client (`redis-py`)

# Deployment
- Packaged as an Opencode service `ilium_vault_watcher`.
- Started via `hermes daemon start ilium_vault_watcher`.

# Testing
- Unit tests in `tests/test_vault_watcher.py` (mock file events).
- End‑to‑end test: modify a note, verify the vector store reflects the change.

# Related Documentation
- `docs/protocols/hand-off.md`
- `docs/usage/vault_watcher_cli.md`
- Research report: `C:/Ilium/research/ilium_real_time_vault_watcher_design_and.md`
