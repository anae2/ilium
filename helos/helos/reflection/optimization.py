from __future__ import annotations

import logging

logger = logging.getLogger("helos.reflection")


class Optimizer:
    def propose(self) -> list[dict]:
        return []

    def apply(self, proposal_id: str) -> bool:
        logger.info("Applied optimization: %s", proposal_id)
        return True
