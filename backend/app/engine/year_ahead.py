"""
year_ahead.py
-------------
Year-Ahead Forecast: Monthly breakdowns with Solar Return, eclipses,
major transits, and personalized themes.
"""

import calendar
from zoneinfo import ZoneInfo
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

from .yearly_transits import (
    slow_planet_transits,
    solar_return_chart,
    solar_return_moment,
)
from ..interpretation.translations import get_translation
from . import sky_events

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

# Months data
MONTH_NAMES = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]

# Planets slow enough that a sign change colours the year.
SLOW_PLANETS = ("Jupiter", "Saturn", "Uranus", "Neptune", "Pluto")

# Hand-written notes for particular sign changes, by (planet, sign, year).
_INGRESS_NOTES = {
    ("Neptune", "Aries", 2025): "Collective spiritual awakening",
    ("Saturn", "Aries", 2025): "New structures and responsibilities begin",
    ("Jupiter", "Cancer", 2025): "Expansion in home and family matters",
    ("Uranus", "Gemini", 2025): "Revolution in communication and ideas",
    (
        "Saturn",
        "Pisces",
        2025,
    ): "Saturn retrogrades back to finish unfinished Pisces lessons",
    (
        "Neptune",
        "Pisces",
        2025,
    ): "Neptune returns to Pisces for a final review of old dreams",
    (
        "Uranus",
        "Taurus",
        2025,
    ): "Uranus revisits Taurus to settle money and values changes",
    (
        "Neptune",
        "Aries",
        2026,
    ): "Neptune enters Aries for good: new ideals and a fresh sense of purpose",
    ("Saturn", "Aries", 2026): "Saturn settles into Aries themes",
    (
        "Uranus",
        "Gemini",
        2026,
    ): "Uranus returns to Gemini for a seven-year shake-up of how we think and talk",
    ("Jupiter", "Leo", 2026): "Growth through creativity, confidence and visibility",
}

# Used for every other sign change.
_PLANET_FOCUS = {
    "Jupiter": "Growth and opportunity",
    "Saturn": "Discipline and responsibility",
    "Uranus": "Change and invention",
    "Neptune": "Imagination and ideals",
    "Pluto": "Deep transformation",
}
_SIGN_TOPICS = {
    "Aries": "courage and fresh starts",
    "Taurus": "money, comfort and what you value",
    "Gemini": "ideas, learning and conversation",
    "Cancer": "home, family and belonging",
    "Leo": "creativity, confidence and visibility",
    "Virgo": "work, health and useful skills",
    "Libra": "partnership, fairness and balance",
    "Scorpio": "trust, intimacy and shared resources",
    "Sagittarius": "belief, travel and the bigger picture",
    "Capricorn": "ambition, structure and long-term goals",
    "Aquarius": "community, technology and the future",
    "Pisces": "compassion, rest and the inner life",
}


def _ingress_note(planet: str, sign: str, year: int, retrograde: bool) -> str:
    note = _INGRESS_NOTES.get((planet, sign, year))
    if note:
        return note
    if retrograde:
        return f"A return to {_SIGN_TOPICS[sign]} to finish what was left open"
    return f"{_PLANET_FOCUS[planet]} turns to {_SIGN_TOPICS[sign]}"


# Monthly themes based on Sun's sign
MONTHLY_THEMES = {
    1: {
        "season": "Capricorn→Aquarius",
        "focus": "Restructuring and innovation",
        "element": "Earth/Air",
    },
    2: {
        "season": "Aquarius→Pisces",
        "focus": "Community and spiritual growth",
        "element": "Air/Water",
    },
    3: {
        "season": "Pisces→Aries",
        "focus": "Endings and new beginnings",
        "element": "Water/Fire",
    },
    4: {
        "season": "Aries→Taurus",
        "focus": "Initiative and grounding",
        "element": "Fire/Earth",
    },
    5: {
        "season": "Taurus→Gemini",
        "focus": "Stability and communication",
        "element": "Earth/Air",
    },
    6: {
        "season": "Gemini→Cancer",
        "focus": "Learning and nurturing",
        "element": "Air/Water",
    },
    7: {
        "season": "Cancer→Leo",
        "focus": "Home and self-expression",
        "element": "Water/Fire",
    },
    8: {
        "season": "Leo→Virgo",
        "focus": "Creativity and analysis",
        "element": "Fire/Earth",
    },
    9: {
        "season": "Virgo→Libra",
        "focus": "Organization and balance",
        "element": "Earth/Air",
    },
    10: {
        "season": "Libra→Scorpio",
        "focus": "Relationships and transformation",
        "element": "Air/Water",
    },
    11: {
        "season": "Scorpio→Sagittarius",
        "focus": "Depth and expansion",
        "element": "Water/Fire",
    },
    12: {
        "season": "Sagittarius→Capricorn",
        "focus": "Adventure and achievement",
        "element": "Fire/Earth",
    },
}

