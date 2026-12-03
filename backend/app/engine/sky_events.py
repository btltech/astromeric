"""
sky_events.py
-------------
Sign changes, retrogrades and eclipses, calculated with the Swiss Ephemeris.

All dates are UTC. Without pyswisseph every function reports "nothing found"
instead of guessing.
"""

from datetime import date, datetime, timezone
from functools import lru_cache
from typing import Callable, Dict, List, Optional, Tuple

# Importing chart_service points the Swiss Ephemeris at its data files.
from ..chart_service import HAS_SWISSEPH, ZODIAC_SIGNS

if HAS_SWISSEPH:
    import swisseph as swe

# The range covered by the bundled ephemeris files.
FIRST_YEAR, LAST_YEAR = 1801, 2398

_BODIES = {
    "Mercury": 2,
    "Venus": 3,
    "Mars": 4,
    "Jupiter": 5,
    "Saturn": 6,
    "Uranus": 7,
    "Neptune": 8,
    "Pluto": 9,
}
_SUN, _MOON = 0, 1
_ONE_MINUTE = 1.0 / 1440.0


def _available(*days: date) -> bool:
    return HAS_SWISSEPH and all(FIRST_YEAR <= d.year <= LAST_YEAR for d in days)


def _julian(day: date, hour: float = 0.0) -> float:
    return swe.julday(day.year, day.month, day.day, hour)


def _date(jd: float) -> date:
    year, month, day, _ = swe.revjul(jd)
    return date(year, month, day)


def _position(jd: float, body: int) -> Tuple[float, float]:
    """Ecliptic longitude and its daily speed (negative while retrograde)."""
    # FLG_SPEED has to be asked for: without it the speed comes back as zero.
    values = swe.calc_ut(jd, body, swe.FLG_SWIEPH | swe.FLG_SPEED)[0]
    return values[0], values[3]


