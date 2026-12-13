"""
chart_service.py
----------------
Core chart engine using flatlib for accurate astrological calculations.

Requirements satisfied:
- Computes natal and transit charts.
- Uses Swiss Ephemeris files from /app/ephemeris by default (override with EPHEMERIS_PATH env).
- Returns ChartObject as a plain dict with planets, houses, and aspects.

Notes for deployment:
- Place Swiss Ephemeris (*.se1/*.se2 etc.) files in /app/ephemeris on Railway.
- Override the path with EPHEMERIS_PATH env var if you mount elsewhere.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

DEFAULT_EPHEMERIS = "/app/ephemeris"
LOCAL_EPHEMERIS = os.path.join(os.path.dirname(__file__), "ephemeris")
if os.path.isdir(LOCAL_EPHEMERIS):
    DEFAULT_EPHEMERIS = LOCAL_EPHEMERIS

EPHEMERIS_PATH = os.getenv("EPHEMERIS_PATH", DEFAULT_EPHEMERIS)

# Set SE_EPHE_PATH env var BEFORE importing swisseph (it reads this on import)
os.environ["SE_EPHE_PATH"] = EPHEMERIS_PATH

# Set pyswisseph path explicitly (needed for asteroids like Chiron)
HAS_SWISSEPH = False
try:
    import swisseph as swe

    swe.set_ephe_path(EPHEMERIS_PATH)
    HAS_SWISSEPH = True
except ImportError:
    pass

# Try to import flatlib
try:
    from flatlib import const
    from flatlib.chart import Chart
    from flatlib.datetime import Datetime
    from flatlib.ephem import setPath
    from flatlib.geopos import GeoPos

    setPath(EPHEMERIS_PATH)
    HAS_FLATLIB = True
except ImportError:
    HAS_FLATLIB = False


# When STRICT_EPHEMERIS is enabled (recommended in production), the service will
# refuse to serve deterministic *stub* charts and raise instead. This guarantees
# a hashed placeholder chart can never be mistaken for a real astronomical one.
STRICT_EPHEMERIS = os.getenv("STRICT_EPHEMERIS", "").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}

# Expected Swiss Ephemeris data files for accurate planet/moon/asteroid positions.
_EXPECTED_EPHE_FILES = ("sepl_18.se1", "semo_18.se1", "seas_18.se1")


def ephemeris_status() -> Dict:
    """Report the real calculation backend state for health checks / startup logs.

    `degraded` is True whenever charts would fall back to the deterministic stub
    (i.e. flatlib is unavailable), which must never be confused with real output.
    """
    try:
        present = sorted(
            f
            for f in _EXPECTED_EPHE_FILES
            if os.path.isfile(os.path.join(EPHEMERIS_PATH, f))
        )
    except OSError:
        present = []
    missing = [f for f in _EXPECTED_EPHE_FILES if f not in present]
    return {
        "has_flatlib": HAS_FLATLIB,
        "has_swisseph": HAS_SWISSEPH,
        "ephemeris_path": EPHEMERIS_PATH,
        "ephemeris_files_present": present,
        "ephemeris_files_missing": missing,
        "strict_ephemeris": STRICT_EPHEMERIS,
        "degraded": not HAS_FLATLIB,
        "provider": "flatlib" if HAS_FLATLIB else "stub",
    }


def log_ephemeris_status() -> Dict:
    """Log the ephemeris backend state once at startup; return the status dict."""
    status = ephemeris_status()
    if status["degraded"]:
        logger.error(
            "EPHEMERIS DEGRADED: flatlib unavailable - charts will use the "
            "deterministic STUB (not real astronomy). Status: %s",
            status,
        )
    else:
        if status["ephemeris_files_missing"]:
            logger.warning(
                "Ephemeris ready but some data files are missing %s at %s; "
                "asteroid/extended-body accuracy may be reduced.",
                status["ephemeris_files_missing"],
                EPHEMERIS_PATH,
            )
        logger.info("Ephemeris ready (provider=flatlib, path=%s)", EPHEMERIS_PATH)
    return status


PLANETS = [
    "Sun",
    "Moon",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Uranus",
    "Neptune",
    "Pluto",
]

ZODIAC_SIGNS = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]

ASPECT_ANGLES = {
    "conjunction": 0,
    "sextile": 60,
    "square": 90,
    "trine": 120,
    "opposition": 180,
    # Minor aspects
    "semi_sextile": 30,
    "semi_square": 45,
    "sesquiquadrate": 135,
    "quincunx": 150,
}

# Orbs for a birth chart, close to Astro.com's and TimePassages' defaults.
# Aspects to the Sun or Moon get LUMINARY_ORB_BONUS more (see aspect_max_orb).
ASPECT_ORBS = {
    "conjunction": 8.0,
    "sextile": 5.0,
    "square": 7.0,
    "trine": 7.0,
    "opposition": 8.0,
    # Minor aspects use tighter orbs
    "semi_sextile": 2.0,
    "semi_square": 2.0,
    "sesquiquadrate": 2.0,
    "quincunx": 3.0,
}

LUMINARY_ORB_BONUS = {
    "conjunction": 2.0,
    "opposition": 2.0,
    "square": 1.0,
    "trine": 1.0,
    "sextile": 1.0,
}
_LUMINARIES = {"Sun", "Moon"}


def _base_name(name: str) -> str:
    return name.replace(" (d)", "")


def aspect_max_orb(aspect_type: str, body_a: str = "", body_b: str = "") -> float:
    """Widest orb allowed for this aspect between these two bodies."""
    orb = ASPECT_ORBS.get(aspect_type, 6.0)
    if {_base_name(body_a), _base_name(body_b)} & _LUMINARIES:
        orb += LUMINARY_ORB_BONUS.get(aspect_type, 0.0)
    return orb


# Luminaries and personal planets score higher; outer planets lower
_PLANET_WEIGHT = {
    "Sun": 1.4,
    "Moon": 1.4,
    "Mercury": 1.1,
    "Venus": 1.1,
    "Mars": 1.1,
    "Jupiter": 1.0,
    "Saturn": 1.0,
    "Uranus": 0.9,
    "Neptune": 0.9,
    "Pluto": 0.9,
    "Ascendant": 1.3,
    "Midheaven": 1.2,
}

# Traditional + modern planetary dignities.
# domicile = ruling sign (strongest); exaltation = elevated sign (strong)
# detriment = opposite domicile (weakened); fall = opposite exaltation (weakened)
DIGNITIES: Dict[tuple, str] = {
    # Domicile
    ("Sun", "Leo"): "domicile",
    ("Moon", "Cancer"): "domicile",
    ("Mercury", "Gemini"): "domicile",
    ("Mercury", "Virgo"): "domicile",
    ("Venus", "Taurus"): "domicile",
    ("Venus", "Libra"): "domicile",
    ("Mars", "Aries"): "domicile",
    ("Mars", "Scorpio"): "domicile",
    ("Jupiter", "Sagittarius"): "domicile",
    ("Jupiter", "Pisces"): "domicile",
    ("Saturn", "Capricorn"): "domicile",
    ("Saturn", "Aquarius"): "domicile",
    ("Uranus", "Aquarius"): "domicile",
    ("Neptune", "Pisces"): "domicile",
    ("Pluto", "Scorpio"): "domicile",
    # Exaltation
    ("Sun", "Aries"): "exaltation",
    ("Moon", "Taurus"): "exaltation",
    ("Venus", "Pisces"): "exaltation",
    ("Mars", "Capricorn"): "exaltation",
    ("Jupiter", "Cancer"): "exaltation",
    ("Saturn", "Libra"): "exaltation",
    # Detriment (opposite domicile)
    ("Sun", "Aquarius"): "detriment",
    ("Moon", "Capricorn"): "detriment",
    ("Mercury", "Sagittarius"): "detriment",
    ("Venus", "Aries"): "detriment",
    ("Venus", "Scorpio"): "detriment",
    ("Mars", "Taurus"): "detriment",
    ("Mars", "Libra"): "detriment",
    ("Jupiter", "Gemini"): "detriment",
    ("Jupiter", "Virgo"): "detriment",
    ("Saturn", "Cancer"): "detriment",
    ("Saturn", "Leo"): "detriment",
    # Fall (opposite exaltation)
    ("Sun", "Libra"): "fall",
    ("Moon", "Scorpio"): "fall",
    ("Mercury", "Pisces"): "fall",
    ("Venus", "Virgo"): "fall",
    ("Mars", "Cancer"): "fall",
    ("Jupiter", "Capricorn"): "fall",
    ("Saturn", "Aries"): "fall",
}

# Dignity weight multipliers used by the rule engine
DIGNITY_WEIGHTS: Dict[str, float] = {
    "domicile": 1.3,
    "exaltation": 1.2,
    "detriment": 0.8,
    "fall": 0.8,
}

# Points (sensitive points & asteroids) extracted alongside planets
CHART_POINTS = ["North Node", "South Node", "Chiron"]

# Major asteroids via pyswisseph SE body numbers (SE_AST_OFFSET=10000 + catalog number)
ASTEROID_POINTS = {
    "Ceres": 10001,
    "Pallas": 10002,
    "Juno": 10003,
    "Vesta": 10004,
}

HOUSE_SYSTEM_MAP = {
    "placidus": "HOUSES_PLACIDUS",
    "whole": "HOUSES_WHOLE_SIGN",
    "equal": "HOUSES_EQUAL",
    "koch": "HOUSES_KOCH",
    "campanus": "HOUSES_CAMPANUS",
    "topocentric": "HOUSES_TOPOCENTRIC",
    "regiomontanus": "HOUSES_REGIOMONTANUS",
    "porphyry": "HOUSES_PORPHYRIUS",
}


# ---------- Public API ----------


def build_natal_chart(profile: Dict) -> Dict:
    """Compute a natal chart for a profile."""
    has_time = bool(profile.get("time_of_birth"))
    has_location = (
        profile.get("latitude") is not None and profile.get("longitude") is not None
    )
    # If time_confidence not supplied, infer: provided time = exact, missing = unknown
    time_confidence = profile.get("time_confidence") or (
        "exact" if has_time else "unknown"
    )
    birth_time_assumed = not has_time or time_confidence in ("approximate", "unknown")

    # Fill in defaults so _validate_profile doesn't raise
    profile_copy = dict(profile)
    if not has_location:
        profile_copy.setdefault("latitude", 0.0)
        profile_copy.setdefault("longitude", 0.0)
    profile_copy.setdefault("timezone", "UTC")

    _validate_profile(profile_copy)
    dt = _parse_datetime(
        profile_copy["date_of_birth"],
        profile_copy.get("time_of_birth"),
        profile_copy.get("timezone", "UTC"),
    )
    chart = _build_chart(dt, profile_copy, chart_type="natal")
    # Determine data quality tier
    if not has_location:
        data_quality = "date_only"
    elif birth_time_assumed:
        data_quality = "date_and_place"
    else:
        data_quality = "full"
    # Annotate with data quality flags
    chart["metadata"]["birth_time_assumed"] = birth_time_assumed
    chart["metadata"]["time_confidence"] = time_confidence
    chart["metadata"]["data_quality"] = data_quality
    if birth_time_assumed:
        chart["metadata"]["assumed_time_of_birth"] = "12:00"
    if not has_location:
        chart["metadata"]["location_assumed"] = True
    # Check moon sign ambiguity (Moon changes sign on birth date)
    chart["metadata"]["moon_sign_uncertain"] = _moon_changes_sign_on_date(profile_copy)
    return chart


def build_progressed_chart(profile: Dict, target_date: Optional[str] = None) -> Dict:
    """
    Secondary progression chart: 1 day after birth = 1 year of life.

    For a person aged N years (fractions included), the progressed chart is cast
    for the birth moment + N days, at the birth location.
    """

    dob = datetime.fromisoformat(profile["date_of_birth"]).date()
    ref_date = (
        datetime.fromisoformat(target_date).date()
        if target_date
        else datetime.now().date()
    )
    # Day-for-a-year: the progressed moment is the birth moment plus one day per
    # year of age, fractions included. Whole years only would hold the chart
    # still between birthdays and leave the progressed Moon (about a degree a
    # month) up to 13 degrees behind. Julian years (365.25 days) keep leap years
    # from adding drift.
    age_years = (ref_date - dob).days / 365.25
    birth_dt = _parse_datetime(
        profile["date_of_birth"],
        profile.get("time_of_birth"),
        profile.get("timezone", "UTC"),
    )
    dt = birth_dt + timedelta(days=age_years)
    progressed_date = dt.date()

    profile_copy = dict(profile)
    profile_copy["date_of_birth"] = progressed_date.isoformat()
    profile_copy["time_of_birth"] = dt.strftime("%H:%M")

    chart = _build_chart(dt, profile_copy, chart_type="progressed")
    chart["metadata"]["progressed_date"] = progressed_date.isoformat()
    chart["metadata"]["natal_date"] = profile["date_of_birth"]
    chart["metadata"]["reference_date"] = ref_date.isoformat()
    # The iOS Progressions screen requires target_date; without it the whole
    # response fails to decode.
    chart["metadata"]["target_date"] = ref_date.isoformat()
    chart["metadata"]["age_years"] = round(age_years, 2)
    return chart


def build_transit_chart(profile: Dict, target_date: datetime) -> Dict:
    """Compute a transit chart for a given target date/time at profile location."""
    _validate_profile(profile)
    tz = _tzinfo_from_name(profile.get("timezone", "UTC"))
    if target_date.tzinfo is None:
        dt_local = target_date.replace(tzinfo=tz)
    else:
        dt_local = target_date.astimezone(tz)

    time_str = dt_local.strftime("%H:%M")
    date_str = dt_local.strftime("%Y-%m-%d")
    profile_copy = dict(profile)
    profile_copy["date_of_birth"] = date_str
    profile_copy["time_of_birth"] = time_str
    return _build_chart(dt_local, profile_copy, chart_type="transit")


def build_solar_arc_chart(profile: Dict, target_date: Optional[str] = None) -> Dict:
    """
    Solar arc directions: every natal planet advanced by the arc the progressed Sun
    has moved from its natal position (~1\u00b0 per year, computed precisely).

    Returns directed planet positions + cross-aspects (directed vs natal).
    """
    dob = datetime.fromisoformat(profile["date_of_birth"]).date()
    ref_date = (
        datetime.fromisoformat(target_date).date()
        if target_date
        else datetime.now().date()
    )
    age_years = (ref_date - dob).days / 365.25

    natal = build_natal_chart(profile)
    natal_sun = next((p for p in natal["planets"] if p["name"] == "Sun"), None)
    if not natal_sun:
        raise ValueError("Could not compute natal Sun position")
    natal_sun_lon = natal_sun["absolute_degree"]

    # Day-for-a-year: the progressed moment is the birth moment plus one day per
    # year of age. Keep the fractional day (adding it to a `date` would truncate
    # it and make the arc advance only once per year).
    birth_dt = _parse_datetime(
        profile["date_of_birth"],
        profile.get("time_of_birth"),
        profile.get("timezone", "UTC"),
    )
    prog_dt = birth_dt + timedelta(days=age_years)
    prog_profile = dict(profile)
    prog_profile["date_of_birth"] = prog_dt.strftime("%Y-%m-%d")
    prog_profile["time_of_birth"] = prog_dt.strftime("%H:%M")
    prog_chart = _build_chart(prog_dt, prog_profile, chart_type="progressed")
    prog_sun = next((p for p in prog_chart["planets"] if p["name"] == "Sun"), None)
    prog_sun_lon = (
        prog_sun["absolute_degree"] if prog_sun else (natal_sun_lon + age_years) % 360
    )
    solar_arc = (prog_sun_lon - natal_sun_lon) % 360

    def _direct(lon: float) -> float:
        return round((lon + solar_arc) % 360, 4)

    natal_cusps = [
        ZODIAC_SIGNS.index(h["sign"]) * 30 + float(h.get("degree") or 0.0)
        for h in sorted(natal.get("houses", []), key=lambda h: h.get("house", 0))
        if h.get("sign") in ZODIAC_SIGNS
    ]

    def _directed_planet(p: Dict) -> Dict:
        lon = _direct(p["absolute_degree"])
        sign = ZODIAC_SIGNS[int(lon / 30) % 12]
        return {
            **p,
            "absolute_degree": lon,
            "sign": sign,
            "degree": round(lon % 30, 4),
            "natal_degree": p["absolute_degree"],
            # House, dignity and motion must describe the directed position, not
            # the natal one copied from `p`. Directions have no retrograde motion.
            "house": (
                _get_house_for_longitude(lon, natal_cusps)
                if len(natal_cusps) == 12
                else None
            ),
            "dignity": _get_dignity(p["name"], sign),
            "retrograde": False,
        }

    directed_planets = [_directed_planet(p) for p in natal["planets"]]
    directed_points = [
        {
            **p,
            "absolute_degree": _direct(p["absolute_degree"]),
            "sign": ZODIAC_SIGNS[int(_direct(p["absolute_degree"]) / 30) % 12],
            "degree": round(_direct(p["absolute_degree"]) % 30, 4),
        }
        for p in natal.get("points", [])
    ]

    # Cross-aspects only: directed planets vs natal planets. Directed-to-directed
    # pairs are omitted because every body moves by the same arc, so they would
    # just repeat the natal aspects. Tightest contacts first.
    cross_aspects = []
    for d in directed_planets:
        for n in natal["planets"]:
            aspect = _check_aspect_pair(
                {"name": d["name"] + " (d)", "absolute_degree": d["absolute_degree"]},
                {"name": n["name"], "absolute_degree": n["absolute_degree"]},
            )
            if aspect:
                cross_aspects.append(aspect)
    cross_aspects.sort(key=lambda a: a["orb"])

    return {
        "metadata": {
            "chart_type": "solar_arc",
            "natal_date": profile["date_of_birth"],
            "directed_to": ref_date.isoformat(),
            "solar_arc_degrees": round(solar_arc, 4),
            "age_years": round(age_years, 2),
            "provider": prog_chart.get("metadata", {}).get("provider", "flatlib"),
        },
        "planets": directed_planets,
        "points": directed_points,
        "houses": natal.get("houses", []),
        "aspects": cross_aspects,
        "natal_planets": natal["planets"],
        "ascendant": natal.get("ascendant", {}),
        "midheaven": natal.get("midheaven", {}),
    }


def build_relocation_chart(
    profile: Dict,
    new_latitude: float,
    new_longitude: float,
    new_timezone: Optional[str] = None,
) -> Dict:
    """
    Relocation chart: same birth moment (UTC-fixed), different geographic coordinates.
    Planets are identical to natal; houses, ASC, and MC recalculate for the new location.
    """
    orig_tz = profile.get("timezone", "UTC")
    dt_orig = _parse_datetime(
        profile["date_of_birth"],
        profile.get("time_of_birth"),
        orig_tz,
    )
    dt_utc = dt_orig.astimezone(timezone.utc)
    reloc_tz = new_timezone or "UTC"
    dt_local = dt_utc.astimezone(_tzinfo_from_name(reloc_tz))

    reloc_profile = {
        **profile,
        "latitude": new_latitude,
        "longitude": new_longitude,
        "timezone": reloc_tz,
        "date_of_birth": dt_local.strftime("%Y-%m-%d"),
        "time_of_birth": dt_local.strftime("%H:%M"),
    }
    chart = _build_chart(dt_local, reloc_profile, chart_type="relocation")
    chart["metadata"]["chart_type"] = "relocation"
    chart["metadata"]["natal_location"] = {
        "lat": profile.get("latitude", 0.0),
        "lon": profile.get("longitude", 0.0),
    }
    chart["metadata"]["relocation_location"] = {
        "lat": new_latitude,
        "lon": new_longitude,
    }
    return chart


def build_lunar_return_chart(
    profile: Dict,
    target_date: Optional[str] = None,
    location_lat: Optional[float] = None,
    location_lon: Optional[float] = None,
    location_tz: Optional[str] = None,
) -> Dict:
    """
    Lunar Return chart: cast for the moment the Moon returns to its natal longitude.
    Uses the next return on or after target_date (defaults to today).
    Location can be overridden for current place of residence.
    """
    natal = build_natal_chart(profile)
    natal_moon = next((p for p in natal["planets"] if p["name"] == "Moon"), None)
    if not natal_moon:
        raise ValueError("Could not compute natal Moon position")
    natal_moon_lon = natal_moon["absolute_degree"]

    # target_date may be a date ("2026-09-22", read as 00:00 UTC) or a full ISO
    # instant with an offset ("2026-09-22T17:30:00-07:00"); search from that instant.
    ref = (
        datetime.fromisoformat(target_date.replace("Z", "+00:00"))
        if target_date
        else datetime.now(tz=timezone.utc)
    )
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    ref = ref.astimezone(timezone.utc)

    if HAS_SWISSEPH:
        return_jd = _find_lunar_return_jd(natal_moon_lon, ref)
        return_utc = _jd_to_utc_datetime(return_jd)
    else:
        # Fallback: estimate using mean Moon motion (27.321-day synodic month)
        days_since_2000 = (
            ref.replace(tzinfo=None) - datetime(2000, 1, 1, 12)
        ).total_seconds() / 86400.0
        mean_moon_lon = (218.3165 + days_since_2000 * (360.0 / 27.321661)) % 360.0
        diff = (natal_moon_lon - mean_moon_lon) % 360.0
        days_to = diff / (360.0 / 27.321661)
        return_utc = ref + timedelta(days=days_to)

    ret_tz = location_tz or profile.get("timezone", "UTC")
    return_local = return_utc.astimezone(_tzinfo_from_name(ret_tz))

    return_profile = {
        **profile,
        "latitude": (
            location_lat if location_lat is not None else profile.get("latitude", 0.0)
        ),
        "longitude": (
            location_lon if location_lon is not None else profile.get("longitude", 0.0)
        ),
        "timezone": ret_tz,
        "date_of_birth": return_local.strftime("%Y-%m-%d"),
        "time_of_birth": return_local.strftime("%H:%M"),
    }
    chart = _build_chart(return_local, return_profile, chart_type="lunar_return")
    chart["metadata"]["chart_type"] = "lunar_return"
    chart["metadata"]["natal_moon"] = {
        "sign": natal_moon["sign"],
        "degree": natal_moon["degree"],
        "absolute_degree": natal_moon_lon,
    }
    chart["metadata"]["return_datetime_utc"] = return_utc.isoformat()
    chart["metadata"]["return_datetime_local"] = return_local.isoformat()
    return chart


def _find_lunar_return_jd(natal_moon_lon: float, start_dt: datetime) -> float:
    """Julian Date of the next lunar return after start_dt via Newton-Raphson iteration."""
    MEAN_MOON_SPEED = 13.176  # degrees per day
    if start_dt.tzinfo:
        start_dt = start_dt.astimezone(timezone.utc)
    dt_naive = start_dt.replace(tzinfo=None)
    jd = swe.julday(
        dt_naive.year,
        dt_naive.month,
        dt_naive.day,
        dt_naive.hour + dt_naive.minute / 60.0 + dt_naive.second / 3600.0,
    )
    res, _ = swe.calc_ut(jd, 1)  # Moon
    diff = (natal_moon_lon - res[0] % 360.0) % 360.0
    est_jd = jd + diff / MEAN_MOON_SPEED
    for _ in range(6):
        res, _ = swe.calc_ut(est_jd, 1)
        delta = (natal_moon_lon - res[0] % 360.0 + 180) % 360 - 180
        est_jd += delta / MEAN_MOON_SPEED
    return est_jd


def _jd_to_utc_datetime(jd: float) -> datetime:
    """Convert a Julian Date to a UTC datetime."""
    jd_int = int(jd + 0.5)
    f = jd + 0.5 - jd_int
    if jd_int >= 2299161:
        alpha = int((jd_int - 1867216.25) / 36524.25)
        A = jd_int + 1 + alpha - alpha // 4
    else:
        A = jd_int
    B = A + 1524
    C = int((B - 122.1) / 365.25)
    D = int(365.25 * C)
    E = int((B - D) / 30.6001)
    day = B - D - int(30.6001 * E)
    month = E - 1 if E < 14 else E - 13
    year = C - 4716 if month > 2 else C - 4715
    frac = f * 24
    hour = int(frac)
    frac = (frac - hour) * 60
    minute = int(frac)
    second = int((frac - minute) * 60)
    return datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc)


# ---------- Internal helpers ----------


def _parse_datetime(date_str: str, time_str: Optional[str], tz: str) -> datetime:
    time_part = time_str or "12:00"
    naive = datetime.fromisoformat(f"{date_str}T{time_part}")
    return naive.replace(tzinfo=_tzinfo_from_name(tz))


def _validate_profile(profile: Dict) -> None:
    lat = profile.get("latitude")
    lon = profile.get("longitude")
    tz = profile.get("timezone")
    errors = []
    if lat is None or lon is None:
        errors.append("latitude/longitude required; geocode before requesting chart")
    if tz is None:
        errors.append("timezone required")
    if errors:
        raise ValueError("; ".join(errors))


def _house_cusp_longitudes(houses: List[Dict]) -> List[float]:
    """Ecliptic longitude of each of the twelve house cusps, first house first."""
    cusps = []
    for i, house in enumerate(houses):
        sign_index = (
            ZODIAC_SIGNS.index(house["sign"]) if house["sign"] in ZODIAC_SIGNS else i
        )
        cusps.append((sign_index * 30 + house.get("degree", 0.0)) % 360)
    return cusps or [i * 30.0 for i in range(12)]


def _get_house_for_longitude(planet_lon: float, house_cusps: List[float]) -> int:
    """Determine which house a planet is in based on its longitude and house cusps."""
    for i in range(12):
        cusp_start = house_cusps[i]
        cusp_end = house_cusps[(i + 1) % 12]
        # Handle wrap-around at 360 degrees
        if cusp_start > cusp_end:
            if planet_lon >= cusp_start or planet_lon < cusp_end:
                return i + 1
        else:
            if cusp_start <= planet_lon < cusp_end:
                return i + 1
    return 1  # Default to house 1


def _build_chart(dt: datetime, profile: Dict, chart_type: str) -> Dict:
    # Fallback: if flatlib isn't installed, return a safe stub chart so the app can still respond.
    if not HAS_FLATLIB:
        if STRICT_EPHEMERIS:
            # Never silently serve a fake chart in strict (production) mode.
            raise RuntimeError(
                "Ephemeris backend unavailable (flatlib not installed) and "
                "STRICT_EPHEMERIS is enabled; refusing to serve a stub chart."
            )
        logger.error(
            "Serving STUB chart (flatlib unavailable) for chart_type=%s - "
            "results are NOT real astronomy. Install flatlib/pyswisseph and "
            "Swiss Ephemeris files to fix.",
            chart_type,
        )
        return _chart_stub(dt, profile, chart_type)

    try:
        return _chart_with_flatlib(dt, profile, chart_type)
    except Exception as e:
        # Placidus and the other time-based house systems have no answer near
        # the poles. The planets are unaffected, so keep them and change only
        # the houses.
        if _is_house_failure(e, profile):
            return _chart_polar_fallback(dt, profile, chart_type)
        if isinstance(e, ValueError):
            raise
        import traceback

        traceback.print_exc()
        raise RuntimeError(f"Chart calculation failed: {str(e)}")


POLAR_HOUSE_SYSTEM = "porphyry"

_FLATLIB_OBJECTS = (
    [
        const.SUN,
        const.MOON,
        const.MERCURY,
        const.VENUS,
        const.MARS,
        const.JUPITER,
        const.SATURN,
        const.URANUS,
        const.NEPTUNE,
        const.PLUTO,
        const.CHIRON,
        const.NORTH_NODE,
        const.SOUTH_NODE,
    ]
    if HAS_FLATLIB
    else []
)


def _is_house_failure(error: Exception, profile: Dict) -> bool:
    """True when the house system, not the planets, is what could not be computed."""
    if (profile.get("house_system") or "Placidus").lower() == POLAR_HOUSE_SYSTEM:
        return False
    message = str(error)
    if "swisseph.houses" in message or "math domain" in message:
        return True
    return (
        isinstance(error, ValueError)
        and "Unsupported house_system" not in message
        and abs(float(profile.get("latitude") or 0)) >= 66
    )


def _chart_with_flatlib(dt: datetime, profile: Dict, chart_type: str) -> Dict:
    """Calculate chart using flatlib."""
    tz = _tzinfo_from_name(profile.get("timezone", "UTC"))
    if dt.tzinfo is None:
        dt_local = dt.replace(tzinfo=tz)
    else:
        dt_local = dt.astimezone(tz)

    date_str = dt_local.strftime("%Y/%m/%d")
    time_str = dt_local.strftime("%H:%M")
    offset = dt_local.strftime("%z")  # +HHMM / -HHMM
    offset_formatted = f"{offset[:3]}:{offset[3:]}" if offset else "+00:00"

    flat_dt = Datetime(date_str, time_str, offset_formatted)

    # Get location
    lat = float(profile.get("latitude") or 0.0)
    lon = float(profile.get("longitude") or 0.0)
    pos = GeoPos(lat, lon)

    # Get house system
    house_sys = _resolve_house_system(profile.get("house_system"))

    # Create chart with all planets
    # Ask only for the bodies used below. flatlib's own Part of Fortune and
    # Syzygy need to know whether the Sun is up, which has no answer during
    # the midnight sun or polar night and stops the whole chart.
    chart = Chart(flat_dt, pos, hsys=house_sys, IDs=_FLATLIB_OBJECTS)

    # Extract planets
    planets = []
    for name in PLANETS:
        try:
            obj = chart.get(getattr(const, name.upper(), name))
            sign = obj.sign
            planets.append(
                {
                    "name": name,
                    "sign": sign,
                    "degree": round(obj.signlon, 4),
                    "absolute_degree": round(obj.lon, 4),
                    "ecliptic_latitude": (
                        round(float(obj.lat), 6) if hasattr(obj, "lat") else 0.0
                    ),
                    "house": int(
                        chart.houses.getObjectHouse(obj).id.replace("House", "")
                    ),
                    "retrograde": obj.movement() == const.RETROGRADE,
                    "speed": round(float(obj.lonspeed), 5),
                    "dignity": _get_dignity(name, sign),
                }
            )
        except Exception:
            planets.append(
                {
                    "name": name,
                    "sign": "Aries",
                    "degree": 0.0,
                    "absolute_degree": 0.0,
                    "ecliptic_latitude": 0.0,
                    "house": 1,
                    "retrograde": False,
                    "dignity": None,
                }
            )

    # Extract sensitive points: North Node, South Node, Chiron
    _POINT_CONST_MAP = {
        "North Node": "NORTH_NODE",
        "South Node": "SOUTH_NODE",
        "Chiron": "CHIRON",
    }
    points = []
    for point_name in CHART_POINTS:
        const_attr = _POINT_CONST_MAP.get(point_name)
        try:
            obj = chart.get(getattr(const, const_attr))
            points.append(
                {
                    "name": point_name,
                    "sign": obj.sign,
                    "degree": round(obj.signlon, 4),
                    "absolute_degree": round(obj.lon, 4),
                    "ecliptic_latitude": (
                        round(float(obj.lat), 6) if hasattr(obj, "lat") else 0.0
                    ),
                    "house": int(
                        chart.houses.getObjectHouse(obj).id.replace("House", "")
                    ),
                    "retrograde": obj.movement() == const.RETROGRADE,
                    "speed": round(float(obj.lonspeed), 5),
                }
            )
        except Exception:
            pass  # Skip silently if a point isn't available in this flatlib build

    # Extract houses
    houses = []
    for i in range(1, 13):
        try:
            house = chart.get(f"House{i}")
            houses.append(
                {
                    "house": i,
                    "sign": house.sign,
                    "degree": round(house.signlon, 4),
                }
            )
        except Exception:
            houses.append(
                {
                    "house": i,
                    "sign": ZODIAC_SIGNS[(i - 1) % 12],
                    "degree": 0.0,
                }
            )

    # One rule for the whole chart: a body belongs to the house whose cusp it
    # has passed (as Astro.com, Co-Star and TimePassages place them). flatlib
    # moves a body into the next house from 5 degrees before the cusp, which
    # disagreed with the points and asteroids placed below.
    # Lunar nodes: the true node, as Astro.com and most apps show by default.
    # flatlib gives the mean node, which can be up to about 1.5 degrees off.
    if HAS_SWISSEPH:
        try:
            _utc = dt_local.astimezone(timezone.utc)
            _node_jd = swe.julday(
                _utc.year,
                _utc.month,
                _utc.day,
                _utc.hour + _utc.minute / 60 + _utc.second / 3600,
            )
            _node, _ = swe.calc_ut(_node_jd, swe.TRUE_NODE)
            for point in points:
                if point["name"] in ("North Node", "South Node"):
                    node_lon = _node[0] % 360
                    if point["name"] == "South Node":
                        node_lon = (node_lon + 180) % 360
                    point["absolute_degree"] = round(node_lon, 4)
                    point["sign"] = ZODIAC_SIGNS[int(node_lon // 30) % 12]
                    point["degree"] = round(node_lon % 30, 4)
                    point["retrograde"] = _node[3] < 0
                    point["speed"] = round(_node[3], 5)
                    point["node_type"] = "true"
        except Exception:
            pass  # keep the mean node

    _h_cusps = _house_cusp_longitudes(houses)
    for body in planets + points:
        body["house"] = _get_house_for_longitude(body["absolute_degree"], _h_cusps)

    # Extract major asteroids via pyswisseph (require .se1 asteroid ephemeris files)
    if HAS_SWISSEPH:
        try:
            # Julian day is counted in UTC, not the local clock time.
            _dt_utc = dt_local.astimezone(timezone.utc)
            _jd = swe.julday(
                _dt_utc.year,
                _dt_utc.month,
                _dt_utc.day,
                _dt_utc.hour + _dt_utc.minute / 60.0 + _dt_utc.second / 3600.0,
            )
            for ast_name, ast_body in ASTEROID_POINTS.items():
                try:
                    _res, _ = swe.calc_ut(_jd, ast_body)
                    _lon = _res[0] % 360.0
                    points.append(
                        {
                            "name": ast_name,
                            "sign": ZODIAC_SIGNS[int(_lon / 30) % 12],
                            "degree": round(_lon % 30, 4),
                            "absolute_degree": round(_lon, 4),
                            "house": _get_house_for_longitude(_lon, _h_cusps),
                            "retrograde": bool(_res[3] < 0) if len(_res) > 3 else False,
                        }
                    )
                except Exception:
                    pass  # Skip if asteroid ephemeris file not present
        except Exception:
            pass  # swisseph JD error; skip all asteroids

    # Get Ascendant and MC
    try:
        asc = chart.get(const.ASC)
        mc = chart.get(const.MC)
        asc_data = {
            "sign": asc.sign,
            "degree": round(asc.signlon, 4),
            "absolute_degree": round(asc.lon, 4),
        }
        mc_data = {
            "sign": mc.sign,
            "degree": round(mc.signlon, 4),
            "absolute_degree": round(mc.lon, 4),
        }
    except Exception:
        asc_data = {"sign": "Aries", "degree": 0.0, "absolute_degree": 0.0}
        mc_data = {"sign": "Capricorn", "degree": 0.0, "absolute_degree": 0.0}

    # Calculate aspects — planets + Chiron/Nodes as full participants + ASC/MC as angle targets
    angle_points = [
        {"name": "Ascendant", "absolute_degree": asc_data.get("absolute_degree", 0.0)},
        {"name": "Midheaven", "absolute_degree": mc_data.get("absolute_degree", 0.0)},
    ]
    _ASPECT_POINT_NAMES = {"Chiron", "North Node", "South Node"}
    aspect_bodies = planets + [
        p for p in points if p.get("name") in _ASPECT_POINT_NAMES
    ]
    aspects = _compute_aspects(aspect_bodies, angles=angle_points)

    # Calculate Part of Fortune (Arabic Lot)
    # Day chart (Sun above horizon): PoF = ASC + Moon - Sun
    # Night chart (Sun below horizon): PoF = ASC + Sun - Moon
    # Sun is above horizon when (sun_lon - asc_lon) % 360 >= 180
    try:
        sun_obj = next((p for p in planets if p["name"] == "Sun"), None)
        moon_obj = next((p for p in planets if p["name"] == "Moon"), None)
        asc_lon = asc_data.get("absolute_degree", 0.0)
        if sun_obj and moon_obj:
            sun_lon = sun_obj["absolute_degree"]
            moon_lon = moon_obj["absolute_degree"]
            is_day = (sun_lon - asc_lon) % 360 >= 180
            pof_lon = (
                (asc_lon + moon_lon - sun_lon) % 360
                if is_day
                else (asc_lon + sun_lon - moon_lon) % 360
            )
            pof_sign = ZODIAC_SIGNS[int(pof_lon / 30) % 12]
            pof_degree = pof_lon % 30
            pof_house = _get_house_for_longitude(pof_lon, _h_cusps)
            points.append(
                {
                    "name": "Part of Fortune",
                    "sign": pof_sign,
                    "degree": round(pof_degree, 4),
                    "absolute_degree": round(pof_lon, 4),
                    "house": pof_house,
                    "retrograde": False,
                    "chart_type": "day" if is_day else "night",
                }
            )
    except Exception:
        pass  # Part of Fortune is non-critical; skip silently on error

    return {
        "metadata": {
            "chart_type": chart_type,
            "datetime": dt_local.isoformat(),
            "location": {"lat": lat, "lon": lon},
            "house_system": profile.get("house_system", "Placidus"),
            "provider": "flatlib",
        },
        "planets": planets,
        "points": points,
        "houses": houses,
        "aspects": aspects,
        "ascendant": asc_data,
        "midheaven": mc_data,
    }


def _chart_stub(dt: datetime, profile: Dict, chart_type: str) -> Dict:
    """Return a deterministic stub chart when flatlib is unavailable."""
    # Keep fallback charts deterministic while still varying by chart datetime.
    seed_key = "|".join(
        [
            dt.astimezone(timezone.utc).isoformat(),
            str(profile.get("latitude") or 0.0),
            str(profile.get("longitude") or 0.0),
            chart_type,
        ]
    )
    seed = int(hashlib.sha256(seed_key.encode()).hexdigest()[:8], 16)

    planets = []
    for i, name in enumerate(PLANETS):
        absolute_degree = float((seed + i * 37) % 360)
        sign_index = int(absolute_degree // 30) % 12
        degree = round(absolute_degree % 30, 4)
        planets.append(
            {
                "name": name,
                "sign": ZODIAC_SIGNS[sign_index],
                "degree": degree,
                "absolute_degree": round(absolute_degree, 4),
                "house": sign_index + 1,
                "retrograde": bool((seed + i) % 5 == 0),
                "dignity": _get_dignity(name, ZODIAC_SIGNS[sign_index]),
            }
        )

    if (profile.get("house_system") or "Placidus").lower() == "whole":
        house_offset = 0.0
    else:
        house_offset = round(((seed // 12) % 29) + 0.5, 4)

    houses = [
        {
            "house": i + 1,
            "sign": ZODIAC_SIGNS[i],
            "degree": house_offset,
        }
        for i in range(12)
    ]

    aspects = _compute_aspects(planets)
    return {
        "metadata": {
            "chart_type": chart_type,
            "datetime": dt.isoformat(),
            "location": {
                "lat": float(profile.get("latitude") or 0.0),
                "lon": float(profile.get("longitude") or 0.0),
            },
            "house_system": profile.get("house_system", "Placidus"),
            "provider": "stub",
            "degraded": True,
        },
        "planets": planets,
        "points": [],
        "houses": houses,
        "aspects": aspects,
        "ascendant": {"sign": "Aries", "degree": 0.0, "absolute_degree": 0.0},
        "midheaven": {"sign": "Capricorn", "degree": 0.0, "absolute_degree": 0.0},
    }


def _moon_changes_sign_on_date(profile: Dict) -> bool:
    """Return True if the Moon changes zodiac sign during the birth date (00:00–23:59).
    When True the Moon sign is ambiguous without an exact birth time."""
    if not HAS_FLATLIB:
        return False
    try:
        date_str = profile["date_of_birth"]
        tz_str = profile.get("timezone", "UTC")
        tz = _tzinfo_from_name(tz_str)
        lat = float(profile.get("latitude") or 0.0)
        lon = float(profile.get("longitude") or 0.0)
        pos = GeoPos(lat, lon)

        def _moon_sign(hour: int) -> str:
            dt = datetime.fromisoformat(f"{date_str}T{hour:02d}:00").replace(tzinfo=tz)
            date_f = dt.strftime("%Y/%m/%d")
            time_f = dt.strftime("%H:%M")
            offset = dt.strftime("%z")
            offset_f = f"{offset[:3]}:{offset[3:]}" if offset else "+00:00"
            c = Chart(Datetime(date_f, time_f, offset_f), pos, IDs=[const.MOON])
            return c.get(const.MOON).sign

        return _moon_sign(0) != _moon_sign(23)
    except Exception:
        return False


def _tzinfo_from_name(tz_name: Optional[str]):
    tz_name = (tz_name or "UTC").strip()
    if tz_name in ("UTC", "GMT"):
        return timezone.utc
    # Support fixed-offset identifiers commonly produced by some client APIs.
    # Examples: "GMT+0100", "GMT+01:00", "UTC-5", "+01:00", "-0530".
    offset_re = re.compile(
        r"^(?:UTC|GMT)?\s*([+-])\s*(\d{1,2})(?::?(\d{2}))?$", re.IGNORECASE
    )
    match = offset_re.match(tz_name)
    if match:
        sign, hh, mm = match.groups()
        hours = int(hh)
        minutes = int(mm or "0")
        if hours > 23 or minutes > 59:
            raise ValueError(f"Invalid timezone offset: {tz_name}")
        delta = timedelta(hours=hours, minutes=minutes)
        if sign == "-":
            delta = -delta
        return timezone(delta)

    return ZoneInfo(tz_name)


def _chart_polar_fallback(dt: datetime, profile: Dict, chart_type: str) -> Dict:
    """Chart for a place where the requested house system cannot be computed.

    The planets are calculated exactly as anywhere else. Only the houses change,
    to Porphyry, which is what the Swiss Ephemeris and Astro.com fall back to
    beyond the polar circles.
    """
    requested = profile.get("house_system") or "Placidus"
    try:
        chart = _chart_with_flatlib(
            dt, {**profile, "house_system": POLAR_HOUSE_SYSTEM}, chart_type
        )
    except Exception as e:
        raise RuntimeError(f"Chart calculation failed: {str(e)}")
    chart["metadata"]["house_system"] = "Porphyry"
    chart["metadata"]["house_system_requested"] = requested
    chart["metadata"]["note"] = (
        f"{requested} houses cannot be calculated this close to the poles, "
        "so Porphyry houses are used. Planet positions are exact."
    )
    return chart


def _compute_aspects(
    planets: List[Dict], angles: Optional[List[Dict]] = None
) -> List[Dict]:
    """Compute aspects between planets and optionally between planets and chart angles (ASC/MC)."""
    aspects: List[Dict] = []
    angle_bodies = []
    if angles:
        for ang in angles:
            angle_bodies.append(
                {
                    "name": ang.get("name", "Angle"),
                    "absolute_degree": ang.get("absolute_degree", 0.0),
                    "_angle_only": True,  # Only appears as planet_b, not initiating
                }
            )

    # Planet-to-planet
    for i, pa in enumerate(planets):
        for pb in planets[i + 1 :]:
            aspect = _check_aspect_pair(pa, pb)
            if aspect:
                aspects.append(aspect)

    # Planet-to-angle
    for pa in planets:
        for pb in angle_bodies:
            aspect = _check_aspect_pair(pa, pb)
            if aspect:
                aspects.append(aspect)

    return aspects


def _check_aspect_pair(pa: Dict, pb: Dict) -> Optional[Dict]:
    diff = _deg_diff(pa["absolute_degree"], pb["absolute_degree"])
    aspect_type, orb = _closest_aspect(diff)
    if aspect_type and orb <= aspect_max_orb(aspect_type, pa["name"], pb["name"]):
        return {
            "planet_a": pa["name"],
            "planet_b": pb["name"],
            "type": aspect_type,
            "orb": round(orb, 2),
            "applying": _is_applying(pa, pb, ASPECT_ANGLES[aspect_type], orb),
            "strength": _score_aspect(aspect_type, orb, pa["name"], pb["name"]),
        }
    return None


def _is_applying(pa: Dict, pb: Dict, angle: float, orb: float) -> bool:
    """True when the aspect is getting tighter (applying), from the bodies' daily
    motion; False when it is separating or the motion isn't known."""
    speed_a, speed_b = pa.get("speed"), pb.get("speed")
    if speed_a is None and speed_b is None:
        return False
    step = 0.01  # days
    later = _deg_diff(
        pa["absolute_degree"] + (speed_a or 0.0) * step,
        pb["absolute_degree"] + (speed_b or 0.0) * step,
    )
    return abs(later - angle) < orb


