"""Context persistence — dump and load Helos runtime state to/from JSON.

Provides a single-file snapshot of the entire Helos ecosystem that any
fresh process (Hermes agent, opencode instance, openchamber server) can
ingest to instantly recreate full runtime context.

Usage:
    from helos.context import save_context, load_context
    save_context()                              # writes to config.context_file
    load_context("C:/Ilium/helos/helos_context.json") # restores full state

CLI:
    python -m helos.ctx save [--file <path>]
    python -m helos.ctx load [--file <path>]
    python -m helos.ctx status
"""

from __future__ import annotations

import hashlib
import json
import logging
import pathlib
import time
import uuid
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("helos.context")

FORMAT_VERSION = "1.0"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _checksum(data: dict) -> str:
    """SHA-256 of the canonical JSON payload (excluding __checksum itself)."""
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _verify_checksum(data: dict) -> bool:
    stored = data.pop("__checksum", None)
    if stored is None:
        logger.warning("No checksum in context file — skipping verification")
        return True
    computed = _checksum(data)
    data["__checksum"] = stored  # restore
    if stored != computed:
        logger.error("Context checksum mismatch: stored=%s computed=%s",
                     stored[:16], computed[:16])
        return False
    return True


def _mem_entry_to_dict(entry) -> dict:
    """Serialize a MemoryEntry (or duck-typed object) to a plain dict."""
    return {
        "content": entry.content,
        "tier": getattr(entry, "tier", "working"),
        "tags": list(getattr(entry, "tags", [])),
        "timestamp": getattr(entry, "timestamp", ""),
        "metadata": dict(getattr(entry, "metadata", {})),
    }


def save_context(file_path: str | None = None) -> dict:
    """Dump all Helos subsystem state to a JSON file.

    Captures: config, all 4 memory tiers, knowledge graph, agent registry,
    dispatch metadata, opencode config, and runtime flags.

    Args:
        file_path: Override path. Defaults to config.context_file.

    Returns:
        The serialized payload dict.
    """
    # All imports are lazy to avoid circular dependencies
    from helos.kernel.config import config as cfg
    from helos.memory import working, short_term
    from helos.memory.long_term import LongTermMemory
    from helos.memory.reflective import ReflectiveMemory
    from helos.knowledge.graph import knowledge_graph
    from helos.agents.registry import registry
    from helos.agents.dispatch import dispatch

    cfg.ensure_dirs()
    path = pathlib.Path(file_path) if file_path else cfg.context_file

    long_mem = LongTermMemory(cfg)
    ref_mem = ReflectiveMemory(cfg)

    payload: dict[str, Any] = {
        "format_version": FORMAT_VERSION,
        "generated_at": _now(),
        "generator": "helos.context.save_context v" + FORMAT_VERSION,
        "kernel": cfg.to_dict(),
        "memory": {
            "working": [_mem_entry_to_dict(e) for e in working.entries()],
            "short": [_mem_entry_to_dict(e) for e in short_term.entries()],
            "long": long_mem.entries(),
            "reflective": ref_mem.entries(),
        },
        "knowledge_graph": {
            "nodes": knowledge_graph.all_nodes(),
            "edges": knowledge_graph.all_edges(),
        },
        "agents": registry.list_agents(),
        "dispatch": {
            name: {
                "actions": [a["action"] for a in dispatch.list_actions(name)],
                "aliases": {
                    k.split(".")[1]: v
                    for k, v in dispatch._aliases.items()
                    if k.startswith(name + ".")
                },
            }
            for name in dispatch.agents()
        },
        "opencode": _get_opencode_config(cfg),
        "flags": {
            "debug": cfg.log_level == "DEBUG",
            "context_enabled": cfg.context_enabled,
            "autosave_interval_sec": cfg.autosave_interval_sec,
        },
    }

    # Compute and embed checksum
    payload["__checksum"] = _checksum(payload)

    # Atomic write: temp file then rename
    tmp = path.with_suffix(".tmp")
    try:
        tmp.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(path)
        logger.info(
            "Context saved: %s (%d agents, %d kg nodes, %d mem entries)",
            path,
            len(payload["agents"]),
            len(payload["knowledge_graph"]["nodes"]),
            sum(len(v) for v in payload["memory"].values()),
        )
    except Exception as e:
        logger.error("Failed to save context: %s", e)
        if tmp.exists():
            tmp.unlink()
        raise

    return payload