# Numerology Universal Year themes
UNIVERSAL_YEAR_THEMES = {
    1: "New beginnings and fresh starts",
    2: "Partnership and diplomacy",
    3: "Creativity and self-expression",
    4: "Building foundations",
    5: "Change and freedom",
    6: "Responsibility and love",
    7: "Introspection and spirituality",
    8: "Power and achievement",
    9: "Completion and humanitarianism",
}


def calculate_solar_return_date(birth_date: str, year: int) -> datetime:
    """
    Calculate the approximate Solar Return date for a given year.
    Solar Return occurs when Sun returns to exact natal position.
    """
    parts = birth_date.split("-")
    birth_month, birth_day = int(parts[1]), int(parts[2])

    # Solar return is approximately on birthday (±1 day due to leap years)
    if birth_month == 2 and birth_day == 29 and not calendar.isleap(year):
        # 29 February does not exist this year; the Sun is back in place on the 28th.
        birth_day = 28
    return datetime(year, birth_month, birth_day)


def get_personal_year_number(birth_date: str, year: int) -> int:
    """Personal Year number, by the same rule as the rest of the app."""
    from .numerology_extended import calculate_personal_year

    return calculate_personal_year(birth_date, year)


def get_universal_year_number(year: int) -> int:
    """Calculate Universal Year number."""
    total = sum(int(d) for d in str(year))
    while total > 9:
        total = sum(int(d) for d in str(total))
    return total


def get_eclipses_for_year(year: int) -> List[Dict]:
    """Get eclipses for a specific year."""
    return sky_events.eclipses(year)


def get_ingresses_for_year(year: int) -> List[Dict]:
    """Get major planetary ingresses for a specific year."""
    found = []
    for planet in SLOW_PLANETS:
        for change in sky_events.sign_changes(
            planet, date(year, 1, 1), date(year, 12, 31)
        ):
            found.append(
                {
                    "date": change["date"],
                    "planet": planet,
                    "sign": change["sign"],
                    "impact": _ingress_note(
                        planet, change["sign"], year, change["retrograde"]
                    ),
                }
            )
    return sorted(found, key=lambda ingress: ingress["date"])


def calculate_eclipse_impact(eclipse: Dict, natal_chart: Dict) -> Optional[Dict]:
    """
    Calculate if an eclipse impacts the natal chart.
    Returns impact info if eclipse conjuncts a natal planet or angle.
    """
    eclipse_degree = eclipse.get("degree", 0)
    eclipse_sign = eclipse.get("sign", "")
    eclipse_sign_idx = (
        ZODIAC_ORDER.index(eclipse_sign) if eclipse_sign in ZODIAC_ORDER else 0
    )
    eclipse_absolute = eclipse_sign_idx * 30 + eclipse_degree

    impacts = []
    orb = 5  # Orb for eclipse impact

    # Check planets
    for planet in natal_chart.get("planets", []):
        planet_absolute = planet.get("absolute_degree", 0)
        diff = abs(eclipse_absolute - planet_absolute)
        if diff > 180:
            diff = 360 - diff

        if diff <= orb:
            impacts.append(
                {
                    "type": "planet",
                    "name": planet["name"],
                    "aspect": "conjunction" if diff < 3 else "close",
                    "orb": round(diff, 1),
                }
            )

    # Check Ascendant and MC if available
    # The angles depend on the birth time, so skip them when it was assumed.
    time_assumed = (natal_chart.get("metadata") or {}).get("birth_time_assumed")
    for angle_keys, angle_name in (
        []
        if time_assumed
        else [
            (("ascendant",), "Ascendant"),
            # Charts built by chart_service call it "midheaven"; older data used "mc".
            (("midheaven", "mc"), "Midheaven"),
        ]
    ):
        angle_key = next((k for k in angle_keys if k in natal_chart), None)
        if angle_key:
            angle_data = natal_chart[angle_key]
            if isinstance(angle_data, dict):
                angle_degree = angle_data.get(
                    "absolute_degree", angle_data.get("degree", 0)
                )
            else:
                angle_degree = 0

            diff = abs(eclipse_absolute - angle_degree)
            if diff > 180:
                diff = 360 - diff

            if diff <= orb:
                impacts.append(
                    {
                        "type": "angle",
                        "name": angle_name,
                        "aspect": "conjunction" if diff < 3 else "close",
                        "orb": round(diff, 1),
                    }
                )

    if impacts:
        return {
            "eclipse": eclipse,
            "impacts": impacts,
            "significance": _get_eclipse_significance(eclipse, impacts),
        }

    return None


