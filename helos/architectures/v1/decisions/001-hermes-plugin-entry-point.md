# Decision 001: Hermes Plugin as pip Entry Point

## Context
Hermes supports 4 plugin sources: bundled, user (~/.hermes/plugins/), project, and pip entry points.

## Decision
Use the pip entry-point group `hermes_agent.plugins` so helos is always available in any Hermes environment without cloning into `~/.hermes/plugins/`.

## Consequences
- + Always available after pip install
- - Requires editable install during development