def _sign_at(jd: float, body: int) -> int:
    return int(_position(jd, body)[0] // 30) % 12


def _retrograde_at(jd: float, body: int) -> bool:
    return _position(jd, body)[1] < 0


def _changes(start: float, end: float, state: Callable[[float], object]):
    """Yield (moment, new_state) for each change of `state` between two moments."""
    low, before = start, state(start)
    while low < end:
        high = min(low + 1.0, end)
        after = state(high)
        if after != before:
            left, right = low, high
            while right - left > _ONE_MINUTE:
                middle = (left + right) / 2
                if state(middle) == before:
                    left = middle
                else:
                    right = middle
            yield right, after
        low, before = high, after


@lru_cache(maxsize=256)
def _year_changes(planet: str, year: int, what: str) -> Tuple[Tuple[float, int], ...]:
    """
    Moments in a calendar year when a planet changes sign (what="sign", giving
    the new sign's index) or turns retrograde or direct (what="retrograde").
    """
    body = _BODIES[planet]
    read = _sign_at if what == "sign" else _retrograde_at
    return tuple(
        _changes(
            _julian(date(year, 1, 1)),
            _julian(date(year + 1, 1, 1)),
            lambda jd: read(jd, body),
        )
    )


def _moments(planet: str, first: int, last: int, what: str):
    for year in range(first, last + 1):
        yield from _year_changes(planet, year, what)


def sign_changes(planet: str, start: date, end: date) -> List[Dict]:
    """Every sign change from `start` to `end` inclusive, retrograde ones included."""
    if not _available(start, end):
        return []
    found = []
    for jd, sign in _moments(planet, start.year, end.year, "sign"):
        day = _date(jd)
        if start <= day <= end:
            found.append(
                {
                    "date": day.isoformat(),
                    "planet": planet,
                    "sign": ZODIAC_SIGNS[sign],
                    # True when the planet backs into the sign.
                    "retrograde": _retrograde_at(jd, _BODIES[planet]),
                }
            )
    return found


def sign_period(planet: str, day: date) -> Optional[Dict]:
    """The sign `planet` is in at noon on `day`, and when that stay starts and ends."""
    # For Mercury, Venus and Mars, which never stay in one sign for a whole year.
    if not _available(date(day.year - 1, 1, 1), date(day.year + 1, 12, 31)):
        return None
    noon = _julian(day, 12.0)
    began = ended = None
    for jd, sign in _moments(planet, day.year - 1, day.year + 1, "sign"):
        if jd > noon:
            ended = jd
            break
        began = (jd, sign)
    if began is None or ended is None:
        return None
    return {
        "planet": planet,
        "sign": ZODIAC_SIGNS[began[1]],
        "start": _date(began[0]).isoformat(),
        "end": _date(ended).isoformat(),
    }


def retrograde_periods(planet: str, start: date, end: date) -> List[Dict]:
    """
    Retrogrades of Mercury, Venus or Mars that overlap `start` to `end`, with the
    signs they cover.
    """
    if not _available(date(start.year - 1, 1, 1), date(end.year + 1, 12, 31)):
        return []
    body = _BODIES[planet]
    periods = []
    began = None
    for jd, retrograde in _moments(planet, start.year - 1, end.year + 1, "retrograde"):
        if retrograde:
            began = jd
            continue
        if began is not None and _date(began) <= end and _date(jd) >= start:
            first = ZODIAC_SIGNS[_sign_at(began, body)]
            last = ZODIAC_SIGNS[_sign_at(jd, body)]
            periods.append(
                {
                    "start": _date(began).isoformat(),
                    "end": _date(jd).isoformat(),
                    "sign": first if first == last else f"{first}/{last}",
                }
            )
        began = None
    return periods


def is_retrograde(planet: str, moment: datetime) -> bool:
    """Whether `planet` is retrograde at a moment (UTC if it has no timezone)."""
    if moment.tzinfo:
        moment = moment.astimezone(timezone.utc)
    if not _available(moment.date()):
        return False
    hour = moment.hour + moment.minute / 60.0
    return _retrograde_at(_julian(moment.date(), hour), _BODIES[planet])


def _solar_kind(flags: int) -> str:
    if flags & swe.ECL_ANNULAR_TOTAL:
        return "Hybrid"
    if flags & swe.ECL_TOTAL:
        return "Total"
    if flags & swe.ECL_ANNULAR:
        return "Annular"
    return "Partial"


def _lunar_kind(flags: int) -> str:
    if flags & swe.ECL_TOTAL:
        return "Total"
    if flags & swe.ECL_PARTIAL:
        return "Partial"
    return "Penumbral"


@lru_cache(maxsize=64)
def _eclipses(year: int) -> Tuple[Tuple[str, str, str, str, float], ...]:
    found = []
    searches = (
        ("Solar", swe.sol_eclipse_when_glob, _solar_kind, _SUN),
        ("Lunar", swe.lun_eclipse_when, _lunar_kind, _MOON),
    )
    for luminary, search, kind, body in searches:
        jd = _julian(date(year, 1, 1))
        while True:
            # Only the date is passed: the order of the other arguments differs
            # between pyswisseph releases. The defaults search forwards for any
            # kind of eclipse.
            flags, times = search(jd)
            if isinstance(flags, tuple):  # 2.8.0.post1 wraps them, e.g. (9,)
                flags = flags[0]
            greatest = times[0]
            if _date(greatest).year != year:
                break
            longitude = _position(greatest, body)[0]
            found.append(
                (
                    _date(greatest).isoformat(),
                    kind(flags),
                    luminary,
                    ZODIAC_SIGNS[int(longitude // 30) % 12],
                    round(longitude % 30, 1),
                )
            )
            jd = greatest + 10  # well clear of this one, well short of the next
    return tuple(sorted(found))


def eclipses(year: int) -> List[Dict]:
    """
    Solar and lunar eclipses of a calendar year, in date order.

    The degree is the Sun's longitude within its sign for solar eclipses, the
    Moon's for lunar ones, at greatest eclipse.
    """
    if not _available(date(year, 1, 1)):
        return []
    return [
        {
            "date": day,
            "type": f"{kind} {luminary} Eclipse",
            "sign": sign,
            "degree": degree,
        }
        for day, kind, luminary, sign, degree in _eclipses(year)
    ]
