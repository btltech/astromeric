"""
Where the person is now, as opposed to where they were born.

The birth chart always uses the birth place. Anything about "today" (which day
it is, sunrise, planetary hours, power hours) belongs to where the person is.
The apps send the device's timezone as `current_timezone`; when it differs from
the birth timezone we use the principal city of that zone from the IANA
timezone database for sunrise. Without it, the birth place is used, as before.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from zoneinfo import ZoneInfo

_ZONE_FILE = Path(__file__).resolve().parent.parent / "data" / "zone_coordinates.json"


@lru_cache(maxsize=1)
def _zone_coordinates() -> Dict[str, Tuple[float, float]]:
    try:
        data = json.loads(_ZONE_FILE.read_text())
        return {name: (lat, lon) for name, (lat, lon) in data["zones"].items()}
    except Exception:
        return {}


def valid_timezone(name: Optional[str]) -> Optional[str]:
    """The name if it is a real IANA timezone, else None."""
    if not name or not isinstance(name, str):
        return None
    name = name.strip()
    if not name:
        return None
    try:
        ZoneInfo(name)
    except Exception:
        return None
    return name


def zone_city(name: str) -> Optional[Tuple[float, float]]:
    """Latitude and longitude of the zone's principal city, if known."""
    return _zone_coordinates().get(name)


def _get(profile: Any, key: str) -> Any:
    if isinstance(profile, dict):
        return profile.get(key)
    return getattr(profile, key, None)


def current_place(profile: Any) -> Dict[str, Any]:
    """Latitude, longitude and timezone to use for anything about today."""
    birth = {
        "latitude": _get(profile, "latitude"),
        "longitude": _get(profile, "longitude"),
        "timezone": _get(profile, "timezone") or "UTC",
    }
    here = valid_timezone(_get(profile, "current_timezone"))
    if not here or here == birth["timezone"]:
        return birth
    city = zone_city(here)
    if city is None:
        # A real zone we have no city for: keep the clock right at least.
        return {**birth, "timezone": here}
    return {"latitude": city[0], "longitude": city[1], "timezone": here}


def local_now(profile: Any, now_utc: Optional[datetime] = None) -> datetime:
    """The clock where the person is right now (their birth zone if unknown).

    Personal year, month and day turn over at the person's own midnight, so
    anything about "today" has to start from this and never from UTC.
    """
    moment = now_utc or datetime.now(timezone.utc)
    try:
        return moment.astimezone(ZoneInfo(current_place(profile)["timezone"]))
    except Exception:
        return moment
