# Decision 003: Real Obsidian Vault

## Context
The vault serves as both the UI for Helen and the knowledge store for Helos.

## Decision
Maintain `C:\helos\vault\` as a real Obsidian vault with `.obsidian/` config directory. This enables community plugins, graph view, themes, and Obsidian's full feature set.

## Consequences
- + Full Obsidian ecosystem (plugins, themes, graph)
- + REST API plugin enables structured CRUD bridge
- - Requires Obsidian to be installed locally