def load_context(file_path: str | None = None) -> dict:
    """Restore Helos runtime state from a JSON file.

    Populates: config, all memory tiers, knowledge graph, agent registry.
    Note: Dispatch handlers are live callables and cannot be serialized;
    only action names + aliases are restored. Agent modules must re-register
    their handlers at import time (this happens automatically on boot).

    Args:
        file_path: Override path. Defaults to config.context_file.

    Returns:
        The deserialized payload dict.
    """
    from helos.kernel.config import config as cfg
    from helos.memory import working, short_term
    from helos.memory.long_term import LongTermMemory
    from helos.memory.reflective import ReflectiveMemory
    from helos.knowledge.graph import knowledge_graph
    from helos.agents.registry import registry, AgentProfile
    from helos.agents.dispatch import dispatch

    path = pathlib.Path(file_path) if file_path else cfg.context_file
    if not path.exists():
        raise FileNotFoundError(f"Context file not found: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))

    # Version check
    ver = data.get("format_version", "0.0")
    if ver != FORMAT_VERSION:
        logger.warning(
            "Context file version %s differs from current %s — attempting load",
            ver, FORMAT_VERSION,
        )

    # Checksum verification (on a copy so we don't mutate the original)
    data_copy = dict(data)
    if not _verify_checksum(data_copy):
        raise ValueError(
            "Context file checksum verification failed — file may be corrupted"
        )

    # --- Kernel config ---
    if "kernel" in data:
        cfg.load_from_dict(data["kernel"])
        cfg.ensure_dirs()
        logger.info("Config restored: helos_home=%s", cfg.helos_home)

    # --- Memory tiers ---
    mem = data.get("memory", {})
    counts: dict[str, int] = {}
    for tier_name, store_obj in [("working", working), ("short", short_term)]:
        entries = mem.get(tier_name, [])
        if entries:
            n = store_obj.load_entries(entries)
            counts[tier_name] = n

    ltm = LongTermMemory(cfg)
    rtm = ReflectiveMemory(cfg)
    for tier_name, tier_entries in [
        ("long", mem.get("long", [])),
        ("reflective", mem.get("reflective", [])),
    ]:
        if tier_entries:
            n = (ltm if tier_name == "long" else rtm).load_entries(tier_entries)
            counts[tier_name] = n

    if counts:
        logger.info("Memory restored: %s", counts)

    # --- Knowledge graph ---
    kg = data.get("knowledge_graph", {})
    kg_nodes = kg.get("nodes", [])
    if kg_nodes:
        knowledge_graph._graph.clear()
        for node in kg_nodes:
            node_id = node.pop("id")
            knowledge_graph._graph.add_node(node_id, **node)
        for edge in kg.get("edges", []):
            src = edge.pop("source")
            tgt = edge.pop("target")
            knowledge_graph._graph.add_edge(src, tgt, **edge)
        knowledge_graph._save()
        logger.info("Knowledge graph restored: %d nodes, %d edges",
                     len(kg_nodes), len(kg.get("edges", [])))

    # --- Agent registry ---
    agents = data.get("agents", [])
    if agents:
        for a in agents:
            registry.register(AgentProfile(
                name=a["name"],
                purpose=a.get("purpose", ""),
                capabilities=a.get("capabilities", []),
            ))
        logger.info("Agent registry restored: %d agents", len(agents))

    # --- Dispatch metadata (aliases only; handlers re-register at import) ---
    disp = data.get("dispatch", {})
    if disp:
        for agent_name, info in disp.items():
            for alias, target in info.get("aliases", {}).items():
                dispatch._aliases[f"{agent_name}.{alias}"] = target
        logger.info("Dispatch aliases restored for %d agents", len(disp))

    # --- Opencode config ---
    if "opencode" in data:
        _set_opencode_config(cfg, data["opencode"])

    # --- Flags ---
    flags = data.get("flags", {})
    if flags.get("debug"):
        cfg.log_level = "DEBUG"
        logging.getLogger().setLevel(logging.DEBUG)
    if "context_enabled" in flags:
        cfg.context_enabled = flags["context_enabled"]
    if "autosave_interval_sec" in flags:
        cfg.autosave_interval_sec = flags["autosave_interval_sec"]

    logger.info("Context loaded from %s (generated %s)",
                path, data.get("generated_at", "?"))
    return data


def _get_opencode_config(cfg) -> dict:
    """Read the current opencode.json config if it exists."""
    try:
        path = cfg.opencode_config_path
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _set_opencode_config(cfg, data: dict) -> None:
    """Write opencode config back to disk (best-effort)."""
    try:
        path = cfg.opencode_config_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception as e:
        logger.warning("Failed to restore opencode config: %s", e)
