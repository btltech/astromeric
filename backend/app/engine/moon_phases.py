"""
moon_phases.py
--------------
Moon Phase calculations and personalized ritual recommendations.
"""

import math
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from app.interpretation.translations import get_translation

# Moon phase constants
LUNAR_CYCLE_DAYS = 29.530589  # Synodic month in days
KNOWN_NEW_MOON = datetime(2000, 1, 6, 18, 14)  # Known new moon reference (UTC)
# Average speed at which the Moon pulls ahead of the Sun, in degrees per day
MEAN_ELONGATION_SPEED = 360.0 / LUNAR_CYCLE_DAYS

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

# Element groupings
ELEMENTS = {
    "Fire": ["Aries", "Leo", "Sagittarius"],
    "Earth": ["Taurus", "Virgo", "Capricorn"],
    "Air": ["Gemini", "Libra", "Aquarius"],
    "Water": ["Cancer", "Scorpio", "Pisces"],
}

# Moon phase names and the Sun-Moon angles they cover. The four main phases are
# centred on their exact moment (new 0, first quarter 90, full 180, last
# quarter 270), so "New Moon" runs from 337.5 round to 22.5.
PHASE_WIDTH = 45.0
MOON_PHASES = [
    {"name": "New Moon", "angle_start": 337.5, "angle_end": 22.5, "emoji": "🌑"},
    {"name": "Waxing Crescent", "angle_start": 22.5, "angle_end": 67.5, "emoji": "🌒"},
    {"name": "First Quarter", "angle_start": 67.5, "angle_end": 112.5, "emoji": "🌓"},
    {"name": "Waxing Gibbous", "angle_start": 112.5, "angle_end": 157.5, "emoji": "🌔"},
    {"name": "Full Moon", "angle_start": 157.5, "angle_end": 202.5, "emoji": "🌕"},
    {"name": "Waning Gibbous", "angle_start": 202.5, "angle_end": 247.5, "emoji": "🌖"},
    {"name": "Last Quarter", "angle_start": 247.5, "angle_end": 292.5, "emoji": "🌗"},
    {"name": "Waning Crescent", "angle_start": 292.5, "angle_end": 337.5, "emoji": "🌘"},
]


def _as_utc(date: datetime) -> datetime:
    """A naive UTC datetime. Naive input is taken to be UTC already."""
    if date.tzinfo is not None:
        return date.astimezone(timezone.utc).replace(tzinfo=None)
    return date


def _now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _sun_moon_longitudes(date: datetime) -> Optional[Tuple[float, float]]:
    """Tropical longitudes of the Sun and Moon from Swiss Ephemeris, if available."""
    date = _as_utc(date)
    try:
        import swisseph as swe

        jd = swe.julday(
            date.year,
            date.month,
            date.day,
            date.hour + date.minute / 60.0 + date.second / 3600.0,
        )
        sun, _ = swe.calc_ut(jd, 0, 2)  # Sun + Swiss ephemeris flag
        moon, _ = swe.calc_ut(jd, 1, 2)  # Moon + Swiss ephemeris flag
        return sun[0] % 360.0, moon[0] % 360.0
    except Exception:
        return None


def _estimate_moon_longitude(date: datetime) -> float:
    """
    Estimate the Moon's tropical longitude (0-360).

    Prefer Swiss Ephemeris when available; otherwise fall back to a deterministic
    sidereal-month approximation so downstream consumers still receive a stable
    sign-degree estimate.
    """
    date = _as_utc(date)
    longitudes = _sun_moon_longitudes(date)
    if longitudes is not None:
        return longitudes[1]

    reference_date = datetime(2024, 1, 11, 0, 0)
    sidereal_month_days = 27.321661
    days_diff = (date - reference_date).total_seconds() / (24 * 3600)
    return ((days_diff / sidereal_month_days) * 360.0) % 360.0


def moon_phase_angle(date: datetime) -> float:
    """
    How far the Moon is ahead of the Sun, 0-360 (0 new, 90 first quarter,
    180 full, 270 last quarter).

    Uses the real Sun and Moon positions. Without Swiss Ephemeris it falls back
    to counting average lunar months from a known new moon, which can be several
    hours out.
    """
    date = _as_utc(date)
    longitudes = _sun_moon_longitudes(date)
    if longitudes is not None:
        sun, moon = longitudes
        return (moon - sun) % 360.0

    days_since = (date - KNOWN_NEW_MOON).total_seconds() / (24 * 3600)
    return ((days_since % LUNAR_CYCLE_DAYS) / LUNAR_CYCLE_DAYS) * 360.0


