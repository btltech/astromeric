"""
Year Ahead astronomy that depends on the birth chart.

- The exact Solar Return: the moment the Sun returns to its birth longitude,
  and the chart for that moment at the birthplace (TimePassages and Astro.com
  give both).
- Month by month, the exact dates the slow planets (Jupiter to Pluto) make a
  major aspect to the personal points of the birth chart.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

SLOW_PLANETS: Tuple[Tuple[str, int], ...] = (
    ("Jupiter", 5),
    ("Saturn", 6),
    ("Uranus", 7),
    ("Neptune", 8),
    ("Pluto", 9),
)
PERSONAL_POINTS = ("Sun", "Moon", "Mercury", "Venus", "Mars")
ANGLES = {"Ascendant": "ascendant", "Midheaven": "midheaven"}
ASPECTS = (
    (0.0, "conjunction"),
    (60.0, "sextile"),
    (90.0, "square"),
    (120.0, "trine"),
    (180.0, "opposition"),
)

_POINT_AREAS = {
    "Sun": "your identity and direction",
    "Moon": "your feelings and home life",
    "Mercury": "your thinking and conversations",
    "Venus": "love, money and pleasure",
    "Mars": "your drive and ambition",
    "Ascendant": "how you show up and your body",
    "Midheaven": "your career and reputation",
}
_PLANET_THEMES = {
    "Jupiter": ("growth and opportunity", "overreach and excess"),
    "Saturn": (
        "lasting results from steady effort",
        "tests, limits and responsibility",
    ),
    "Uranus": ("welcome change and freedom", "sudden change and disruption"),
    "Neptune": ("inspiration and compassion", "confusion and letting go"),
    "Pluto": ("deep empowerment", "transformation and endings"),
}


def _swe():
    try:
        import swisseph as swe

        return swe
    except ImportError:
        return None


def _signed(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def _jd(swe, moment: datetime) -> float:
    t = moment.astimezone(timezone.utc)
    return swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60 + t.second / 3600)


def _from_jd(swe, jd: float) -> datetime:
    y, m, d, h = swe.revjul(jd)
    return datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=h)


def _natal_points(natal_chart: Dict) -> Dict[str, float]:
    """Absolute longitude of each personal point, angles only with a known time."""
    points: Dict[str, float] = {}
    for planet in natal_chart.get("planets", []):
        if planet.get("name") in PERSONAL_POINTS and "absolute_degree" in planet:
            points[planet["name"]] = float(planet["absolute_degree"]) % 360.0
    if not (natal_chart.get("metadata") or {}).get("birth_time_assumed"):
        for name, key in ANGLES.items():
            angle = natal_chart.get(key) or {}
            if "absolute_degree" in angle:
                points[name] = float(angle["absolute_degree"]) % 360.0
    return points


# ---------- Solar Return ----------


def solar_return_moment(natal_chart: Dict, year: int) -> Optional[datetime]:
    """UTC moment in `year` when the Sun is back at its birth longitude."""
    swe = _swe()
    sun = next(
        (p for p in natal_chart.get("planets", []) if p.get("name") == "Sun"), None
    )
    birth = (natal_chart.get("metadata") or {}).get("datetime")
    if swe is None or not sun or not birth:
        return None
    target = float(sun["absolute_degree"]) % 360.0
    born = datetime.fromisoformat(str(birth))
    try:
        guess_day = born.replace(year=year)
    except ValueError:  # 29 February in a non-leap year
        guess_day = born.replace(year=year, day=28)
    if guess_day.tzinfo is None:
        guess_day = guess_day.replace(tzinfo=timezone.utc)
    jd = _jd(swe, guess_day)
    for _ in range(20):
        result = swe.calc_ut(jd, swe.SUN, swe.FLG_SPEED)[0]
        step = _signed(target - result[0]) / (result[3] or 0.9856)
        jd += step
        if abs(step) < 1e-7:
            break
    return _from_jd(swe, jd)


def solar_return_chart(profile: Dict, moment: datetime) -> Dict:
    """Key points of the Solar Return chart, cast at the birthplace."""
    from ..chart_service import build_transit_chart

    chart = build_transit_chart(profile, moment)
    planets = [
        {
            "name": p["name"],
            "sign": p["sign"],
            "degree": round(p["degree"], 2),
            "house": p.get("house"),
        }
        for p in chart.get("planets", [])
    ]
    sun = next((p for p in planets if p["name"] == "Sun"), {})
    moon = next((p for p in planets if p["name"] == "Moon"), {})
    return {
        "ascendant": {
            "sign": chart.get("ascendant", {}).get("sign"),
            "degree": round(chart.get("ascendant", {}).get("degree", 0.0), 2),
        },
        "midheaven": {
            "sign": chart.get("midheaven", {}).get("sign"),
            "degree": round(chart.get("midheaven", {}).get("degree", 0.0), 2),
        },
        "sun_house": sun.get("house"),
        "moon": {"sign": moon.get("sign"), "house": moon.get("house")},
        "planets": planets,
    }


# ---------- Slow-planet transits ----------


@lru_cache(maxsize=32)
def _daily_positions(year: int) -> Tuple[Tuple[float, Tuple[float, ...]], ...]:
    """(Julian day, longitudes of the slow planets) at 00:00 UTC, every day of the year."""
    swe = _swe()
    start = swe.julday(year, 1, 1, 0.0)
    end = swe.julday(year + 1, 1, 1, 0.0)
    rows = []
    day = start - 1
    while day <= end + 1:
        rows.append(
            (day, tuple(swe.calc_ut(day, body)[0][0] % 360 for _, body in SLOW_PLANETS))
        )
        day += 1
    return tuple(rows)


def _interpret(planet: str, aspect: str, point: str) -> str:
    easy, hard = _PLANET_THEMES[planet]
    theme = easy if aspect in ("trine", "sextile") else hard
    if aspect == "conjunction" and planet == "Jupiter":
        theme = easy
    return f"{planet} {aspect} your {point}: {theme} around {_POINT_AREAS[point]}."


def slow_planet_transits(natal_chart: Dict, year: int) -> List[Dict]:
    """Every exact Jupiter-to-Pluto major aspect to a personal point during `year`."""
    swe = _swe()
    points = _natal_points(natal_chart)
    if swe is None or not points:
        return []
    rows = _daily_positions(year)
    year_start = swe.julday(year, 1, 1, 0.0)
    year_end = swe.julday(year + 1, 1, 1, 0.0)
    hits: List[Dict] = []
    for index, (planet, body) in enumerate(SLOW_PLANETS):
        for point, natal_lon in points.items():
            for angle, aspect in ASPECTS:
                for target in {angle % 360, (-angle) % 360}:
                    previous = None
                    for jd, lons in rows:
                        gap = _signed(lons[index] - natal_lon - target)
                        if previous is not None:
                            prev_jd, prev_gap = previous
                            crossed = (prev_gap < 0 <= gap) or (prev_gap > 0 >= gap)
                            if crossed and abs(gap - prev_gap) < 30:
                                lo, hi = prev_jd, jd
                                lo_gap = prev_gap
                                for _ in range(30):
                                    mid = (lo + hi) / 2
                                    mid_gap = _signed(
                                        swe.calc_ut(mid, body)[0][0]
                                        - natal_lon
                                        - target
                                    )
                                    if (mid_gap < 0) == (lo_gap < 0):
                                        lo, lo_gap = mid, mid_gap
                                    else:
                                        hi = mid
                                exact = (lo + hi) / 2
                                if year_start <= exact < year_end:
                                    when = _from_jd(swe, exact)
                                    retro = (
                                        swe.calc_ut(exact, body, swe.FLG_SPEED)[0][3]
                                        < 0
                                    )
                                    hits.append(
                                        {
                                            "planet": planet,
                                            "aspect": aspect,
                                            "natal_point": point,
                                            "date": when.date().isoformat(),
                                            "retrograde": retro,
                                            "interpretation": _interpret(
                                                planet, aspect, point
                                            ),
                                        }
                                    )
                        previous = (jd, gap)
    order = [name for name, _ in SLOW_PLANETS]
    # By date; on the same day, the slower planet first.
    hits.sort(key=lambda h: (h["date"], -order.index(h["planet"])))
    return hits
