from __future__ import annotations

import logging
import subprocess
from typing import Any

logger = logging.getLogger("helos.ui")


class HermesBridge:
    def oneshot(self, prompt: str, model: str | None = None) -> str:
        cmd = ["hermes", "-z", prompt]
        if model:
            cmd.extend(["-m", model])
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            return result.stdout.strip() or result.stderr.strip()
        except Exception as e:
            logger.warning("Hermes oneshot failed: %s", e)
            return ""

    def session_exists(self, session_id: str) -> bool:
        try:
            result = subprocess.run(
                ["hermes", "sessions", "list"],
                capture_output=True, text=True, timeout=30,
            )
            return session_id in result.stdout
        except Exception:
            return False