def next_phase_moment(
    target_angle: float, after: Optional[datetime] = None
) -> datetime:
    """
    The next moment (naive UTC) the Moon reaches `target_angle` ahead of the Sun:
    0 for the next New Moon, 180 for the next Full Moon.
    """
    start = _as_utc(after) if after is not None else _now_utc()
    days = ((target_angle - moon_phase_angle(start)) % 360.0) / MEAN_ELONGATION_SPEED
    moment = start + timedelta(days=days)
    # The Moon's real speed varies, so close in on the exact moment.
    for _ in range(8):
        error = (target_angle - moon_phase_angle(moment) + 180.0) % 360.0 - 180.0
        if abs(error) < 1e-4:
            break
        moment += timedelta(days=error / MEAN_ELONGATION_SPEED)
    return moment


# Ritual recommendations by phase
PHASE_RITUALS = {
    "New Moon": {
        "theme": "Planting Seeds",
        "energy": "Intention setting and new beginnings",
        "activities": [
            "Set intentions for the lunar cycle",
            "Start new projects",
            "Create a vision board",
            "Write down goals",
            "Meditate on desires",
        ],
        "avoid": [
            "Major launches (wait for waxing moon)",
            "Harvest activities",
            "Pushing for results",
        ],
        "crystals": ["Black Moonstone", "Labradorite", "Obsidian"],
        "colors": ["Black", "Dark Purple", "Silver"],
        "affirmation": "I plant seeds of intention that will blossom in divine timing.",
    },
    "Waxing Crescent": {
        "theme": "Building Momentum",
        "energy": "Faith and initial action",
        "activities": [
            "Take first steps toward goals",
            "Build on New Moon intentions",
            "Gather resources",
            "Network and connect",
            "Research and learn",
        ],
        "avoid": [
            "Giving up too early",
            "Doubting your path",
        ],
        "crystals": ["Citrine", "Green Aventurine", "Carnelian"],
        "colors": ["Light Green", "Yellow", "Orange"],
        "affirmation": "I take inspired action toward my dreams.",
    },
    "First Quarter": {
        "theme": "Overcoming Challenges",
        "energy": "Decision-making and commitment",
        "activities": [
            "Make important decisions",
            "Push through obstacles",
            "Reassess and adjust plans",
            "Take decisive action",
            "Strengthen resolve",
        ],
        "avoid": [
            "Procrastination",
            "Avoiding necessary confrontations",
        ],
        "crystals": ["Tiger's Eye", "Red Jasper", "Sunstone"],
        "colors": ["Red", "Orange", "Gold"],
        "affirmation": "I commit fully to my chosen path and overcome all obstacles.",
    },
    "Waxing Gibbous": {
        "theme": "Refinement",
        "energy": "Fine-tuning and perseverance",
        "activities": [
            "Refine and polish projects",
            "Make adjustments",
            "Analyze progress",
            "Trust the process",
            "Practice patience",
        ],
        "avoid": [
            "Perfectionism paralysis",
            "Last-minute major changes",
        ],
        "crystals": ["Amethyst", "Fluorite", "Lepidolite"],
        "colors": ["Purple", "Lavender", "Blue"],
        "affirmation": "I trust that my efforts are manifesting perfectly.",
    },
    "Full Moon": {
        "theme": "Culmination",
        "energy": "Manifestation, illumination, release",
        "activities": [
            "Celebrate achievements",
            "Release what no longer serves",
            "Charge crystals",
            "Full Moon ritual bathing",
            "Express gratitude",
            "Forgiveness work",
        ],
        "avoid": [
            "Starting new ventures",
            "Making impulsive decisions",
            "Emotional reactivity",
        ],
        "crystals": ["Clear Quartz", "Selenite", "Moonstone"],
        "colors": ["White", "Silver", "Iridescent"],
        "affirmation": "I celebrate my progress and release what no longer serves my highest good.",
    },
    "Waning Gibbous": {
        "theme": "Gratitude & Sharing",
        "energy": "Reflection and giving back",
        "activities": [
            "Share knowledge and wisdom",
            "Express gratitude",
            "Mentor others",
            "Reflect on lessons learned",
            "Give to charity",
        ],
        "avoid": [
            "Hoarding resources",
            "Ignoring lessons",
        ],
        "crystals": ["Rose Quartz", "Rhodonite", "Green Jade"],
        "colors": ["Pink", "Green", "Peach"],
        "affirmation": "I share my gifts generously and receive with gratitude.",
    },
    "Last Quarter": {
        "theme": "Release & Surrender",
        "energy": "Letting go and clearing",
        "activities": [
            "Release limiting beliefs",
            "Clear physical clutter",
            "Break bad habits",
            "Forgive and let go",
            "Cord-cutting rituals",
        ],
        "avoid": [
            "Starting new projects",
            "Clinging to the past",
        ],
        "crystals": ["Smoky Quartz", "Black Tourmaline", "Apache Tears"],
        "colors": ["Gray", "Brown", "Dark Blue"],
        "affirmation": "I release all that no longer serves my highest good.",
    },
    "Waning Crescent": {
        "theme": "Rest & Renewal",
        "energy": "Surrender and preparation",
        "activities": [
            "Rest and restore",
            "Dream work",
            "Meditation",
            "Prepare for the new cycle",
            "Journaling and reflection",
        ],
        "avoid": [
            "Overexertion",
            "Major decisions",
            "New commitments",
        ],
        "crystals": ["Howlite", "Blue Lace Agate", "Iolite"],
        "colors": ["Light Blue", "White", "Silver"],
        "affirmation": "I rest and restore, preparing for a new beginning.",
    },
}

