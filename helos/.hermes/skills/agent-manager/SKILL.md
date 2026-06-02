# agent-manager

name: agent-manager
category: orchestration

description: |
  Watches a directory that contains Helos agents, keeps a JSON manifest
  (`agents.json`) with file‑level hashes, and automatically runs the
  `agent-file-optimizer` whenever a source file changes.  This guarantees
  that all agents stay lint‑free, correctly formatted and type‑checked,
  and that the manifest is always up‑to‑date for Helos.

inputs:
  - name: agents_root
    type: string
    description: Absolute path to the directory that contains the Helos agent folders.
  - name: poll_interval
    type: integer
    default: 10
    description: Seconds between filesystem polls (fallback if inotify unavailable).

outputs:
  - name: manifest_path
    type: string
    description: Path to the generated `agents.json` manifest.

steps:
  - name: start_watcher
    description: Spawn a background sub‑agent that watches the filesystem and calls the optimizer.
    command: |
      python $HOME/.hermes/skills/agent-manager/watch.py {{agents_root}} {{poll_interval}} &
    background: true

pitfalls: |
  * Requires `watchdog` Python package for efficient file‑system events. If not present, the script falls back to simple polling.
  * The watcher runs as a background process; use `hermes process list` to see its ID and `hermes process kill <id>` to stop it.
  * Ensure the agents folder is under version control – the manifest is useful for CI checks.
