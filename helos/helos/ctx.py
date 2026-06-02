"""CLI entry point for context save/load/status.

Usage:
    python -m helos.ctx save [--file <path>]
    python -m helos.ctx load [--file <path>]
    python -m helos.ctx status [--file <path>]
"""

from __future__ import annotations

import json
import pathlib
import sys


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args or args[0] in ("help", "--help", "-h"):
        print(__doc__)
        return 0

    command = args[0]
    kwargs = _parse_args(args[1:])

    if command == "save":
        from helos.kernel.boot import boot
        boot()
        from helos.context import save_context
        path = kwargs.get("file")
        result = save_context(file_path=path)
        print(json.dumps({
            "status": "ok",
            "file": str(path or "default"),
            "agents": len(result.get("agents", [])),
            "memory_total": sum(len(v) for v in result.get("memory", {}).values()),
            "kg_nodes": len(result.get("knowledge_graph", {}).get("nodes", [])),
        }, indent=2))
        return 0

    elif command == "load":
        from helos.context import load_context
        path = kwargs.get("file")
        data = load_context(file_path=path)
        print(json.dumps({
            "status": "ok",
            "file": str(path or "default"),
            "generated_at": data.get("generated_at", "?"),
            "version": data.get("format_version", "?"),
            "agents": len(data.get("agents", [])),
            "memory_total": sum(len(v) for v in data.get("memory", {}).values()),
            "kg_nodes": len(data.get("knowledge_graph", {}).get("nodes", [])),
        }, indent=2))
        return 0

    elif command == "status":
        from helos.kernel.config import config as cfg
        f = pathlib.Path(kwargs.get("file", str(cfg.context_file)))
        if f.exists():
            data = json.loads(f.read_text(encoding="utf-8"))
            print(json.dumps({
                "exists": True,
                "file": str(f),
                "generated_at": data.get("generated_at", "?"),
                "version": data.get("format_version", "?"),
                "agents": len(data.get("agents", [])),
                "memory_total": sum(len(v) for v in data.get("memory", {}).values()),
                "kg_nodes": len(data.get("knowledge_graph", {}).get("nodes", [])),
                "checksum": data.get("__checksum", "?")[:16] + "...",
            }, indent=2))
        else:
            print(json.dumps({"exists": False, "file": str(f)}))
        return 0

    else:
        print(f"Unknown command: {command}")
        print(__doc__)
        return 1


def _parse_args(args: list[str]) -> dict:
    kwargs: dict[str, str] = {}
    i = 0
    while i < len(args):
        if args[i].startswith("--") and i + 1 < len(args) and not args[i + 1].startswith("--"):
            kwargs[args[i][2:]] = args[i + 1]
            i += 2
        else:
            i += 1
    return kwargs


if __name__ == "__main__":
    sys.exit(main())