# Sign-based ritual enhancements
SIGN_RITUAL_FOCUS = {
    "Aries": {
        "theme": "Action & Initiative",
        "focus": "Starting new ventures, physical vitality, courage",
        "body_area": "Head, face",
        "element_boost": "Light candles, work with fire energy",
    },
    "Taurus": {
        "theme": "Stability & Abundance",
        "focus": "Financial matters, sensory pleasures, self-worth",
        "body_area": "Throat, neck",
        "element_boost": "Ground outdoors, work with earth and plants",
    },
    "Gemini": {
        "theme": "Communication & Learning",
        "focus": "Writing, speaking, networking, siblings",
        "body_area": "Arms, hands, lungs",
        "element_boost": "Use incense, breathwork, affirmations",
    },
    "Cancer": {
        "theme": "Home & Nurturing",
        "focus": "Family, emotional healing, home improvements",
        "body_area": "Chest, stomach",
        "element_boost": "Moon water, baths, emotional release",
    },
    "Leo": {
        "theme": "Creativity & Self-Expression",
        "focus": "Creative projects, romance, children, joy",
        "body_area": "Heart, back",
        "element_boost": "Sunbathing, warm colors, creative arts",
    },
    "Virgo": {
        "theme": "Health & Service",
        "focus": "Daily routines, health habits, organization",
        "body_area": "Digestive system",
        "element_boost": "Herbal work, cleaning, practical service",
    },
    "Libra": {
        "theme": "Relationships & Balance",
        "focus": "Partnerships, beauty, justice, harmony",
        "body_area": "Kidneys, lower back",
        "element_boost": "Partner rituals, beautification, balance work",
    },
    "Scorpio": {
        "theme": "Transformation & Depth",
        "focus": "Shadow work, intimacy, shared resources",
        "body_area": "Reproductive organs",
        "element_boost": "Water rituals, deep meditation, release work",
    },
    "Sagittarius": {
        "theme": "Expansion & Adventure",
        "focus": "Travel, higher learning, beliefs, optimism",
        "body_area": "Hips, thighs",
        "element_boost": "Vision quests, philosophical study, outdoor rituals",
    },
    "Capricorn": {
        "theme": "Achievement & Structure",
        "focus": "Career, goals, discipline, authority",
        "body_area": "Bones, knees, skin",
        "element_boost": "Goal-setting, building, practical magic",
    },
    "Aquarius": {
        "theme": "Innovation & Community",
        "focus": "Friendships, technology, humanitarian causes",
        "body_area": "Ankles, circulation",
        "element_boost": "Group rituals, innovation, breaking patterns",
    },
    "Pisces": {
        "theme": "Spirituality & Dreams",
        "focus": "Intuition, dreams, artistic expression, healing",
        "body_area": "Feet",
        "element_boost": "Water rituals, dream work, meditation, music",
    },
}


