from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

logger = logging.getLogger("helos.scheduler")


class Priority(Enum):
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    CRITICAL = 3


@dataclass
class Task:
    name: str
    handler: Callable
    priority: Priority = Priority.MEDIUM
    metadata: dict[str, Any] = field(default_factory=dict)


class Scheduler:
    def __init__(self):
        self._tasks: list[Task] = []
        self._running = False

    def add(self, task: Task):
        self._tasks.append(task)
        self._tasks.sort(key=lambda t: t.priority.value, reverse=True)

    def start(self):
        self._running = True
        logger.info("Scheduler started (%d tasks)", len(self._tasks))

    def stop(self):
        self._running = False
        logger.info("Scheduler stopped")

    def dispatch(self, task_name: str, **kwargs) -> Any:
        for task in self._tasks:
            if task.name == task_name:
                return task.handler(**kwargs)
        logger.warning("No task found: %s", task_name)
        return None


scheduler = Scheduler()
