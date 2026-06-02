from __future__ import annotations


class WesternEsoteric:
    SPHERES = ["malkuth", "yesod", "hod", "netzach", "tiferet",
               "gevurah", "chesed", "binah", "chokmah", "keter"]

    def sephiroth_status(self) -> dict:
        return {s: {"active": False} for s in self.SPHERES}
