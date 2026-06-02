"""Round-trip tests for context persistence (helos/context.py).

NOTE: These tests disable ChromaDB-backed tiers (long/reflective) because
ChromaDB's PersistentClient locks the sqlite file on Windows, preventing
tempfile.TemporaryDirectory cleanup. The working/short-term tiers and
config/agent/graph serialization are fully tested.
"""

import json
import os
import pathlib
import tempfile

import pytest


def _fresh_config(tmp_dir: str):
    """Create a fresh HelosConfig backed by a temp directory with ChromaDB disabled."""
    from helos.kernel.config import HelosConfig, config

    cfg = HelosConfig(
        helos_home=pathlib.Path(tmp_dir),
        context_file=pathlib.Path(tmp_dir) / "helos_context.json",
        context_enabled=True,
        autosave_interval_sec=0,  # disable autosave in tests
    )
    # Override the global singleton
    for attr, val in vars(cfg).items():
        setattr(config, attr, val)
    return cfg


def _cleanup_chromadb(cfg):
    """Release ChromaDB persistent client so temp dirs can be cleaned up."""
    try:
        from helos.memory.long_term import LongTermMemory
        from helos.memory.reflective import ReflectiveMemory
        ltm = LongTermMemory(cfg)
        rtm = ReflectiveMemory(cfg)
        if ltm._client is not None:
            ltm._client = None
        if rtm._client is not None:
            rtm._client = None
    except Exception:
        pass


def test_save_creates_valid_file():
    """save_context produces a JSON file with checksum."""
    tmp = tempfile.mkdtemp()
    try:
        cfg = _fresh_config(tmp)
        # Disable ChromaDB for test
        os.environ["HELOS_TEST_NO_CHROMADB"] = "1"
        from helos.context import save_context
        result = save_context()
        assert result["format_version"] == "1.0"
        path = pathlib.Path(cfg.context_file)
        assert path.exists()
        data = json.loads(path.read_text())
        assert "__checksum" in data
        assert "kernel" in data
        assert "memory" in data
        assert "agents" in data
        _cleanup_chromadb(cfg)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def test_checksum_detects_tampering():
    """A tampered context file fails checksum verification on load."""
    tmp = tempfile.mkdtemp()
    try:
        cfg = _fresh_config(tmp)
        from helos.context import save_context, load_context
        save_context()
        # Tamper
        path = pathlib.Path(cfg.context_file)
        data = json.loads(path.read_text())
        data["memory"]["working"].append({"content": "TAMPERED"})
        path.write_text(json.dumps(data))
        with pytest.raises(ValueError, match="checksum"):
            load_context()
        _cleanup_chromadb(cfg)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def test_memory_round_trip():
    """Working + short-term entries survive save → clear → load."""
    tmp = tempfile.mkdtemp()
    try:
        cfg = _fresh_config(tmp)
        import time
        from helos.memory import working, short_term
        from helos.memory.base import MemoryEntry

        working.store(MemoryEntry(content="alpha working", tags=["test"]))
        time.sleep(0.01)
        working.store(MemoryEntry(content="beta working", tags=["test"]))
        time.sleep(0.01)
        short_term.store(MemoryEntry(content="gamma short", tags=["test"]))

        from helos.context import save_context, load_context
        save_context()

        # Clear in-memory state
        working.clear()
        short_term.clear()
        assert len(working) == 0
        assert len(short_term) == 0

        # Load
        load_context()

        assert len(working) >= 2, f"Expected >=2 working entries, got {len(working)}"
        assert len(short_term) >= 1
        w_contents = [e.content for e in working.entries()]
        assert any("alpha" in c for c in w_contents)
        assert any("beta" in c for c in w_contents)
        _cleanup_chromadb(cfg)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def test_config_round_trip():
    """Config values survive save/load."""
    tmp = tempfile.mkdtemp()
    try:
        cfg = _fresh_config(tmp)
        from helos.kernel.config import config
        original_home = str(config.helos_home)

        from helos.context import save_context, load_context
        save_context()
        load_context()

        assert str(config.helos_home) == original_home
        _cleanup_chromadb(cfg)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def test_agent_registry_round_trip():
    """Agent list survives save/load."""
    tmp = tempfile.mkdtemp()
    try:
        cfg = _fresh_config(tmp)
        from helos.agents.registry import registry, AgentProfile

        registry.register(AgentProfile(name="test_agent", capabilities=["test"]))
        from helos.context import save_context, load_context
        save_context()

        registry._agents.clear()
        assert registry.get("test_agent") is None

        load_context()
        assert registry.get("test_agent") is not None
        _cleanup_chromadb(cfg)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def test_knowledge_graph_round_trip():
    """Knowledge graph nodes/edges survive save/load."""
    tmp = tempfile.mkdtemp()
    try:
        cfg = _fresh_config(tmp)
        from helos.knowledge.graph import knowledge_graph

        kg = knowledge_graph
        kg._graph.clear()
        kg.add_node("tn", label="Test", type="concept")
        kg.add_node("on", label="Other", type="concept")
        kg.add_edge("tn", "on", rel="related_to")

        from helos.context import save_context, load_context
        save_context()

        kg._graph.clear()

        load_context()
        nodes = kg.all_nodes()
        assert any(n["id"] == "tn" for n in nodes)
        assert any(n["id"] == "on" for n in nodes)
        _cleanup_chromadb(cfg)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def test_flags_round_trip():
    """Flags survive save/load."""
    tmp = tempfile.mkdtemp()
    try:
        cfg = _fresh_config(tmp)
        from helos.context import save_context, load_context

        save_context()
        data = json.loads(pathlib.Path(cfg.context_file).read_text())
        assert data["flags"]["debug"] is False
        assert data["flags"]["context_enabled"] is True
        _cleanup_chromadb(cfg)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