def _deg_diff(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def _closest_aspect(diff: float):
    closest = None
    min_orb = 999.0
    for name, angle in ASPECT_ANGLES.items():
        orb = abs(diff - angle)
        if orb < min_orb:
            min_orb = orb
            closest = name
    return closest, min_orb


def _score_aspect(
    aspect_type: str, orb: float, body_a: str = "", body_b: str = ""
) -> float:
    max_orb = aspect_max_orb(aspect_type, body_a, body_b)
    base = max(0.1, 1 - orb / max_orb)
    # Aspect type weight
    if aspect_type in ("conjunction", "opposition"):
        weight = 1.2
    elif aspect_type in ("trine", "sextile"):
        weight = 1.1
    else:
        weight = 1.0
    # Planet significance weight (geometric mean of both bodies)
    wa = _PLANET_WEIGHT.get(body_a, 1.0)
    wb = _PLANET_WEIGHT.get(body_b, 1.0)
    planet_weight = (wa * wb) ** 0.5
    return round(base * weight * planet_weight, 3)


def _resolve_house_system(name: Optional[str]):
    """Map human string to flatlib house constant; default to Placidus."""
    if not HAS_FLATLIB:
        return const.HOUSES_PLACIDUS
    key = (name or "Placidus").lower()
    if key not in HOUSE_SYSTEM_MAP:
        raise ValueError(
            f"Unsupported house_system '{name}'. Allowed: {', '.join(HOUSE_SYSTEM_MAP.keys())}"
        )
    const_name = HOUSE_SYSTEM_MAP[key]
    return getattr(const, const_name, const.HOUSES_PLACIDUS)


def _get_dignity(planet_name: str, sign: str) -> Optional[str]:
    """Return the dignity status for a planet in a sign, or None if peregrine."""
    return DIGNITIES.get((planet_name, sign))
