from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Callable

logger = logging.getLogger("helos.lifecycle")


@dataclass
class LifecycleManager:
    _on_start: list[Callable] = field(default_factory=list)
    _on_stop: list[Callable] = field(default_factory=list)

    def on_start(self, fn: Callable):
        self._on_start.append(fn)
        return fn

    def on_stop(self, fn: Callable):
        self._on_stop.append(fn)
        return fn

    def start(self):
        for fn in self._on_start:
            try:
                fn()
            except Exception as e:
                logger.warning("Lifecycle start hook failed: %s", e)

    def stop(self):
        for fn in reversed(self._on_stop):
            try:
                fn()
            except Exception as e:
                logger.warning("Lifecycle stop hook failed: %s", e)


lifecycle = LifecycleManager()
