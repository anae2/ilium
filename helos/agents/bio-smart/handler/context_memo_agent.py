#!/usr/bin/env python3
"""Context‑and‑Memory stream handler for the Bio‑Smart swarm.

This lightweight agent runs in the same pool as the other cells and
provides two key services to the swarm:

1. **Context compression** – normalises and serialises a snapshot of the
   internal state of all cells in the pool (CPU utilisation, current
   energy, recent actions).  The snapshot is sent as a JSON blob to the
   `context.stream` MCP topic.

2. **Memory audit** – collects the last few log lines and the current
   commits of every agent directory, then pushes a compact record to the
   `memory.audit` topic.  The information is useful for optimisation
   agents that decide whether to prune, reorder, or re‑cluster the team.

The handler is intentionally **stateless**; all state is taken from the
file system or MCP, making the agent easy to restart or hot‑replace.

Typical usage:

    python context_memo_agent.py

The agent simply runs in an infinite loop, publishing a snapshot every
``interval`` seconds.
"""

import json
import os
import subprocess
import time
from pathlib import Path
from datetime import datetime

from hermes.mcp import mcp

# Configuration ----------------------------------------------------------------
INTERVAL_SECONDS = 5
# Number of log lines to capture per agent (empty => capture all last 200 lines)
LOG_LINES = 200

# -----------------------------------------------------------------------------

def get_cpu_usage(agent_name: str) -> float:
    """Return the average CPU percentage for the given agent container.
    Works on Windows via `tasklist /svc` and on Linux via `ps`.
    """
    try:
        if os.name == 'nt':
            result = subprocess.run(
                ['tasklist', '/fi', f"imagename eq {agent_name}.exe"],
                capture_output=True, text=True, check=True
            )
            # Parse CPU? tasklist doesn't give CPU, so fallback to 0
            return 0.0
        else:
            result = subprocess.run(
                ['ps', '-o', 'pcpu=', '-C', agent_name],
                capture_output=True, text=True, check=True
            )
            cpu = float(result.stdout.strip()) if result.stdout.strip() else 0.0
            return cpu
    except Exception:
        return 0.0


def get_energy_state(pool_path: Path) -> dict:
    """Read the current energy pool snapshot from the YAML file."""
    import yaml
    yaml_path = pool_path / "energy_pool.yaml"
    try:
        with yaml_path.open("r") as f:
            data = yaml.safe_load(f)
            return data
    except Exception:
        return {}


def get_recent_logs(agent_dir: Path, lines: int = LOG_LINES) -> list:
    """Return the last ``lines`` lines of the wheel's `actuation.log` if it exists."""
    log_path = agent_dir / "actuation.log"
    if not log_path.exists():
        return []
    try:
        with log_path.open("r") as f:
            return f.readlines()[-lines:]
    except Exception:
        return []


def get_git_status(agent_dir: Path) -> dict:
    """Return a minimal status of the git repo – branch + staged+unstaged changes."""
    try:
        cwd = str(agent_dir)
        branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=cwd, text=True).strip()
        staged = subprocess.check_output(["git", "diff", "--name-only", "--staged"], cwd=cwd, text=True).splitlines()
        unstaged = subprocess.check_output(["git", "diff", "--name-only"], cwd=cwd, text=True).splitlines()
        return {
            "branch": branch,
            "staged": staged,
            "unstaged": unstaged,
        }
    except Exception:
        return {"branch": "unknown", "staged": [], "unstaged": []}


# Main loop -------------------------------------------------------------------

AGENT_NAMES = ["perception", "reasoning", "actuation"]
ROOT_DIR = Path("C:/Ilium/helos/agents/bio-smart")

while True:
    snapshot = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "agents": {},
    }

    for name in AGENT_NAMES:
        agent_dir = ROOT_DIR / name
        snapshot["agents"][name] = {
            "cpu": get_cpu_usage(name),
            "energy": get_git_status(agent_dir),  # placeholder; will replace below
            "logs": get_recent_logs(agent_dir),
        }

    snapshot["pool_energy"] = get_energy_state(ROOT_DIR).get("pool", {}),

    # Publish two topics: full snapshot & auditor snapshot
    mcp.publish("context.snapshot", snapshot)
    mcp.publish("memory.audit", snapshot["agents"])

    time.sleep(INTERVAL_SECONDS)

PY