def _get_eclipse_significance(eclipse: Dict, impacts: List[Dict]) -> str:
    """Generate significance description for eclipse impact."""
    eclipse_type = eclipse.get("type", "Eclipse")
    impacted = [i["name"] for i in impacts]

    if "Sun" in impacted:
        return f"{eclipse_type} highlights your core identity and life direction"
    if "Moon" in impacted:
        return f"{eclipse_type} stirs emotional changes and home life"
    if "Ascendant" in impacted:
        return f"{eclipse_type} marks a significant personal transformation"
    if "Midheaven" in impacted:
        return f"{eclipse_type} triggers career and public life shifts"
    if "Mercury" in impacted:
        return f"{eclipse_type} activates communication and thinking patterns"
    if "Venus" in impacted:
        return f"{eclipse_type} brings relationship and value shifts"
    if "Mars" in impacted:
        return f"{eclipse_type} energizes action and assertion"
    if "Jupiter" in impacted:
        return f"{eclipse_type} expands opportunities and beliefs"
    if "Saturn" in impacted:
        return f"{eclipse_type} restructures responsibilities and boundaries"

    return f"{eclipse_type} has a subtle influence on your chart"


def build_monthly_forecast(
    month: int,
    year: int,
    natal_chart: Dict,
    personal_year: int,
    lang: str = "en",
    transits: Optional[List[Dict]] = None,
) -> Dict:
    """Build forecast for a specific month."""
    month_theme = MONTHLY_THEMES.get(month, {})

    # Localize month theme
    focus_key = f"month_{month}_focus"
    focus_trans = get_translation(lang, focus_key)
    focus = focus_trans[0] if focus_trans else month_theme.get("focus", "")

    season = month_theme.get("season", "")  # Keep English for now if no key

    element = month_theme.get("element", "")

    # Get eclipses this month
    month_str = f"{year}-{month:02d}"
    month_eclipses = [
        e for e in get_eclipses_for_year(year) if e["date"].startswith(month_str)
    ]

    # Get ingresses this month
    month_ingresses = [
        i for i in get_ingresses_for_year(year) if i["date"].startswith(month_str)
    ]

    # Calculate personal month number
    personal_month = (personal_year + month) % 9 or 9

    # This month's exact slow-planet transits to the birth chart lead.
    month_transits = [t for t in (transits or []) if t["date"].startswith(month_str)]
    highlights = []
    for t in month_transits[:4]:
        day = datetime.fromisoformat(t["date"]).day
        retro = " (retrograde)" if t["retrograde"] else ""
        highlights.append(
            f"{t['planet']} {t['aspect']} your {t['natal_point']} on "
            f"{MONTH_NAMES[month - 1]} {day}{retro}"
        )

    if month_eclipses:
        for ecl in month_eclipses:
            highlights.append(f"{ecl['type']} in {ecl['sign']} on {ecl['date']}")

    if month_ingresses:
        for ing in month_ingresses:
            highlights.append(f"{ing['planet']} enters {ing['sign']} on {ing['date']}")

    # Add numerology insight
    pm_focus = _get_personal_month_focus(personal_month, lang=lang)
    highlights.append(f"Personal Month {personal_month}: {pm_focus}")

    return {
        "month": month,
        "month_name": MONTH_NAMES[month - 1],
        "year": year,
        "season": season,
        "focus": focus,
        "element": element,
        "personal_month": personal_month,
        "eclipses": month_eclipses,
        "ingresses": month_ingresses,
        "transits": month_transits,
        "highlights": highlights,
    }


