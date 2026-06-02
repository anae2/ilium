from __future__ import annotations

import logging
from datetime import datetime, timezone

logger = logging.getLogger("helos.esoteric")


class AstrologyEngine:
    def __init__(self):
        self._available = False
        try:
            from skyfield.api import load
            self._ts = load.timescale()
            self._eph = load("de421.bsp")
            self._available = True
        except Exception as e:
            logger.warning("Astrology engine unavailable: %s", e)

    def now(self) -> dict:
        if not self._available:
            return {"status": "unavailable"}
        t = self._ts.now()
        sun = self._eph["sun"]
        earth = self._eph["earth"]
        astrometric = earth.at(t).observe(sun)
        ra, dec, _ = astrometric.radec()
        return {
            "status": "available",
            "julian_date": float(t.tt),
            "sun_ra": str(ra),
            "sun_dec": str(dec),
        }

    def for_date(self, iso_date: str) -> dict:
        if not self._available:
            return {"status": "unavailable"}
        try:
            from datetime import date
            parts = iso_date.split("T")[0].split("-")
            y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
            t = self._ts.utc(y, m, d)
            sun = self._eph["sun"]
            earth = self._eph["earth"]
            astrometric = earth.at(t).observe(sun)
            ra, dec, _ = astrometric.radec()
            return {"date": iso_date, "julian_date": float(t.tt), "sun_ra": str(ra), "sun_dec": str(dec)}
        except Exception as e:
            return {"status": "error", "message": str(e)}
