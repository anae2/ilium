"""JSON bridge between OpenCode custom tools and helos kernel.

Called by the OpenCode plugin via Bun's `$` shell::

    python -m helos.bridge <tool_name> '<json_args>'

Reuses the same handlers registered with the Hermes plugin.
"""

from __future__ import annotations

import base64
import json
import sys

from helos.hermes_plugin import (
    _handle_boot,
    _handle_status,
    _handle_reflect,
    _handle_research,
    _handle_research_skill,
    _handle_memory_store,
    _handle_memory_recall,
    _handle_agent_discover,
    _handle_agent_call,
    _handle_rd_loop,
    _handle_esoteric_now,
    _handle_vault_sync,
    _handle_launch_hermes,
)

_HANDLERS = {
    "boot": _handle_boot,
    "status": _handle_status,
    "reflect": _handle_reflect,
    "research": _handle_research,
    "research_skill": _handle_research_skill,
    "memory_store": _handle_memory_store,
    "memory_recall": _handle_memory_recall,
    "agent_discover": _handle_agent_discover,
    "agent_call": _handle_agent_call,
    "rd_loop": _handle_rd_loop,
    "esoteric_now": _handle_esoteric_now,
    "vault_sync": _handle_vault_sync,
    "launch_hermes": _handle_launch_hermes,
}


def _ensure_booted() -> None:
    """Auto-boot the kernel if it hasn't been initialized this process."""
    from helos.agents.registry import registry as agent_registry
    if len(agent_registry) == 0:
        from helos.kernel.boot import boot
        boot()


def main() -> None:
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: python -m helos.bridge <tool> [json_args | --stdin]"}))
        sys.exit(1)

    tool_name = sys.argv[1]
    if tool_name not in ("boot",):
        _ensure_booted()

    if len(sys.argv) > 2:
        raw = sys.argv[2]
        if raw == "--stdin":
            raw_args = sys.stdin.read()
        else:
            try:
                raw_args = base64.b64decode(raw).decode("utf-8")
            except Exception:
                raw_args = raw
    else:
        raw_args = "{}"

    try:
        args = json.loads(raw_args)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid JSON args: {e}"}))
        sys.exit(1)

    handler = _HANDLERS.get(tool_name)
    if not handler:
        print(json.dumps({"error": f"Unknown tool: {tool_name}"}))
        sys.exit(1)

    try:
        result = handler(args)
        print(result)
    except Exception as e:
        print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
        sys.exit(1)


if __name__ == "__main__":
    main()
