from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.ui")


class ObsidianUIBridge:
    def __init__(self, vault_path: Path | None = None):
        from helos.kernel.config import config
        self.vault_path = vault_path or config.vault_path
        self._rest_available = False
        self._watch_available = False

    def write(self, path: str, content: str) -> Path:
        full = self.vault_path / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content, encoding="utf-8")
        return full

    def read(self, path: str) -> str | None:
        full = self.vault_path / path
        return full.read_text(encoding="utf-8") if full.exists() else None

    def list_templates(self) -> list[Path]:
        tpl_dir = self.vault_path / "Templates"
        return sorted(tpl_dir.glob("*.md")) if tpl_dir.is_dir() else []
