"""
planetary_timing.py
-------------------
Advanced timing calculations: Planetary Hours, Void-of-Course Moon, Retrograde detection.
"""

from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from functools import lru_cache
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from ..interpretation.translations import get_translation

# Chaldean order of planets (traditional planetary hours sequence)
CHALDEAN_ORDER = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]

# Day rulers, keyed by Python's weekday() (Monday=0), as indexes into CHALDEAN_ORDER.
DAY_RULERS = {
    0: 6,  # Monday -> Moon
    1: 2,  # Tuesday -> Mars
    2: 5,  # Wednesday -> Mercury
    3: 1,  # Thursday -> Jupiter
    4: 4,  # Friday -> Venus
    5: 0,  # Saturday -> Saturn
    6: 3,  # Sunday -> Sun
}

# Zodiac signs in order
ZODIAC_ORDER = [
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

# Major aspects and their orbs for VOC calculation
MAJOR_ASPECTS = {
    0: 8,  # Conjunction
    60: 4,  # Sextile
    90: 6,  # Square
    120: 6,  # Trine
    180: 8,  # Opposition
}

# Planetary keywords for personalized retrograde impact
RETROGRADE_IMPACTS = {
    "Mercury": {
        "general": "Communication delays, tech issues, revisiting plans",
        "houses": {
            1: "Self-expression may be misunderstood",
            2: "Financial paperwork needs extra review",
            3: "Local travel snags, sibling miscommunication",
            4: "Home repairs delayed, family misunderstandings",
            5: "Creative blocks, dating confusion",
            6: "Health paperwork, work routine disruptions",
            7: "Partnership discussions need patience",
            8: "Tax/insurance delays, deep conversations stall",
            9: "Travel plans change, study delays",
            10: "Career communications need clarity",
            11: "Friend miscommunications, group project delays",
            12: "Hidden matters surface, dreams vivid",
        },
        "activities_avoid": [
            "Signing contracts",
            "Major purchases",
            "Starting new ventures",
        ],
        "activities_embrace": [
            "Review past work",
            "Reconnect with old friends",
            "Edit and refine",
        ],
    },
    "Venus": {
        "general": "Relationship reviews, beauty regrets, past lovers resurface",
        "houses": {
            1: "Self-image fluctuations",
            2: "Money values reassessed",
            3: "Harmony in communication tested",
            4: "Family love patterns examined",
            5: "Romance from past returns",
            6: "Workplace relationships reviewed",
            7: "Partnership commitments questioned",
            8: "Intimate sharing patterns examined",
            9: "Long-distance love tested",
            10: "Public image and likability reviewed",
            11: "Friendships re-evaluated",
            12: "Hidden affections surface",
        },
        "activities_avoid": [
            "Major beauty changes",
            "New relationships",
            "Luxury purchases",
        ],
        "activities_embrace": [
            "Reconnect with exes (if healthy)",
            "Reassess values",
            "Self-love practices",
        ],
    },
    "Mars": {
        "general": "Energy dips, frustration, revisiting old conflicts",
        "houses": {
            1: "Personal drive fluctuates",
            2: "Income efforts stall",
            3: "Communication aggression reviewed",
            4: "Home conflicts resurface",
            5: "Creative drive inconsistent",
            6: "Work energy variable",
            7: "Partner conflicts revisited",
            8: "Power struggles examined",
            9: "Adventure plans delayed",
            10: "Career ambition reviewed",
            11: "Group dynamics tested",
            12: "Subconscious anger surfaces",
        },
        "activities_avoid": [
            "Starting conflicts",
            "Major physical endeavors",
            "Impulsive actions",
        ],
        "activities_embrace": [
            "Finish old projects",
            "Strategic planning",
            "Physical rest",
        ],
    },
    "Jupiter": {
        "general": "Growth slows, internal expansion, reviewing beliefs",
        "activities_avoid": ["Major expansions", "Legal matters", "Over-promising"],
        "activities_embrace": [
            "Internal growth",
            "Studying philosophy",
            "Gratitude practices",
        ],
    },
    "Saturn": {
        "general": "Structure review, past karma resurfaces, delayed results",
        "activities_avoid": ["Major commitments", "New responsibilities"],
        "activities_embrace": ["Completing old obligations", "Reviewing boundaries"],
    },
}


def calculate_sunrise_sunset(
    date: datetime, latitude: float, longitude: float, timezone: str = "UTC"
) -> Tuple[datetime, datetime]:
    """
    Calculate sunrise and sunset for a given date and location.
    Uses astronomical algorithms for accuracy.
    """
    try:
        from astral import LocationInfo
        from astral.sun import sun

        location = LocationInfo(
            name="Location",
            region="",
            timezone=timezone,
            latitude=latitude,
            longitude=longitude,
        )

        s = sun(location.observer, date=date.date(), tzinfo=ZoneInfo(timezone))
        return s["sunrise"], s["sunset"]
    except ImportError:
        # Fallback: approximate sunrise/sunset (6 AM / 6 PM)
        tz = ZoneInfo(timezone) if timezone else None
        sunrise = datetime(date.year, date.month, date.day, 6, 0, tzinfo=tz)
        sunset = datetime(date.year, date.month, date.day, 18, 0, tzinfo=tz)
        return sunrise, sunset
    except Exception:
        # Any other error, use defaults
        tz = ZoneInfo(timezone) if timezone else None
        sunrise = datetime(date.year, date.month, date.day, 6, 0, tzinfo=tz)
        sunset = datetime(date.year, date.month, date.day, 18, 0, tzinfo=tz)
        return sunrise, sunset


def calculate_planetary_hours(
    date: datetime, latitude: float, longitude: float, timezone: str = "UTC"
) -> List[Dict]:
    """
    Calculate all 24 planetary hours for a given day.
    Returns list of dicts with start, end, planet, and whether it's a day/night hour.
    """
    sunrise, sunset = calculate_sunrise_sunset(date, latitude, longitude, timezone)

    # Calculate next day's sunrise for night hours
    next_day = date + timedelta(days=1)
    next_sunrise, _ = calculate_sunrise_sunset(next_day, latitude, longitude, timezone)

    # Day length and night length
    day_length = (sunset - sunrise).total_seconds()
    night_length = (next_sunrise - sunset).total_seconds()

    # Each day/night hour duration
    day_hour_length = day_length / 12
    night_hour_length = night_length / 12

    # Get day ruler (starting planet for the day)
    weekday = date.weekday()
    start_index = DAY_RULERS.get(weekday, 3)  # Default to Sun

    hours = []

    # Calculate 12 day hours
    for i in range(12):
        planet_index = (start_index + i) % 7
        planet = CHALDEAN_ORDER[planet_index]
        start = sunrise + timedelta(seconds=i * day_hour_length)
        end = sunrise + timedelta(seconds=(i + 1) * day_hour_length)
        hours.append(
            {
                "hour_number": i + 1,
                "planet": planet,
                "start": start.strftime("%I:%M %p"),
                "end": end.strftime("%I:%M %p"),
                "start_dt": start,
                "end_dt": end,
                "is_day": True,
            }
        )

    # Calculate 12 night hours (continue from where day left off)
    for i in range(12):
        planet_index = (start_index + 12 + i) % 7
        planet = CHALDEAN_ORDER[planet_index]
        start = sunset + timedelta(seconds=i * night_hour_length)
        end = sunset + timedelta(seconds=(i + 1) * night_hour_length)
        hours.append(
            {
                "hour_number": i + 13,
                "planet": planet,
                "start": start.strftime("%I:%M %p"),
                "end": end.strftime("%I:%M %p"),
                "start_dt": start,
                "end_dt": end,
                "is_day": False,
            }
        )

    return hours


def _zone(timezone: str):
    """The named timezone, or UTC when the name is not a known zone."""
    try:
        return ZoneInfo(timezone)
    except Exception:
        return ZoneInfo("UTC")


def get_current_planetary_hour(
    date: datetime, latitude: float, longitude: float, timezone: str = "UTC"
) -> Dict:
    """Get the current planetary hour for the given datetime."""
    tz = _zone(timezone)
    date = date.replace(tzinfo=tz) if date.tzinfo is None else date.astimezone(tz)

    # A planetary day runs from sunrise to the next sunrise, so a moment before
    # today's sunrise falls in the night hours of the day before.
    hours = calculate_planetary_hours(date, latitude, longitude, timezone)
    yesterday = calculate_planetary_hours(
        date - timedelta(days=1), latitude, longitude, timezone
    )
    for day_hours in (hours, yesterday):
        for hour in day_hours:
            if hour["start_dt"] <= date < hour["end_dt"]:
                return {
                    "planet": hour["planet"],
                    "start": hour["start"],
                    "end": hour["end"],
                    "is_day": hour["is_day"],
                }

    # Not found (no sunrise at this latitude and date, for example)
    return {
        "planet": hours[0]["planet"] if hours else "Sun",
        "start": hours[0]["start"] if hours else "6:00 AM",
        "end": hours[0]["end"] if hours else "7:00 AM",
        "is_day": True,
    }


def get_power_hours(
    date: datetime,
    latitude: float,
    longitude: float,
    timezone: str = "UTC",
    favorable_planets: Optional[List[str]] = None,
    include_end_time: bool = False,
) -> List[Dict]:
    """
    Get the 'power hours' for the day - hours ruled by favorable planets.
    Default favorable planets: Sun, Jupiter, Venus (benefics and luminary)
    """
    if favorable_planets is None:
        favorable_planets = ["Sun", "Jupiter", "Venus"]

    hours = calculate_planetary_hours(date, latitude, longitude, timezone)

    power_hours = [
        {
            "planet": h["planet"],
            "start": h["start"],
            "end": h["end"],
            "is_day": h["is_day"],
            **({"end_dt": h["end_dt"]} if include_end_time else {}),
        }
        for h in hours
        if h["planet"] in favorable_planets
    ]

    return power_hours


def detect_retrogrades(transit_chart: Dict, lang: str = "en") -> List[Dict]:
    """
    Detect retrograde planets from transit chart data.
    Returns list of retrograde planet info with personalized impacts.
    """
    retrogrades = []

    planets = transit_chart.get("planets", [])
    for planet in planets:
        if planet.get("retrograde", False):
            name = planet["name"]
            impact_data = RETROGRADE_IMPACTS.get(name, {})

            # Localize general impact
            general_key = f"retro_{name.lower()}_general"
            general_trans = get_translation(lang, general_key)
            general_impact = (
                general_trans[0]
                if general_trans
                else impact_data.get("general", f"{name} energy turned inward")
            )

            # Localize avoid/embrace
            avoid_key = f"retro_{name.lower()}_avoid"
            embrace_key = f"retro_{name.lower()}_embrace"

            avoid_trans = get_translation(lang, avoid_key)
            embrace_trans = get_translation(lang, embrace_key)

            activities_avoid = (
                avoid_trans if avoid_trans else impact_data.get("activities_avoid", [])
            )
            activities_embrace = (
                embrace_trans
                if embrace_trans
                else impact_data.get("activities_embrace", [])
            )

            retrograde_info = {
                "planet": name,
                "sign": planet.get("sign", "Unknown"),
                "degree": planet.get("degree", 0),
                "general_impact": general_impact,
                "activities_avoid": activities_avoid,
                "activities_embrace": activities_embrace,
            }

            # Add house-specific impact if available
            house = planet.get("house")
            if house:
                house_impact = None
                # Try translation first
                house_key = f"retro_{name.lower()}_house_{house}"
                house_trans = get_translation(lang, house_key)

                if house_trans:
                    house_impact = house_trans[0]
                elif "houses" in impact_data:
                    house_impact = impact_data["houses"].get(house)

                if house_impact:
                    retrograde_info["house_impact"] = house_impact
                    retrograde_info["house"] = house

            retrogrades.append(retrograde_info)

    return retrogrades


# ---------- True void-of-course Moon ----------
#
# The Moon is void of course from its last exact major aspect (conjunction,
# sextile, square, trine, opposition) to any planet from the Sun to Pluto until
# it enters the next sign. Moon calendars, CHANI and TimePassages compute it
# this way; a void period can last minutes or more than a day.

_VOC_BODIES = (
    ("Sun", 0),
    ("Mercury", 2),
    ("Venus", 3),
    ("Mars", 4),
    ("Jupiter", 5),
    ("Saturn", 6),
    ("Uranus", 7),
    ("Neptune", 8),
    ("Pluto", 9),
)
_VOC_ASPECTS = (
    (0, "conjunction"),
    (60, "sextile"),
    (90, "square"),
    (120, "trine"),
    (180, "opposition"),
)
_VOC_STEP_HOURS = 1.0


def _voc_moment(transit_chart: Dict) -> Optional[datetime]:
    """The UTC moment a transit chart is cast for; None if it does not say."""
    raw = (transit_chart.get("metadata") or {}).get("datetime")
    if not raw:
        return None
    try:
        moment = datetime.fromisoformat(str(raw))
    except (TypeError, ValueError):
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=dt_timezone.utc)
    return moment.astimezone(dt_timezone.utc)