def calculate_moon_phase(date: datetime = None) -> Dict:
    """
    Calculate the moon phase at `date` (now when omitted).
    Returns phase name, illumination percentage, and days until next phase.
    """
    date = _as_utc(date) if date is not None else _now_utc()

    # Angle of the Moon ahead of the Sun (0-360)
    phase_angle = moon_phase_angle(date)

    # Calculate illumination (0-100%)
    illumination = round((1 - math.cos(math.radians(phase_angle))) * 50, 1)

    # Each phase covers 45 degrees centred on its own point, so shift by half a
    # phase before counting.
    shifted = (phase_angle + PHASE_WIDTH / 2) % 360.0
    phase_info = MOON_PHASES[int(shifted // PHASE_WIDTH) % len(MOON_PHASES)]

    # Days into the current phase and days until the next, at average speed
    days_in_phase = (shifted % PHASE_WIDTH) / MEAN_ELONGATION_SPEED
    days_until_next = (PHASE_WIDTH - shifted % PHASE_WIDTH) / MEAN_ELONGATION_SPEED

    moon_longitude = _estimate_moon_longitude(date)
    moon_sign_index = int(moon_longitude / 30.0) % 12
    moon_sign = ZODIAC_ORDER[moon_sign_index]
    degrees_in_sign = round(moon_longitude % 30.0, 1)

    return {
        "phase_name": phase_info["name"],
        "phase": phase_info["name"],  # backward-compatible alias
        "emoji": phase_info["emoji"],
        "illumination": illumination,
        "phase_angle": round(phase_angle, 1),
        "days_in_phase": round(days_in_phase, 1),
        "days_until_next_phase": round(days_until_next, 1),
        "is_waxing": phase_angle < 180,
        "is_waning": phase_angle >= 180,
        "moon_sign": moon_sign,
        "moon_longitude": round(moon_longitude, 1),
        "degrees_in_sign": degrees_in_sign,
    }


def estimate_moon_sign(date: datetime = None) -> str:
    """
    Calculate the Moon's current zodiac sign using Swiss Ephemeris when available,
    falling back to a rough synodic-cycle approximation.
    """
    if date is None:
        date = _now_utc()

    moon_longitude = _estimate_moon_longitude(date)
    sign_index = int(moon_longitude / 30.0) % 12
    return ZODIAC_ORDER[sign_index]


_UPCOMING_EVENT_MEANING = {
    "New Moon": "set intentions and start fresh.",
    "Full Moon": "complete, release and celebrate.",
}


def get_upcoming_moon_events(
    days: int = 30, now: Optional[datetime] = None
) -> List[Dict]:
    """
    Get every New and Full Moon in the next N days, soonest first.
    Dates and times are UTC.
    """
    events = []
    now = _as_utc(now) if now is not None else _now_utc()

    for kind, target_angle, emoji in (
        ("New Moon", 0.0, "🌑"),
        ("Full Moon", 180.0, "🌕"),
    ):
        search_from = now
        for _ in range(6):  # more than enough for the 90-day maximum
            moment = next_phase_moment(target_angle, search_from)
            days_away = (moment - now).total_seconds() / (24 * 3600)
            if days_away > days:
                break
            sign = estimate_moon_sign(moment)
            events.append(
                {
                    "type": kind,
                    "date": moment.strftime("%Y-%m-%d"),
                    "datetime": moment.replace(tzinfo=timezone.utc).isoformat(
                        timespec="minutes"
                    ),
                    "emoji": emoji,
                    "days_away": round(days_away, 1),
                    "sign": sign,
                    # The iOS app requires phase and description on every event.
                    "phase": kind,
                    "description": (
                        f"{kind} in {sign}: {_UPCOMING_EVENT_MEANING[kind]}"
                    ),
                }
            )
            search_from = moment + timedelta(days=1)

    # Sort by days away
    events.sort(key=lambda x: x["days_away"])

    return events


def get_personalized_ritual(
    phase_name: str,
    moon_sign: str,
    natal_chart: Optional[Dict] = None,
    personal_day: Optional[int] = None,
    lang: str = "en",
) -> Dict:
    """
    Generate personalized ritual recommendations based on:
    - Current Moon phase
    - Moon's sign
    - Natal chart (if provided)
    - Personal day number (if provided)
    """
    phase_ritual = PHASE_RITUALS.get(phase_name, PHASE_RITUALS["New Moon"])
    sign_focus = SIGN_RITUAL_FOCUS.get(moon_sign, SIGN_RITUAL_FOCUS["Aries"])

    # Localize Phase Ritual
    phase_key_base = f"moon_phase_{phase_name.lower().replace(' ', '_')}"

    phase_theme_trans = get_translation(lang, f"{phase_key_base}_theme")
    phase_theme = phase_theme_trans[0] if phase_theme_trans else phase_ritual["theme"]

    phase_energy_trans = get_translation(lang, f"{phase_key_base}_energy")
    phase_energy = (
        phase_energy_trans[0] if phase_energy_trans else phase_ritual["energy"]
    )

    phase_affirmation_trans = get_translation(lang, f"{phase_key_base}_affirmation")
    phase_affirmation = (
        phase_affirmation_trans[0]
        if phase_affirmation_trans
        else phase_ritual["affirmation"]
    )

    # Localize Sign Focus
    sign_key_base = f"moon_sign_{moon_sign.lower()}"

    sign_theme_trans = get_translation(lang, f"{sign_key_base}_theme")
    sign_theme = sign_theme_trans[0] if sign_theme_trans else sign_focus["theme"]

    sign_focus_desc_trans = get_translation(lang, f"{sign_key_base}_focus")
    sign_focus_desc = (
        sign_focus_desc_trans[0] if sign_focus_desc_trans else sign_focus["focus"]
    )

    sign_element_trans = get_translation(lang, f"{sign_key_base}_element")
    sign_element = (
        sign_element_trans[0] if sign_element_trans else sign_focus["element_boost"]
    )

    sign_body_trans = get_translation(lang, f"{sign_key_base}_body")
    sign_body = sign_body_trans[0] if sign_body_trans else sign_focus["body_area"]

    # Combine phase and sign recommendations
    ritual = {
        "phase": phase_name,
        "moon_sign": moon_sign,
        "theme": f"{phase_theme} in {sign_theme}",
        "energy": phase_energy,
        "sign_focus": sign_focus_desc,
        "activities": phase_ritual["activities"][:4],
        # One line of text: the iOS app decodes avoid as a String.
        "avoid": ", ".join(phase_ritual["avoid"]),
        "element_boost": sign_element,
        "body_focus": sign_body,
        "crystals": phase_ritual["crystals"],
        "colors": phase_ritual["colors"],
        "affirmation": phase_affirmation,
    }

    # Add personalized natal insights if available
    if natal_chart:
        natal_moon = next(
            (p for p in natal_chart.get("planets", []) if p["name"] == "Moon"), None
        )
        if natal_moon:
            natal_moon_sign = natal_moon.get("sign", "")
            if natal_moon_sign == moon_sign:
                insight_trans = get_translation(lang, "moon_insight_return")
                ritual["natal_insight"] = (
                    insight_trans[0]
                    if insight_trans
                    else "🌙 Lunar Return: Moon returns to your natal sign - heightened emotional awareness"
                )
            elif natal_moon_sign in ELEMENTS.get(_get_element(moon_sign), []):
                insight_trans = get_translation(lang, "moon_insight_trine")
                ritual["natal_insight"] = (
                    insight_trans[0]
                    if insight_trans
                    else "Moon trines your natal Moon - harmonious emotional energy"
                )

    # Add numerology insight if personal day provided
    if personal_day:
        pd_key = f"moon_pd_{personal_day}"
        pd_trans = get_translation(lang, pd_key)

        if pd_trans:
            ritual["numerology_insight"] = pd_trans[0]
        else:
            day_insights = {
                1: "Amplify leadership in your ritual",
                2: "Include a partner or focus on balance",
                3: "Add creative expression to your practice",
                4: "Structure your ritual carefully",
                5: "Embrace spontaneity in your practice",
                6: "Include family or loved ones",
                7: "Deepen meditation and introspection",
                8: "Focus on abundance and manifestation",
                9: "Include release and forgiveness work",
            }
            ritual["numerology_insight"] = day_insights.get(
                personal_day, "Trust your intuition"
            )

    return ritual


def _get_element(sign: str) -> str:
    """Get element for a zodiac sign."""
    for element, signs in ELEMENTS.items():
        if sign in signs:
            return element
    return "Fire"


def get_moon_phase_summary(
    natal_chart: Optional[Dict] = None,
    numerology: Optional[Dict] = None,
    lang: str = "en",
) -> Dict:
    """
    Get complete moon phase summary with rituals for current phase.
    """
    now = _now_utc()
    phase = calculate_moon_phase(now)
    moon_sign = estimate_moon_sign(now)
    upcoming = get_upcoming_moon_events(30)

    # Get personal day if numerology provided
    personal_day = None
    if numerology:
        personal_day = (
            numerology.get("cycles", {}).get("personal_day", {}).get("number")
        )

    ritual = get_personalized_ritual(
        phase["phase_name"],
        moon_sign,
        natal_chart,
        personal_day,
        lang=lang,
    )

    return {
        "current_phase": phase,
        "moon_sign": moon_sign,
        "ritual": ritual,
        "upcoming_events": upcoming,
    }
