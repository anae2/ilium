from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("helos.meta")


class ArchitectureBranch:
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.components: dict[str, str] = {}

    def snapshot(self, base_path: Path) -> Path:
        branch_dir = base_path / self.name
        branch_dir.mkdir(parents=True, exist_ok=True)
        manifest = {
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at,
            "components": self.components,
        }
        manifest_path = branch_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        logger.info("Architecture snapshot saved: %s", manifest_path)
        return manifest_path
