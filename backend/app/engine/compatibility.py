"""Compatibility calculations for astrology and numerology - Pro Level."""

from datetime import datetime
from typing import Dict, Optional

from .synastry_score import sign_of, synastry_aspects, synastry_score
from ..interpretation.translations import get_translation
from .astrology import get_element, get_zodiac_sign
from .constants import reduce_number
from .moon_phases import estimate_moon_sign
from .numerology import calculate_life_path_number
from .numerology_extended import calculate_expression_number, calculate_soul_urge_number

# Modality mapping (Cardinal, Fixed, Mutable)
MODALITY_MAP = {
    "Aries": "Cardinal",
    "Cancer": "Cardinal",
    "Libra": "Cardinal",
    "Capricorn": "Cardinal",
    "Taurus": "Fixed",
    "Leo": "Fixed",
    "Scorpio": "Fixed",
    "Aquarius": "Fixed",
    "Gemini": "Mutable",
    "Virgo": "Mutable",
    "Sagittarius": "Mutable",
    "Pisces": "Mutable",
}

# Modality compatibility scores
MODALITY_COMPAT = {
    ("Cardinal", "Cardinal"): {
        "score": 70,
        "desc": "Two leaders - dynamic but competitive.",
    },
    ("Cardinal", "Fixed"): {
        "score": 65,
        "desc": "Initiator meets sustainer - power struggles possible.",
    },
    ("Cardinal", "Mutable"): {
        "score": 85,
        "desc": "Leader meets adapter - natural flow.",
    },
    ("Fixed", "Fixed"): {"score": 75, "desc": "Stable but stubborn - loyalty is key."},
    ("Fixed", "Mutable"): {
        "score": 80,
        "desc": "Anchor meets flexibility - balanced dynamic.",
    },
    ("Mutable", "Mutable"): {
        "score": 70,
        "desc": "Both adaptable - may lack direction.",
    },
}

# Venus approximate offsets from Sun (in zodiac positions, simplified)
# Venus is typically within 2 signs of Sun
VENUS_OFFSET_PATTERN = [0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1]  # 12 month pattern

# Element compatibility matrix
ELEMENT_COMPAT = {
    ("Fire", "Fire"): {
        "score": 80,
        "desc": "Passionate and dynamic, but watch for power struggles.",
    },
    ("Fire", "Air"): {
        "score": 90,
        "desc": "Exciting combination! Air fans Fire's flames.",
    },
    ("Fire", "Earth"): {
        "score": 50,
        "desc": "Different paces. Fire inspires, Earth grounds.",
    },
    ("Fire", "Water"): {
        "score": 40,
        "desc": "Steam or sizzle? Emotional intensity ahead.",
    },
    ("Air", "Air"): {
        "score": 75,
        "desc": "Intellectual connection, but may lack grounding.",
    },
    ("Air", "Earth"): {
        "score": 55,
        "desc": "Head vs. heart. Needs patience and compromise.",
    },
    ("Air", "Water"): {
        "score": 60,
        "desc": "Creative potential if emotions are honored.",
    },
    ("Earth", "Earth"): {
        "score": 85,
        "desc": "Stable and reliable. Build something lasting.",
    },
    ("Earth", "Water"): {
        "score": 90,
        "desc": "Nurturing and supportive. Natural harmony.",
    },
    ("Water", "Water"): {
        "score": 80,
        "desc": "Deep emotional bond. Watch for overwhelm.",
    },
}

# Life Path compatibility
LIFE_PATH_COMPAT = {
    (1, 1): {
        "harmony": 70,
        "friction": "Power struggles",
        "advice": "Take turns leading.",
    },
    (1, 2): {
        "harmony": 85,
        "friction": "Independence vs. togetherness",
        "advice": "Balance autonomy with partnership.",
    },
    (1, 3): {
        "harmony": 90,
        "friction": "Focus differences",
        "advice": "Combine leadership with creativity.",
    },
    (1, 5): {
        "harmony": 95,
        "friction": "Restlessness",
        "advice": "Adventure together.",
    },
    (2, 2): {
        "harmony": 85,
        "friction": "Over-sensitivity",
        "advice": "Communicate feelings openly.",
    },
    (2, 6): {
        "harmony": 95,
        "friction": "Dependency",
        "advice": "Nurture each other equally.",
    },
    (3, 3): {
        "harmony": 80,
        "friction": "Scattered energy",
        "advice": "Focus your creative powers.",
    },
    (3, 5): {
        "harmony": 90,
        "friction": "Commitment fears",
        "advice": "Keep things exciting but stable.",
    },
    (4, 4): {
        "harmony": 80,
        "friction": "Rigidity",
        "advice": "Allow flexibility in routines.",
    },
    (4, 8): {
        "harmony": 95,
        "friction": "Workaholism",
        "advice": "Build empire, but make time for each other.",
    },
    (5, 5): {
        "harmony": 85,
        "friction": "Lack of stability",
        "advice": "Create some grounding rituals.",
    },
    (6, 6): {"harmony": 90, "friction": "Over-giving", "advice": "Remember self-care."},
    (7, 7): {
        "harmony": 85,
        "friction": "Isolation",
        "advice": "Share your inner worlds.",
    },
    (8, 8): {
        "harmony": 80,
        "friction": "Competition",
        "advice": "Collaborate, don't compete.",
    },
    (9, 9): {
        "harmony": 90,
        "friction": "Idealism",
        "advice": "Ground your visions in reality.",
    },
}

