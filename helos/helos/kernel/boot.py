from __future__ import annotations

import atexit
import logging
import os
import sys
import threading
import time
from pathlib import Path

from helos.kernel.config import HelosConfig, config


def boot(cfg: HelosConfig | None = None, load_context_path: str | None = None) -> dict:
    cfg = cfg or config
    cfg.ensure_dirs()

    logging.basicConfig(
        level=getattr(logging, cfg.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger = logging.getLogger("helos.boot")
    logger.info("Helos kernel booting...")

    status = {
        "version": _get_version(),
        "helos_home": str(cfg.helos_home),
        "vault": str(cfg.vault_path),
        "memory_backend": "chromadb",
        "agents_loaded": [],
        "status": "booting",
    }

    _validate_environment(cfg, logger)
    _init_memory(cfg, logger)

    # --- Context restore (before agents, so agents can see restored memory) ---
    if cfg.context_enabled:
        ctx_path = load_context_path or (str(cfg.context_file) if cfg.context_file.exists() else None)
        if ctx_path:
            try:
                from helos.context import load_context
                load_context(ctx_path)
                logger.info("Context restored from %s", ctx_path)
                status["context_loaded"] = ctx_path
            except Exception as e:
                logger.warning("Failed to load context from %s: %s", ctx_path, e)

    agents = _load_agent_registry(cfg, logger)
    status["agents_loaded"] = agents

    # --- Start scheduler ---
    try:
        from helos.core.scheduler import run_scheduler
        import asyncio
        asyncio.create_task(run_scheduler())
        logger.info("Helos scheduler started")
    except Exception as e:
        logger.warning("Failed to start scheduler: %s", e)

    status["status"] = "ready"
    logger.info("Helos kernel ready")

    # --- Start autosave + shutdown hook (using new SQLite store) ---
    if cfg.context_enabled:
        _start_autosave(cfg)
        atexit.register(_shutdown_hook, cfg)
        logger.info("Autosave started (every %ds)", cfg.autosave_interval_sec)

    return status


def _version() -> str:
    try:
        from helos import __version__
        return __version__
    except ImportError:
        return "unknown"


_get_version = _version


def _validate_environment(cfg: HelosConfig, logger: logging.Logger) -> None:
    missing = []
    for d in [cfg.vault_path, cfg.architectures_path]:
        if not d.exists():
            missing.append(str(d))
    if missing:
        logger.warning("Missing directories: %s", ", ".join(missing))

    try:
        import chromadb
        logger.debug("chromadb available: %s", chromadb.__version__)
    except ImportError:
        logger.warning("chromadb not installed — long-term memory unavailable")


def _init_memory(cfg: HelosConfig, logger: logging.Logger) -> None:
    from helos.memory.working import WorkingMemory
    from helos.memory.short_term import ShortTermMemory
    from helos.memory.long_term import LongTermMemory
    from helos.memory.reflective import ReflectiveMemory

    _wm = WorkingMemory()
    _stm = ShortTermMemory()
    _ltm = LongTermMemory(cfg)
    _rm = ReflectiveMemory(cfg)

    logger.info("Memory tiers initialized: working, short, long, reflective")


def _load_agent_registry(cfg: HelosConfig, logger: logging.Logger) -> list[str]:
    from helos.agents.registry import registry as _registry

    _registry.discover(cfg.agents_path)
    names = [a["name"] for a in _registry.list_agents()]
    logger.info("Agent registry loaded: %d agents", len(names))
    return names


# ── Context autosave ───────────────────────────────────────────────────

_autosave_timer: threading.Timer | None = None


def _start_autosave(cfg: HelosConfig) -> None:
    """Start a daemon thread that periodically saves context to SQLite."""
    global _autosave_timer
    if cfg.autosave_interval_sec <= 0:
        return

    def _tick() -> None:
        global _autosave_timer
        try:
            from helos.core.context import save_snapshot
            # Gather current in‑memory context (placeholder – actual data collection logic needed)
            snapshot_data = {"status": "autosave", "timestamp": datetime.utcnow().isoformat()}
            save_snapshot(snapshot_data, operation="autosave")
            logger.debug("Autosave tick completed")
        except Exception as e:
            logger.warning("Autosave tick failed: %s", e)
        # Schedule next tick
        _autosave_timer = threading.Timer(cfg.autosave_interval_sec, _tick)
        _autosave_timer.daemon = True
        _autosave_timer.start()

    _autosave_timer = threading.Timer(cfg.autosave_interval_sec, _tick)
    _autosave_timer.daemon = True
    _autosave_timer.start()


def _shutdown_hook(cfg: HelosConfig) -> None:
    """Called at process exit — save context one final time to SQLite."""
    log = logging.getLogger("helos.boot")
    log.info("Shutdown hook: saving context")
    global _autosave_timer
    if _autosave_timer:
        _autosave_timer.cancel()
        _autosave_timer = None
    try:
        from helos.core.context import save_snapshot
        snapshot_data = {"status": "shutdown", "timestamp": datetime.utcnow().isoformat()}
        save_snapshot(snapshot_data, operation="shutdown")
        log.info("Context saved on shutdown")
    except Exception as e:
        log.warning("Failed to save context on shutdown: %s", e)
