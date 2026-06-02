from __future__ import annotations


class ElementSystem:
    WESTERN = ["fire", "water", "air", "earth"]
    EASTERN = ["wood", "fire", "earth", "metal", "water"]

    def correspondences(self) -> dict:
        return {
            "western": {e: {} for e in self.WESTERN},
            "eastern": {e: {} for e in self.EASTERN},
        }