def _signed(angle: float) -> float:
    """Angle folded into -180..180."""
    return (angle + 180.0) % 360.0 - 180.0


@lru_cache(maxsize=256)
def _exact_moon_aspects(
    start_jd: float, end_jd: float
) -> Tuple[Tuple[float, str, str], ...]:
    """Exact major Moon aspects between two Julian days, in time order."""
    import swisseph as swe

    def lon(jd: float, body: int) -> float:
        return swe.calc_ut(jd, body)[0][0] % 360.0

    samples = max(2, int((end_jd - start_jd) * 24 / _VOC_STEP_HOURS) + 1)
    step = (end_jd - start_jd) / samples
    exact: List[Tuple[float, str, str]] = []
    for name, body in _VOC_BODIES:
        for angle, aspect in _VOC_ASPECTS:
            for target in {angle % 360, (-angle) % 360}:

                def gap(jd: float) -> float:
                    return _signed(lon(jd, swe.MOON) - lon(jd, body) - target)

                prev_jd, prev_gap = start_jd, gap(start_jd)
                for i in range(1, samples + 1):
                    cur_jd = start_jd + i * step
                    cur_gap = gap(cur_jd)
                    if prev_gap < 0 <= cur_gap and cur_gap - prev_gap < 90:
                        lo, hi = prev_jd, cur_jd
                        for _ in range(40):
                            mid = (lo + hi) / 2
                            if gap(mid) < 0:
                                lo = mid
                            else:
                                hi = mid
                        exact.append(((lo + hi) / 2, name, aspect))
                    prev_jd, prev_gap = cur_jd, cur_gap
    return tuple(sorted(exact))


