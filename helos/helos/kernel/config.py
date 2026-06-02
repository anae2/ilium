from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings


class HelosConfig(BaseSettings):
    model_config = {"env_prefix": "HELOS_", "env_file": ".env", "extra": "ignore"}

    helos_home: Path = Path(os.getcwd())
    architectures_path: Path = helos_home / "architectures"
    agents_path: Path = helos_home / "agents"
    tools_path: Path = helos_home / "tools"
    research_path: Path = helos_home / "research"

    # ═══ Vault Configuration ═══
    # Primary: Helos vault at C:\Ilium\helos\vault (main knowledge source)
    vault_path: Path = helos_home / "vault"
    # Deprecated: Old Obsidian vault at Documents/Obsidian Vault (legacy files)
    obsidian_vault_path: Path = Path.home() / "Documents" / "Obsidian Vault"
    # Both vaults are indexed into ChromaDB and searchable from Hermes
    vault_sync_paths: list[Path] = [vault_path, obsidian_vault_path]

    # Opencode integration
    opencode_config_path: Path = helos_home / "opencode.json"
    opencode_enabled: bool = True

    memory_vector_dim: int = 1536
    memory_long_term_collection: str = "helos_long_term"
    memory_reflective_collection: str = "helos_reflective"
    memory_obsidian_collection: str = "helos_obsidian_index"

    log_level: str = "INFO"

    hermes_provider: str = "anthropic"
    hermes_model: str = ""

    # Context persistence
    context_file: Path = helos_home / "helos_context.json"
    autosave_interval_sec: int = 300  # 5 minutes
    context_enabled: bool = True

    def to_dict(self) -> dict:
        """Serialize config to a plain dict for context persistence."""
        return {
            "helos_home": str(self.helos_home),
            "vault_path": str(self.vault_path),
            "obsidian_vault_path": str(self.obsidian_vault_path),
            "agents_path": str(self.agents_path),
            "architectures_path": str(self.architectures_path),
            "tools_path": str(self.tools_path),
            "research_path": str(self.research_path),
            "opencode_config_path": str(self.opencode_config_path),
            "context_file": str(self.context_file),
            "autosave_interval_sec": self.autosave_interval_sec,
            "context_enabled": self.context_enabled,
            "log_level": self.log_level,
            "hermes_provider": self.hermes_provider,
            "hermes_model": self.hermes_model,
        }

    def load_from_dict(self, d: dict) -> None:
        """Restore config from a serialized dict."""
        for key in ("helos_home", "vault_path", "obsidian_vault_path",
                     "agents_path", "architectures_path", "tools_path",
                     "research_path", "opencode_config_path", "context_file"):
            if key in d:
                setattr(self, key, Path(d[key]))
        for key in ("autosave_interval_sec", "context_enabled", "log_level",
                     "hermes_provider", "hermes_model"):
            if key in d:
                setattr(self, key, d[key])

    def ensure_dirs(self):
        for p in [self.vault_path, self.architectures_path, self.agents_path,
                  self.tools_path, self.research_path]:
            p.mkdir(parents=True, exist_ok=True)


config = HelosConfig()