RELATIONSHIP_TEXTS = {
    "romantic": {
        "frame": "romantic partnership",
        "focus": "love, intimacy, long-term potential",
    },
    "friend": {"frame": "friendship", "focus": "trust, fun, mutual support"},
    "family": {
        "frame": "family bond",
        "focus": "understanding, acceptance, shared history",
    },
    "business": {
        "frame": "business partnership",
        "focus": "collaboration, strengths, professional synergy",
    },
}

# The apps and the friends list use other words for the same kinds.
RELATIONSHIP_ALIASES = {
    "friendship": "friend",
    "friends": "friend",
    "platonic": "friend",
    "professional": "business",
    "work": "business",
    "colleague": "business",
    "partner": "romantic",
    "romance": "romantic",
}


def normalize_relationship_type(relationship_type: Optional[str]) -> str:
    """One of romantic, friend, family or business."""
    kind = (relationship_type or "romantic").strip().lower()
    kind = RELATIONSHIP_ALIASES.get(kind, kind)
    return kind if kind in RELATIONSHIP_TEXTS else "romantic"


def get_element_compat(e1: str, e2: str, lang: str = "en") -> Dict:
    """Get element compatibility data."""
    key = tuple(sorted([e1, e2]))
    if key[0] == key[1]:
        key = (e1, e2)

    # Try translation first
    trans_key = f"compat_element_{key[0].lower()}_{key[1].lower()}"
    trans = get_translation(lang, trans_key)

    default_data = ELEMENT_COMPAT.get(
        key, {"score": 65, "desc": "Unique combination with growth potential."}
    )

    if trans:
        # Assuming translation returns [desc]
        return {"score": default_data["score"], "desc": trans[0]}

    return default_data


def get_modality(sign: str) -> str:
    """Get modality for a zodiac sign."""
    return MODALITY_MAP.get(sign, "Mutable")


def get_modality_compat(sign1: str, sign2: str) -> Dict:
    """Get modality compatibility between two signs."""
    mod1 = get_modality(sign1)
    mod2 = get_modality(sign2)

    key = tuple(sorted([mod1, mod2]))
    if key[0] == key[1]:
        key = (mod1, mod2)

    return MODALITY_COMPAT.get(key, {"score": 70, "desc": "Balanced dynamic."})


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