def _get_personal_month_focus(num: int, lang: str = "en") -> str:
    """Get focus description for personal month number."""
    key = f"pm_{num}_focus"
    trans = get_translation(lang, key)
    if trans:
        return trans[0]

    focuses = {
        1: "Initiative and new starts",
        2: "Patience and cooperation",
        3: "Expression and socializing",
        4: "Hard work and organization",
        5: "Change and flexibility",
        6: "Family and responsibility",
        7: "Reflection and analysis",
        8: "Business and finances",
        9: "Completion and letting go",
    }
    return focuses.get(num, "General flow")


def build_year_ahead_forecast(
    profile: Dict,
    natal_chart: Dict,
    year: Optional[int] = None,
    lang: str = "en",
) -> Dict:
    """
    Build comprehensive year-ahead forecast.

    Returns:
        - Solar Return date and themes
        - Personal Year number and meaning
        - Universal Year context
        - 12 monthly forecasts
        - Eclipse impacts (personalized)
        - Major ingresses
        - Key themes and advice
    """
    if year is None:
        year = datetime.now().year

    birth_date = profile.get("date_of_birth", "2000-01-01")

    # Calculate key numbers
    personal_year = get_personal_year_number(birth_date, year)
    universal_year = get_universal_year_number(year)
    solar_return_date = calculate_solar_return_date(birth_date, year)

    # Get eclipses and calculate personal impacts
    year_eclipses = get_eclipses_for_year(year)
    eclipse_impacts = []
    for eclipse in year_eclipses:
        impact = calculate_eclipse_impact(eclipse, natal_chart)
        if impact:
            eclipse_impacts.append(impact)

    # Get ingresses
    year_ingresses = get_ingresses_for_year(year)

    # Exact slow-planet transits to the birth chart, month by month
    try:
        year_transits = slow_planet_transits(natal_chart, year)
    except Exception:
        year_transits = []
    monthly_forecasts = []
    for month in range(1, 13):
        monthly = build_monthly_forecast(
            month, year, natal_chart, personal_year, lang=lang, transits=year_transits
        )
        monthly_forecasts.append(monthly)

    solar_return = _solar_return_section(profile, natal_chart, year, solar_return_date)

    # Generate key themes
    key_themes = _generate_key_themes(
        personal_year,
        universal_year,
        eclipse_impacts,
        year_ingresses,
        natal_chart,
        lang=lang,
    )

    # Generate advice
    advice = _generate_year_advice(personal_year, eclipse_impacts, lang=lang)

    # Localize Universal Year Theme
    univ_theme_key = f"univ_year_{universal_year}_theme"
    univ_theme_trans = get_translation(lang, univ_theme_key)
    univ_theme = (
        univ_theme_trans[0]
        if univ_theme_trans
        else UNIVERSAL_YEAR_THEMES.get(universal_year, "Transition")
    )

    return {
        "year": year,
        "personal_year": {
            "number": personal_year,
            "theme": _get_personal_year_theme(personal_year, lang=lang),
            "description": _get_personal_year_description(personal_year, lang=lang),
        },
        "universal_year": {
            "number": universal_year,
            "theme": univ_theme,
        },
        "solar_return": solar_return,
        "eclipses": {
            "all": year_eclipses,
            "personal_impacts": eclipse_impacts,
        },
        "ingresses": year_ingresses,
        "monthly_forecasts": monthly_forecasts,
        "key_themes": key_themes,
        "advice": advice,
    }