def true_void_of_course(moment: datetime) -> Optional[Dict]:
    """Exact void-of-course period around `moment` (UTC), or None without swisseph."""
    try:
        import swisseph as swe
    except ImportError:
        return None

    def jd_of(t: datetime) -> float:
        return swe.julday(
            t.year, t.month, t.day, t.hour + t.minute / 60 + t.second / 3600
        )

    def moon_lon(jd: float) -> float:
        return swe.calc_ut(jd, swe.MOON)[0][0] % 360.0

    def lon(jd: float, body: int) -> float:
        return swe.calc_ut(jd, body)[0][0] % 360.0

    def from_jd(jd: float) -> datetime:
        y, m, d, h = swe.revjul(jd)
        return datetime(y, m, d, tzinfo=dt_timezone.utc) + timedelta(hours=h)

    def ingress(jd: float, direction: int) -> float:
        """Julian day the Moon crosses a sign boundary after (1) or before (-1) jd."""
        sign = int(moon_lon(jd) // 30)
        target = (sign + (1 if direction > 0 else 0)) * 30.0
        guess = jd
        for _ in range(30):
            gap = _signed(target - moon_lon(guess))
            if direction > 0 and gap <= 0 and guess == jd:
                gap += 360.0
            if direction < 0 and gap >= 0 and guess == jd:
                gap -= 360.0
            step = gap / 13.2
            guess += step
            if abs(step) < 1e-6:
                break
        return guess

    now_jd = jd_of(moment)
    start_jd = ingress(now_jd, -1)
    end_jd = ingress(now_jd, 1)

    # Every exact Moon aspect while it is in this sign (cached per sign).
    exact = list(_exact_moon_aspects(round(start_jd, 4), round(end_jd, 4)))
    last = exact[-1] if exact else None
    void_start_jd = last[0] if last else start_jd
    upcoming = [e for e in exact if e[0] > now_jd]
    return {
        "is_void": void_start_jd <= now_jd < end_jd,
        "void_start": from_jd(void_start_jd),
        "void_end": from_jd(end_jd),
        "last_aspect": (
            {"planet": last[1], "aspect": last[2], "exact_at": from_jd(last[0])}
            if last
            else None
        ),
        "upcoming_aspects": [
            {"planet": n, "aspect": a, "exact_at": from_jd(jd)} for jd, n, a in upcoming
        ],
        "moon_longitude": moon_lon(now_jd),
        "now": moment,
    }


def calculate_void_of_course_moon(transit_chart: Dict, lang: str = "en") -> Dict:
    """
    Calculate if the Moon is void-of-course (VOC).
    Moon is VOC when it makes no major applying aspects before leaving its current sign.

    Returns:
        - is_void: bool
        - current_sign: str
        - last_aspect: dict (if any)
        - void_until: approximate time when Moon enters next sign (if calculable)
        - advice: str
    """
    planets = transit_chart.get("planets", [])
    moon = next((p for p in planets if p["name"] == "Moon"), None)

    if not moon:
        return {
            "is_void": False,
            "current_sign": "Unknown",
            "advice": "Moon position unavailable",
        }

    moon_sign = moon.get("sign", "Aries")
    moon_degree = moon.get("absolute_degree", 0)
    moon_sign_degree = moon.get("degree", 0)  # Degree within sign (0-30)

    # Check for applying aspects (Moon is faster than all other planets)
    # An aspect is "applying" if the Moon hasn't yet reached the exact aspect angle
    applying_aspects = []

    for planet in planets:
        if planet["name"] == "Moon":
            continue

        planet_degree = planet.get("absolute_degree", 0)

        # Calculate angular difference
        diff = (planet_degree - moon_degree) % 360
        if diff > 180:
            diff = 360 - diff

        # Check if Moon is approaching any major aspect
        for aspect_angle, orb in MAJOR_ASPECTS.items():
            distance_to_aspect = abs(diff - aspect_angle)

            # Moon applies if it's within orb and moving toward the aspect
            # Since Moon is always faster, we check if the aspect is "ahead" of the Moon
            if distance_to_aspect <= orb:
                # This is a current aspect, check if it's applying or separating
                # For simplicity, if Moon degree within sign is < 28, likely has applying aspects
                if moon_sign_degree < 28:
                    applying_aspects.append(
                        {
                            "planet": planet["name"],
                            "aspect": _aspect_name(aspect_angle),
                            "orb": round(distance_to_aspect, 2),
                        }
                    )

    # Without the ephemeris: Moon void if no applying aspects in late degrees
    is_void = len(applying_aspects) == 0 and moon_sign_degree >= 28

    # Estimate void duration (rough: Moon moves ~12-15 degrees per day)
    degrees_left = 30 - moon_sign_degree
    hours_until_sign_change = degrees_left / 0.5  # Moon moves ~0.5 degree per hour

    next_sign_index = (ZODIAC_ORDER.index(moon_sign) + 1) % 12
    next_sign = ZODIAC_ORDER[next_sign_index]

    exact = None
    try:
        moment = _voc_moment(transit_chart)
        exact = true_void_of_course(moment) if moment else None
    except Exception:
        exact = None
    extra: Dict = {}
    if exact:
        is_void = exact["is_void"]
        now = exact["now"]
        hours_until_sign_change = (exact["void_end"] - now).total_seconds() / 3600
        applying_aspects = [
            {
                "planet": a["planet"],
                "aspect": a["aspect"],
                "hours_until_exact": round(
                    (a["exact_at"] - now).total_seconds() / 3600, 1
                ),
            }
            for a in exact["upcoming_aspects"]
        ]
        extra = {
            "void_start": exact["void_start"].isoformat(timespec="minutes"),
            "void_end": exact["void_end"].isoformat(timespec="minutes"),
            "last_aspect": (
                {
                    "planet": exact["last_aspect"]["planet"],
                    "aspect": exact["last_aspect"]["aspect"],
                    "exact_at": exact["last_aspect"]["exact_at"].isoformat(
                        timespec="minutes"
                    ),
                }
                if exact["last_aspect"]
                else None
            ),
        }

    if is_void:
        advice_key = "voc_advice_void"
        advice_trans = get_translation(lang, advice_key)
        if advice_trans:
            advice = advice_trans[0].format(sign=moon_sign)
        else:
            advice = (
                f"Moon is void-of-course in {moon_sign} until it enters {next_sign}. "
                f"Avoid starting new projects, signing contracts, or making major decisions. "
                f"Good for: routine tasks, rest, meditation, finishing existing work."
            )
    else:
        advice_key = "voc_advice_active"
        advice_trans = get_translation(lang, advice_key)
        if advice_trans:
            advice = advice_trans[0].format(sign=moon_sign)
        else:
            advice = f"Moon is active in {moon_sign} with applying aspects."

    return {
        "is_void": is_void,
        "current_sign": moon_sign,
        "moon_degree": round(moon_sign_degree, 2),
        "applying_aspects": applying_aspects[:3],  # Top 3 applying aspects
        "next_sign": next_sign,
        "hours_until_sign_change": (
            round(hours_until_sign_change, 1) if is_void else None
        ),
        "advice": advice,
        **extra,
    }


def _aspect_name(angle: int) -> str:
    """Convert aspect angle to name."""
    names = {
        0: "conjunction",
        60: "sextile",
        90: "square",
        120: "trine",
        180: "opposition",
    }
    return names.get(angle, "aspect")