def _swe_planet_sign(dob: str, planet_const: int) -> Optional[str]:
    """Compute a planet's zodiac sign via Swiss Ephemeris (noon UTC when no time given)."""
    try:
        import swisseph as swe

        d = datetime.fromisoformat(dob)
        hour = float(d.hour) if (d.hour or d.minute) else 12.0
        jd = swe.julday(d.year, d.month, d.day, hour)
        result, _ = swe.calc_ut(jd, planet_const)
        return ZODIAC_ORDER[int(result[0] % 360.0 // 30) % 12]
    except Exception:
        return None


def estimate_venus_sign(dob: str) -> str:
    """
    Calculate Venus sign using Swiss Ephemeris with fallback to approximation.
    Venus can be up to ±2 signs from the Sun; swisseph gives the real position.
    """
    real = _swe_planet_sign(dob, 3)  # swe.VENUS = 3
    if real:
        return real
    # Fallback: approximate from Sun sign + month-based offset
    date = datetime.fromisoformat(dob)
    sun_sign = get_zodiac_sign(dob)
    sun_idx = ZODIAC_ORDER.index(sun_sign) if sun_sign in ZODIAC_ORDER else 0
    offset = VENUS_OFFSET_PATTERN[date.month - 1]
    return ZODIAC_ORDER[(sun_idx + offset) % 12]


def get_venus_compat(
    dob1: str, dob2: str, venus1: Optional[str] = None, venus2: Optional[str] = None
) -> Dict:
    """Get Venus sign compatibility (love style harmony)."""
    venus1 = venus1 or estimate_venus_sign(dob1)
    venus2 = venus2 or estimate_venus_sign(dob2)

    elem1 = get_element(venus1)
    elem2 = get_element(venus2)

    # Element-based Venus compatibility
    if elem1 == elem2:
        score = 85
        desc = f"Venus in {venus1} & {venus2}: Similar love languages."
    elif (elem1 in ["Fire", "Air"] and elem2 in ["Fire", "Air"]) or (
        elem1 in ["Earth", "Water"] and elem2 in ["Earth", "Water"]
    ):
        score = 80
        desc = f"Venus in {venus1} & {venus2}: Complementary romantic styles."
    else:
        score = 65
        desc = f"Venus in {venus1} & {venus2}: Different love languages - growth opportunity."

    return {
        "score": score,
        "desc": desc,
        "venus1": venus1,
        "venus2": venus2,
    }


def get_moon_sign_compat(
    dob1: str, dob2: str, moon1: Optional[str] = None, moon2: Optional[str] = None
) -> Dict:
    """Get Moon sign compatibility (emotional connection)."""
    # Default to noon when DOB has no time component — reduces Moon sign boundary errors
    _d1 = datetime.fromisoformat(dob1)
    _d2 = datetime.fromisoformat(dob2)
    date1 = _d1.replace(hour=12) if _d1.hour == 0 and _d1.minute == 0 else _d1
    date2 = _d2.replace(hour=12) if _d2.hour == 0 and _d2.minute == 0 else _d2

    moon1 = moon1 or estimate_moon_sign(date1)
    moon2 = moon2 or estimate_moon_sign(date2)

    elem1 = get_element(moon1)
    elem2 = get_element(moon2)

    # Moon compatibility scoring
    if moon1 == moon2:
        score = 95
        desc = f"Both Moons in {moon1}: Deep emotional understanding."
    elif elem1 == elem2:
        score = 88
        desc = f"Moon in {moon1} & {moon2}: Natural emotional harmony."
    elif elem1 in ["Water", "Earth"] and elem2 in ["Water", "Earth"]:
        score = 82
        desc = f"Moon in {moon1} & {moon2}: Nurturing emotional bond."
    elif elem1 in ["Fire", "Air"] and elem2 in ["Fire", "Air"]:
        score = 78
        desc = f"Moon in {moon1} & {moon2}: Exciting emotional dynamic."
    else:
        score = 65
        desc = f"Moon in {moon1} & {moon2}: Different emotional needs - opportunity for growth."

    return {
        "score": score,
        "desc": desc,
        "moon1": moon1,
        "moon2": moon2,
    }


def get_life_path_compat(lp1: int, lp2: int, lang: str = "en") -> Dict:
    """Get Life Path compatibility data."""
    # Master numbers look up as their root: 11 -> 2, 22 -> 4, 33 -> 6.
    lp1_r = reduce_number(lp1, keep_master=False)
    lp2_r = reduce_number(lp2, keep_master=False)

    key = tuple(sorted([lp1_r, lp2_r]))
    if key[0] == key[1]:
        key = (lp1_r, lp2_r)

    default = LIFE_PATH_COMPAT.get(
        key,
        {
            "harmony": 70,
            "friction": "Different approaches",
            "advice": "Appreciate your differences.",
        },
    )

    if lang != "en":
        friction_key = f"compat_lp_{key[0]}_{key[1]}_friction"
        advice_key = f"compat_lp_{key[0]}_{key[1]}_advice"

        friction = get_translation(lang, friction_key)
        advice = get_translation(lang, advice_key)

        if friction:
            default = default.copy()
            default["friction"] = friction[0]
        if advice:
            if "friction" not in default:
                default = default.copy()  # Ensure copy if not already
            default["advice"] = advice[0]

    return default


def calculate_astro_compatibility(
    dob1: str,
    dob2: str,
    lang: str = "en",
    sign1: Optional[str] = None,
    sign2: Optional[str] = None,
) -> Dict:
    """Calculate astrology-based compatibility."""
    sign1 = sign1 or get_zodiac_sign(dob1)
    sign2 = sign2 or get_zodiac_sign(dob2)
    elem1 = get_element(sign1)
    elem2 = get_element(sign2)

    compat = get_element_compat(elem1, elem2, lang)

    # Localize strengths
    if lang != "en":
        s1_key = (
            "compat_strength_same_element"
            if elem1 == elem2
            else "compat_strength_diff_element"
        )
        s1_trans = get_translation(lang, s1_key)
        s1 = (
            s1_trans[0].format(elem1=elem1, elem2=elem2, element=elem1)
            if s1_trans
            else (
                f"Both share {elem1} qualities"
                if elem1 == elem2
                else f"{elem1} and {elem2} can balance each other"
            )
        )

        s2_trans = get_translation(lang, "compat_strength_sign1")
        s2 = (
            s2_trans[0].format(sign=sign1)
            if s2_trans
            else f"{sign1} brings unique perspective"
        )

        s3_trans = get_translation(lang, "compat_strength_sign2")
        s3 = (
            s3_trans[0].format(sign=sign2)
            if s3_trans
            else f"{sign2} offers complementary energy"
        )
    else:
        s1 = (
            f"Both share {elem1} qualities"
            if elem1 == elem2
            else f"{elem1} and {elem2} can balance each other"
        )
        s2 = f"{sign1} brings unique perspective"
        s3 = f"{sign2} offers complementary energy"

    return {
        "person1": {"sign": sign1, "element": elem1},
        "person2": {"sign": sign2, "element": elem2},
        "score": compat["score"],
        "element_harmony": compat["desc"],
        "strengths": [s1, s2, s3],
    }


def calculate_numerology_compatibility(
    name1: str, dob1: str, name2: str, dob2: str, lang: str = "en"
) -> Dict:
    """Calculate numerology-based compatibility."""
    lp1 = calculate_life_path_number(dob1)
    lp2 = calculate_life_path_number(dob2)
    expr1 = calculate_expression_number(name1)
    expr2 = calculate_expression_number(name2)
    soul1 = calculate_soul_urge_number(name1)
    soul2 = calculate_soul_urge_number(name2)

    lp_compat = get_life_path_compat(lp1, lp2, lang)

    # Soul Urge compatibility (emotional/heart connection)
    soul_match = 100 - abs(soul1 - soul2) * 10 if soul1 != soul2 else 95

    summary_trans = get_translation(lang, "compat_num_summary")
    summary = (
        summary_trans[0].format(lp1=lp1, lp2=lp2, harmony=lp_compat["harmony"])
        if summary_trans
        else f"Life Paths {lp1} and {lp2} create a {lp_compat['harmony']}% harmony match."
    )

    return {
        "person1": {"life_path": lp1, "expression": expr1, "soul_urge": soul1},
        "person2": {"life_path": lp2, "expression": expr2, "soul_urge": soul2},
        "life_path_harmony": lp_compat["harmony"],
        "potential_friction": lp_compat["friction"],
        "advice": lp_compat["advice"],
        "soul_connection": min(100, max(50, soul_match)),
        "summary": summary,
    }


def calculate_combined_compatibility(
    name1: str,
    dob1: str,
    name2: str,
    dob2: str,
    relationship_type: str = "romantic",
    lang: str = "en",
    positions1: Optional[Dict[str, float]] = None,
    positions2: Optional[Dict[str, float]] = None,
) -> Dict:
    """
    Calculate full combined compatibility report - PRO LEVEL.

    With both people's planet positions, signs come from the real planets and
    the aspects between the two charts carry 30% of the score (element 10%,
    modality 5%, Moon 15%, Venus 10%, Life Path 20%, Soul Urge 10%).

    Scoring weights (total 100%):
    - Element Harmony (Sun signs): 20%
    - Modality Match: 15%
    - Moon Sign Compatibility: 20% (emotional connection)
    - Venus Compatibility: 15% (love style)
    - Life Path Harmony: 20%
    - Soul Urge Connection: 10%
    """

    def _sign(positions, body):
        return sign_of(positions[body]) if positions and body in positions else None

    have_charts = bool(positions1 and positions2)
    sign1 = _sign(positions1, "Sun") or get_zodiac_sign(dob1)
    sign2 = _sign(positions2, "Sun") or get_zodiac_sign(dob2)

    # Get base astro and numerology data
    astro = calculate_astro_compatibility(dob1, dob2, lang, sign1=sign1, sign2=sign2)
    numerology = calculate_numerology_compatibility(name1, dob1, name2, dob2, lang)

    modality_compat = get_modality_compat(sign1, sign2)
    moon_compat = get_moon_sign_compat(
        dob1, dob2, _sign(positions1, "Moon"), _sign(positions2, "Moon")
    )
    venus_compat = get_venus_compat(
        dob1, dob2, _sign(positions1, "Venus"), _sign(positions2, "Venus")
    )
    cross_aspects = synastry_aspects(positions1, positions2) if have_charts else []
    chart_score = synastry_score(cross_aspects) if have_charts else None

    # Localize relationship context
    relationship_kind = normalize_relationship_type(relationship_type)
    rel_context = RELATIONSHIP_TEXTS[relationship_kind]

    frame = rel_context["frame"]
    focus = rel_context["focus"]

    if lang != "en":
        frame_trans = get_translation(lang, f"compat_rel_frame_{relationship_kind}")
        focus_trans = get_translation(lang, f"compat_rel_focus_{relationship_kind}")
        if frame_trans:
            frame = frame_trans[0]
        if focus_trans:
            focus = focus_trans[0]

    if have_charts:
        weights = {
            "chart": 0.30,
            "element": 0.10,
            "modality": 0.05,
            "moon": 0.15,
            "venus": 0.10,
            "life_path": 0.20,
            "soul": 0.10,
        }
    else:
        weights = {
            "chart": 0.0,
            "element": 0.20,
            "modality": 0.15,
            "moon": 0.20,
            "venus": 0.15,
            "life_path": 0.20,
            "soul": 0.10,
        }
    combined_score = int(
        (chart_score or 0) * weights["chart"]
        + astro["score"] * weights["element"]
        + modality_compat["score"] * weights["modality"]
        + moon_compat["score"] * weights["moon"]
        + venus_compat["score"] * weights["venus"]
        + numerology["life_path_harmony"] * weights["life_path"]
        + numerology["soul_connection"] * weights["soul"]
    )

    def _pct(key):
        return f"{round(weights[key] * 100)}%"

    # Generate advice based on relationship type
    if combined_score >= 85:
        key = "compat_overall_excellent"
        default = f"Excellent {frame}! Natural harmony."
    elif combined_score >= 70:
        key = "compat_overall_strong"
        default = f"Strong {frame} with room to grow."
    elif combined_score >= 55:
        key = "compat_overall_workable"
        default = f"Workable {frame} requiring conscious effort."
    else:
        key = "compat_overall_challenging"
        default = f"Challenging {frame}, but growth potential exists."

    overall_trans = get_translation(lang, key)
    overall = overall_trans[0].format(frame=frame) if overall_trans else default

    # Localize top advice
    ta2_trans = get_translation(lang, "compat_advice_leverage")
    ta2 = (
        ta2_trans[0].format(
            e1=astro["person1"]["element"], e2=astro["person2"]["element"]
        )
        if ta2_trans
        else f"Leverage your {astro['person1']['element']}-{astro['person2']['element']} dynamic"
    )

    ta3_trans = get_translation(lang, "compat_advice_communicate")
    ta3 = ta3_trans[0] if ta3_trans else "Communicate openly about differences"

    return {
        "relationship_type": relationship_type,
        "combined_score": combined_score,
        "overall_assessment": overall,
        # Pro-level breakdown
        "score_breakdown": {
            "element_harmony": {
                "score": astro["score"],
                "weight": _pct("element"),
                "desc": astro["element_harmony"],
            },
            "modality_match": {
                "score": modality_compat["score"],
                "weight": _pct("modality"),
                "desc": modality_compat["desc"],
            },
            "moon_connection": {
                "score": moon_compat["score"],
                "weight": _pct("moon"),
                "desc": moon_compat["desc"],
                "moon1": moon_compat["moon1"],
                "moon2": moon_compat["moon2"],
            },
            "venus_harmony": {
                "score": venus_compat["score"],
                "weight": _pct("venus"),
                "desc": venus_compat["desc"],
                "venus1": venus_compat["venus1"],
                "venus2": venus_compat["venus2"],
            },
            "life_path": {
                "score": numerology["life_path_harmony"],
                "weight": _pct("life_path"),
            },
            "soul_urge": {
                "score": numerology["soul_connection"],
                "weight": _pct("soul"),
            },
            **(
                {
                    "chart_connection": {
                        "score": chart_score,
                        "weight": _pct("chart"),
                        "aspects": cross_aspects[:8],
                    }
                }
                if have_charts
                else {}
            ),
        },
        "astrology": {
            **astro,
            "modality1": get_modality(sign1),
            "modality2": get_modality(sign2),
        },
        "numerology": numerology,
        "focus_areas": focus,
        "top_advice": [
            numerology["advice"],
            ta2,
            ta3,
        ],
    }