def _solar_return_section(
    profile: Dict, natal_chart: Dict, year: int, birthday: datetime
) -> Dict:
    """The exact Solar Return and its chart; the birthday if it cannot be computed."""
    fallback = {
        "date": birthday.strftime("%Y-%m-%d"),
        "description": f"Your personal new year begins around {birthday.strftime('%B %d')}",
    }
    try:
        moment = solar_return_moment(natal_chart, year)
    except Exception:
        moment = None
    if moment is None:
        return fallback
    tz_name = profile.get("timezone") or "UTC"
    try:
        local = moment.astimezone(ZoneInfo(tz_name))
    except Exception:
        tz_name, local = "UTC", moment
    time_assumed = bool((natal_chart.get("metadata") or {}).get("birth_time_assumed"))
    section = {
        "date": local.strftime("%Y-%m-%d"),
        "time": local.strftime("%H:%M"),
        "timezone": tz_name,
        "moment_utc": moment.isoformat(timespec="minutes"),
        "approximate": time_assumed,
        "description": (
            f"Your Solar Return, when the Sun comes back to where it was when you "
            f"were born, is on {local.strftime('%B')} {local.day} at "
            f"{local.strftime('%H:%M')} ({tz_name}). Your personal new year starts then."
        ),
    }
    if time_assumed:
        # Without a birth time the natal Sun is only known to about half a
        # degree, so the return can fall up to ~12 hours either side.
        early = local - timedelta(hours=12)
        late = local + timedelta(hours=12)
        if early.date() == late.date():
            when = f"around {local.strftime('%B')} {local.day}"
        elif early.month == late.month:
            when = f"between {early.strftime('%B')} {early.day} and {late.day}"
        else:
            when = (
                f"between {early.strftime('%B')} {early.day} and "
                f"{late.strftime('%B')} {late.day}"
            )
        section["time"] = None
        section["description"] = (
            f"Your Solar Return, when the Sun comes back to where it was when you "
            f"were born, falls {when}. Add your birth time for the exact moment. "
            f"Your personal new year starts then."
        )
    else:
        try:
            section["chart"] = solar_return_chart(profile, moment)
        except Exception:
            pass
    return section


def _get_personal_year_theme(num: int, lang: str = "en") -> str:
    """Get theme for personal year."""
    key = f"py_{num}_theme"
    trans = get_translation(lang, key)
    if trans:
        return trans[0]

    themes = {
        1: "New Beginnings",
        2: "Partnership",
        3: "Creativity",
        4: "Foundation",
        5: "Change",
        6: "Responsibility",
        7: "Reflection",
        8: "Achievement",
        9: "Completion",
        11: "Spiritual Awakening",
        22: "Master Building",
        33: "Master Teaching",
    }
    return themes.get(num, "Transition")


def _get_personal_year_description(num: int, lang: str = "en") -> str:
    """Get detailed description for personal year."""
    key = f"py_{num}_desc"
    trans = get_translation(lang, key)
    if trans:
        return trans[0]

    descriptions = {
        1: "This is your year of new beginnings. Plant seeds for the future, take initiative, and don't be afraid to lead. Independence is key.",
        2: "Focus on relationships, patience, and diplomacy. Partnerships flourish when you give them attention. Avoid rushing.",
        3: "Express yourself creatively this year. Socialize, communicate, and let your talents shine. Joy and optimism are your allies.",
        4: "Time to build solid foundations. Work hard, organize, and create structure. Practical matters take priority.",
        5: "Embrace change and adventure. Freedom calls, and unexpected opportunities arise. Stay flexible and open.",
        6: "Family and responsibilities take center stage. Nurture loved ones, beautify your surroundings, and serve others.",
        7: "A year for inner work, study, and spiritual development. Take time for solitude and reflection. Trust your intuition.",
        8: "Achievement and material success are possible. Focus on career, finances, and personal power. Think big.",
        9: "Complete cycles and release the old. Forgiveness, humanitarianism, and endings make way for new beginnings next year.",
        11: "Heightened intuition and spiritual insights. You may inspire others. Stay grounded while reaching for higher truths.",
        22: "Master builder energy. Turn big dreams into reality through practical action. The world is your canvas.",
        33: "Master teacher vibration. Compassion and healing are your gifts to share. Balance giving with self-care.",
    }
    return descriptions.get(num, "A year of personal evolution and growth.")


