from __future__ import annotations


class DaoistCultivation:
    ELEMENTS = ["wood", "fire", "earth", "metal", "water"]

    def cycle_phase(self) -> dict:
        return {"current_element": "wood", "phase": "growing"}
