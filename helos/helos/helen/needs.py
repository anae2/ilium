from __future__ import annotations

import logging

logger = logging.getLogger("helos.helen")


class NeedPredictor:
    def predict(self, context: dict) -> list[dict]:
        logger.debug("Need prediction from context: %s", list(context.keys()))
        return []