def _generate_key_themes(
    personal_year: int,
    universal_year: int,
    eclipse_impacts: List[Dict],
    ingresses: List[Dict],
    natal_chart: Dict,
    lang: str = "en",
) -> List[str]:
    """Generate key themes for the year."""
    themes = []

    # Personal year theme
    py_theme = _get_personal_year_theme(personal_year, lang=lang)
    py_template = get_translation(lang, "key_theme_py")
    if py_template:
        themes.append(py_template[0].format(year=personal_year, theme=py_theme))
    else:
        themes.append(f"Personal Year {personal_year}: {py_theme}")

    # Eclipse themes
    if eclipse_impacts:
        eclipse_template = get_translation(lang, "key_theme_eclipses")
        if eclipse_template:
            themes.append(eclipse_template[0].format(count=len(eclipse_impacts)))
        else:
            themes.append(
                f"{len(eclipse_impacts)} {'eclipse activates' if len(eclipse_impacts) == 1 else 'eclipses activate'} your chart - significant shifts ahead"
            )

    # Major ingress themes
    for ing in ingresses:
        ingress_template = get_translation(lang, "key_theme_ingress")
        if ingress_template:
            themes.append(
                ingress_template[0].format(
                    planet=ing["planet"], sign=ing["sign"], impact=ing["impact"]
                )
            )
        else:
            themes.append(f"{ing['planet']} in {ing['sign']}: {ing['impact']}")

    # Universal year context
    uy_theme_key = f"univ_year_{universal_year}_theme"
    uy_theme_trans = get_translation(lang, uy_theme_key)
    uy_theme = (
        uy_theme_trans[0]
        if uy_theme_trans
        else UNIVERSAL_YEAR_THEMES.get(universal_year, "evolution")
    )

    uy_template = get_translation(lang, "key_theme_uy")
    if uy_template:
        themes.append(uy_template[0].format(year=universal_year, theme=uy_theme))
    else:
        themes.append(
            f"Universal Year {universal_year}: Collective focus on {uy_theme}"
        )

    return themes[:6]  # Limit to 6 themes


def _generate_year_advice(
    personal_year: int, eclipse_impacts: List[Dict], lang: str = "en"
) -> List[str]:
    """Generate advice for the year."""
    advice = []

    # Personal year advice
    py_key = f"advice_py_{personal_year}"
    py_trans = get_translation(lang, py_key)

    if py_trans:
        advice.append(py_trans[0])
    else:
        py_advice = {
            1: "Take bold action on new ideas",
            2: "Practice patience in partnerships",
            3: "Share your creativity with the world",
            4: "Focus on building lasting structures",
            5: "Stay adaptable to changing circumstances",
            6: "Prioritize home and family harmony",
            7: "Dedicate time to inner exploration",
            8: "Pursue ambitious financial goals",
            9: "Complete unfinished business gracefully",
        }
        advice.append(py_advice.get(personal_year, "Trust your personal journey"))

    # Eclipse-based advice
    if eclipse_impacts:
        ecl_trans = get_translation(lang, "advice_eclipses")
        if ecl_trans:
            advice.append(ecl_trans[0])
        else:
            advice.append(
                "Pay attention to eclipse windows - they bring pivotal moments"
            )

    # General wisdom
    moon_trans = get_translation(lang, "advice_moon")
    if moon_trans:
        advice.append(moon_trans[0])
    else:
        advice.append("Track Moon phases for optimal timing")

    retro_trans = get_translation(lang, "advice_retro")
    if retro_trans:
        advice.append(retro_trans[0])
    else:
        advice.append("Review during retrograde periods, launch during direct motion")

    return advice


# ──────────────────────────────────────────────────────────────────────────────
# LIFE PHASE — "The Pattern"-style narrative cycles
# ──────────────────────────────────────────────────────────────────────────────

