# Decision 002: Triple Entry Points

## Context
Helos needs to be accessible from CLI, from Hermes agents, and programmatically.

## Decision
Provide three entry points:
1. `helos` CLI command via `[project.scripts]`
2. Hermes plugin via `[project.entry-points."hermes_agent.plugins"]`
3. Python import (`from helos import ...`)

## Consequences
- + Maximum flexibility — system management, agent interaction, and library use
- + Each entry point shares the same core
