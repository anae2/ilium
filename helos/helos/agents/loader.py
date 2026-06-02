"""Agent loader for Helos manifests.

This module provides functionality to load agent definitions from YAML/JSON files,
register them with the agent registry, seed memory, and configure personas.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List

import yaml

from helos.agents.registry import AgentProfile, registry
from helos.memory.base import MemoryEntry
from helos.memory.long_term import LongTermMemory
from helos.memory.reflective import ReflectiveMemory
from helos.memory import working as working_mem, short_term as short_mem
from helos.kernel.config import config
from helos.persona import engine as persona_engine


def load_agent_manifest(
    file_path: str | Path,
    register: bool = True,
    seed_memory: bool = True,
) -> Dict[str, Any]:
    """Load an agent from a manifest file.

    Args:
        file_path: Path to the YAML or JSON manifest.
        register: If True, register the agent with the AgentRegistry.
        seed_memory: If True, seed memory tiers as specified in the manifest.

    Returns:
        A dictionary with results: {name, purpose, actions_registered, memory_seeded, errors}
    """
    path = Path(file_path)
    if not path.exists():
        return {"error": f"Manifest file not found: {path}"}

    # Load manifest
    try:
        if path.suffix in (".yaml", ".yml"):
            with open(path, "r", encoding="utf-8") as f:
                manifest = yaml.safe_load(f)
        elif path.suffix == ".json":
            with open(path, "r", encoding="utf-8") as f:
                manifest = json.load(f)
        else:
            return {"error": f"Unsupported file type: {path.suffix}. Use .yaml, .yml, or .json"}
    except Exception as e:
        return {"error": f"Failed to parse manifest: {e}"}

    # Validate required fields
    required = ["name", "purpose", "actions"]
    missing = [field for field in required if field not in manifest]
    if missing:
        return {"error": f"Missing required fields: {', '.join(missing)}"}

    name = manifest["name"]
    purpose = manifest["purpose"]
    description = manifest.get("description", "")
    default_research_depth = manifest.get("default_research_depth", "quick")
    persona_name = manifest.get("persona")
    actions = manifest.get("actions", [])
    memory_seed = manifest.get("memory_seed", [])
    auto_register = manifest.get("auto_register", True)

    errors: List[str] = []
    actions_registered: List[str] = []
    memory_seeded: List[str] = []

    # Validate each action
    for idx, act in enumerate(actions):
        if not isinstance(act, dict):
            errors.append(f"Action {idx} is not a dictionary")
            continue
        act_name = act.get("name")
        if not act_name:
            errors.append(f"Action {idx} missing 'name'")
            continue
        actions_registered.append(act_name)

    # Register agent if requested
    if register or auto_register:
        try:
            # Build capabilities list from action names
            capabilities = [act.get("name") for act in actions if isinstance(act, dict) and act.get("name")]

            # Build metadata dict
            metadata = {
                "description": description,
                "default_research_depth": default_research_depth,
                "persona": persona_name,
                "actions": actions,
            }
            # Include any other top-level fields from manifest that are not used above
            for key, value in manifest.items():
                if key not in [
                    "name",
                    "purpose",
                    "actions",
                    "description",
                    "default_research_depth",
                    "persona",
                    "memory_seed",
                    "auto_register",
                ]:
                    metadata[key] = value

            # Create AgentProfile and register with the singleton registry
            agent_profile = AgentProfile(
                name=name,
                purpose=purpose,
                capabilities=capabilities,
                constraints=[],  # We don't have constraints in manifest
                metadata=metadata,
            )
            registry.register(agent_profile)

            # Write to agents directory for persistence
            agents_dir = config.agents_path
            agents_dir.mkdir(parents=True, exist_ok=True)
            agent_file = agents_dir / f"{name}.agent.yaml"
            agent_data = {
                "name": agent_profile.name,
                "purpose": agent_profile.purpose,
                "capabilities": agent_profile.capabilities,
                "constraints": agent_profile.constraints,
                "metadata": agent_profile.metadata,
            }
            with open(agent_file, "w", encoding="utf-8") as f:
                yaml.dump(agent_data, f)

        except Exception as e:
            errors.append(f"Failed to register agent: {e}")

    # Seed memory
    if seed_memory:
        try:
            from helos.memory.base import MemoryEntry
            long_mem = LongTermMemory(config)
            ref_mem = ReflectiveMemory(config)
            for seed in memory_seed:
                if not isinstance(seed, dict):
                    errors.append(f"Memory seed entry is not a dictionary: {seed}")
                    continue
                tier = seed.get("tier", "long").lower()
                content = seed.get("content", "")
                tags = seed.get("tags", [])
                entry = MemoryEntry(
                    content=content,
                    tier=tier,
                    tags=tags,
                    metadata={},
                )
                if tier == "long":
                    long_mem.store(entry)
                elif tier == "reflective":
                    ref_mem.store(entry)
                elif tier == "short":
                    short_mem.store(entry)
                elif tier == "working":
                    working_mem.store(entry)
                else:
                    errors.append(f"Unknown memory tier: {tier}")
                memory_seeded.append(f"{tier}: {content[:50]}...")
        except Exception as e:
            errors.append(f"Failed to seed memory: {e}")

    # Configure persona if specified (optional, for future use)
    if persona_name:
        try:
            # We could check if the persona exists here, but for now we just note it.
            # The agent can don the persona later via the persona bridge.
            pass
        except Exception as e:
            errors.append(f"Failed to configure persona: {e}")

    return {
        "name": name,
        "purpose": purpose,
        "actions_registered": actions_registered,
        "memory_seeded": memory_seeded,
        "errors": errors,
    }