_LIFE_PHASES = [
    # (min_age, max_age, name, duration_text, narrative, keywords)
    (
        0,
        6,
        "The Awakening",
        "~7 years",
        "Your foundation years — where your core beliefs, attachments, and early identity are being formed. The patterns set here echo throughout life.",
        ["roots", "identity", "foundation"],
    ),
    (
        7,
        13,
        "The Building Years",
        "~7 years",
        "Saturn makes its first square to its natal position. Authority, structure, and rules define this chapter. You're learning discipline and consequence.",
        ["discipline", "learning", "structure"],
    ),
    (
        14,
        20,
        "The First Jupiter Return",
        "~3 years",
        "Jupiter returns to where it was when you were born for the first time. A surge of optimism, expansion, and first encounters with your beliefs and philosophy.",
        ["growth", "expansion", "belief"],
    ),
    (
        21,
        27,
        "The Saturn Opposition",
        "~2-3 years",
        "Saturn opposes its natal position — a pivotal tension between where you came from and who you're becoming. Relationships and independence are tested.",
        ["tension", "independence", "identity crisis"],
    ),
    (
        28,
        32,
        "The Saturn Return",
        "~2-3 years",
        "Saturn has completed its first orbit. Life demands that you become fully yourself — relationships, career, and life path are restructured. Many describe this as their first real reckoning.",
        ["reckoning", "responsibility", "authentic self"],
    ),
    (
        33,
        38,
        "The Expansion",
        "~5 years",
        "Having survived Saturn's first return, a period of authentic expansion begins. You're building on solid ground — not what others expected, but what is truly yours.",
        ["authentic growth", "building", "momentum"],
    ),
    (
        39,
        44,
        "The Midlife Crossing",
        "~5 years",
        "Uranus opposes its natal position. The structures of your 30s are shaken — sometimes gently, sometimes dramatically. This is the cosmic invitation to choose your true path.",
        ["disruption", "reinvention", "freedom"],
    ),
    (
        45,
        50,
        "The Chiron Return",
        "~2-3 years",
        "Chiron, the wounded healer, returns to its natal position. Deep wounds from the past surface not to wound again, but to be healed — and your greatest gift often emerges from your deepest wound.",
        ["healing", "wisdom", "vulnerability"],
    ),
    (
        51,
        58,
        "The Second Saturn Return",
        "~2-3 years",
        "Saturn returns for the second time. This is a profound rite of passage — an invitation to evaluate the structures of your entire life and release what no longer has truth.",
        ["legacy", "wisdom", "second chapter"],
    ),
    (
        59,
        70,
        "The Elder's Power",
        "~12 years",
        "Neptune and Pluto transits deepen spiritual awareness. This is the time of distillation — drawing on all that was learned to become a living example of your highest values.",
        ["wisdom", "spirituality", "legacy"],
    ),
    (
        71,
        120,
        "The Sage",
        "ongoing",
        "You have navigated every major astrological cycle at least once. The work now is integration — sharing the wisdom of a full life with grace and presence.",
        ["integration", "presence", "grace"],
    ),
]


def get_life_phase(date_of_birth: str, lang: str = "en") -> Dict:
    """
    Identify the current life phase for a user based on their age.

    Returns narrative description, duration, keywords, and age range —
    modelled on The Pattern's 'timing windows' feature.
    """
    try:
        parts = date_of_birth.split("-")
        birth_year = int(parts[0])
        birth_month = int(parts[1])
        birth_day = int(parts[2])
        today = datetime.now()
        age = (
            today.year
            - birth_year
            - ((today.month, today.day) < (birth_month, birth_day))
        )
    except Exception:
        age = 30  # Reasonable fallback

    current_phase = None
    for min_age, max_age, name, duration, narrative, keywords in _LIFE_PHASES:
        if min_age <= age <= max_age:
            current_phase = {
                "name": name,
                "age": age,
                "min_age": min_age,
                "max_age": max_age,
                "duration": duration,
                "narrative": narrative,
                "keywords": keywords,
                "progress_pct": int(
                    ((age - min_age) / max(max_age - min_age, 1)) * 100
                ),
            }
            break

    if not current_phase:
        current_phase = {
            "name": "The Sage",
            "age": age,
            "min_age": 71,
            "max_age": 120,
            "duration": "ongoing",
            "narrative": _LIFE_PHASES[-1][4],
            "keywords": _LIFE_PHASES[-1][5],
            "progress_pct": 100,
        }

    # Upcoming phase
    next_phase = None
    for min_age, max_age, name, duration, narrative, keywords in _LIFE_PHASES:
        if min_age > age:
            years_until = min_age - age
            next_phase = {
                "name": name,
                "begins_in_years": years_until,
                "begins_at_age": min_age,
                # Whole narrative (two sentences): cutting at 120 characters
                # ended mid-word, e.g. "…evaluate the structures of you…".
                "preview": narrative,
            }
            break

    return {
        "current_phase": current_phase,
        "next_phase": next_phase,
    }
