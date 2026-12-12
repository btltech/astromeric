"""
Synastry scoring: the aspects between two people's charts.

Co-Star, The Pattern and TimePassages judge compatibility from how each
person's planets aspect the other's, not from sign labels alone. Planet
positions need only the moment of birth: the birth time in the birth timezone
(midday if unknown). The Ascendant is added when the time and place are known.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

BODIES: Tuple[Tuple[str, int], ...] = (
    ("Sun", 0),
    ("Moon", 1),
    ("Mercury", 2),
    ("Venus", 3),
    ("Mars", 4),
    ("Jupiter", 5),
    ("Saturn", 6),
)
SIGNS = [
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
ASPECTS = (
    (0.0, "conjunction", 8.0),
    (60.0, "sextile", 4.0),
    (90.0, "square", 7.0),
    (120.0, "trine", 7.0),
    (180.0, "opposition", 8.0),
)
LUMINARY_BONUS = 2.0

# How much each contact matters in a relationship (order-free pairs).
_PAIR_WEIGHTS = {
    frozenset(["Sun", "Moon"]): 3.0,
    frozenset(["Venus", "Mars"]): 3.0,
    frozenset(["Moon"]): 2.5,
    frozenset(["Moon", "Venus"]): 2.5,
    frozenset(["Sun", "Venus"]): 2.0,
    frozenset(["Ascendant", "Sun"]): 2.0,
    frozenset(["Ascendant", "Moon"]): 2.0,
    frozenset(["Ascendant", "Venus"]): 2.0,
    frozenset(["Saturn", "Sun"]): 2.0,
    frozenset(["Saturn", "Moon"]): 2.0,
    frozenset(["Saturn", "Venus"]): 2.0,
    frozenset(["Sun"]): 1.5,
    frozenset(["Venus"]): 1.5,
    frozenset(["Mercury"]): 1.5,
    frozenset(["Moon", "Mars"]): 1.5,
    frozenset(["Sun", "Mars"]): 1.5,
    frozenset(["Jupiter", "Sun"]): 1.5,
    frozenset(["Jupiter", "Moon"]): 1.5,
    frozenset(["Jupiter", "Venus"]): 1.5,
    frozenset(["Mercury", "Moon"]): 1.2,
    frozenset(["Mercury", "Sun"]): 1.2,
}
_DEFAULT_WEIGHT = 0.6
_HARD_PLANETS = {"Mars", "Saturn"}
# Typical total over 1,500 random pairs, and its spread.
_TYPICAL_TOTAL = 6.5
_SPREAD = 6.0

# What each contact means when it flows, and when it grinds.
_THEMES = {
    frozenset(["Sun", "Moon"]): (
        "a classic sign of mutual understanding",
        "needs that pull in different directions",
    ),
    frozenset(["Venus", "Mars"]): (
        "strong physical and romantic chemistry",
        "strong attraction with some push and pull",
    ),
    frozenset(["Moon"]): (
        "emotional rhythms that fall into step",
        "emotional rhythms that take adjusting to",
    ),
    frozenset(["Moon", "Venus"]): (
        "tenderness and affection",
        "affection that can feel out of sync",
    ),
    frozenset(["Sun", "Venus"]): (
        "warmth and admiration",
        "admiration, with different tastes",
    ),
    frozenset(["Saturn", "Sun"]): (
        "steady commitment and respect",
        "commitment that can feel heavy",
    ),
    frozenset(["Saturn", "Moon"]): (
        "loyalty and emotional security",
        "loyalty that can feel restrictive",
    ),
    frozenset(["Saturn", "Venus"]): (
        "staying power and devotion",
        "affection held back by caution",
    ),
    frozenset(["Mercury"]): (
        "talking and thinking in step",
        "misunderstandings that need patience",
    ),
    frozenset(["Jupiter", "Sun"]): (
        "encouragement and growth",
        "big promises that can overreach",
    ),
    frozenset(["Jupiter", "Venus"]): (
        "generosity and fun",
        "indulgence that can tip into excess",
    ),
    frozenset(["Ascendant", "Sun"]): (
        "an instant sense of recognition",
        "strong presences that can clash in style",
    ),
    frozenset(["Ascendant", "Venus"]): (
        "easy attraction",
        "attraction, with different styles",
    ),
    frozenset(["Ascendant", "Moon"]): (
        "feeling at home with each other",
        "moods that rub against each other's manner",
    ),
    frozenset(["Sun", "Mars"]): (
        "energy that spurs each other on",
        "energy that can spark or clash",
    ),
    frozenset(["Moon", "Mars"]): (
        "passion and protective energy",
        "passion, and quick tempers",
    ),
    frozenset(["Mars"]): (
        "matching drive that pulls together",
        "matching drive that can turn competitive",
    ),
    frozenset(["Mercury", "Mars"]): (
        "lively, stimulating debate",
        "debate that can get sharp",
    ),
    frozenset(["Jupiter", "Moon"]): (
        "generous emotional support",
        "emotional generosity that can overpromise",
    ),
    frozenset(["Mercury", "Moon"]): (
        "talking about feelings with ease",
        "head and heart speaking different languages",
    ),
    frozenset(["Mercury", "Sun"]): (
        "understanding each other's ideas",
        "ideas that can talk past each other",
    ),
    frozenset(["Sun"]): (
        "core selves that recognise each other",
        "core selves with different priorities",
    ),
    frozenset(["Venus"]): (
        "shared tastes and values",
        "different tastes and values",
    ),
}


def _instant(person: Dict) -> Optional[datetime]:
    dob = str(person.get("date_of_birth") or "")[:10]
    if not dob:
        return None
    raw_time = str(person.get("time_of_birth") or "12:00")
    try:
        parts = [int(x) for x in raw_time.split(":")[:2]]
        hour, minute = parts[0], parts[1] if len(parts) > 1 else 0
    except (ValueError, IndexError):
        hour, minute = 12, 0
    try:
        tz = ZoneInfo(person.get("timezone") or "UTC")
    except Exception:
        tz = timezone.utc
    try:
        local = datetime.fromisoformat(dob).replace(hour=hour, minute=minute, tzinfo=tz)
    except ValueError:
        return None
    return local.astimezone(timezone.utc)


def synastry_positions(person: Dict) -> Optional[Dict[str, float]]:
    """Ecliptic longitudes of the personal planets (and the Ascendant if known)."""
    try:
        import swisseph as swe
    except ImportError:
        return None
    moment = _instant(person)
    if moment is None:
        return None
    jd = swe.julday(
        moment.year, moment.month, moment.day, moment.hour + moment.minute / 60
    )
    positions = {name: swe.calc_ut(jd, body)[0][0] % 360 for name, body in BODIES}
    lat, lon = person.get("latitude"), person.get("longitude")
    has_place = lat is not None and lon is not None and (lat, lon) != (0.0, 0.0)
    if person.get("time_of_birth") and has_place:
        try:
            positions["Ascendant"] = swe.houses(jd, float(lat), float(lon), b"P")[1][0]
        except Exception:
            pass
    return positions


def sign_of(longitude: float) -> str:
    return SIGNS[int(longitude % 360 // 30) % 12]


def _quality(a: str, b: str, aspect: str) -> float:
    pair = {a, b}
    if aspect == "trine":
        return 1.0
    if aspect == "sextile":
        return 0.8
    if aspect == "conjunction":
        if pair == {"Venus", "Mars"} or not pair & _HARD_PLANETS:
            return 0.9
        return 0.2
    if pair == {"Venus", "Mars"}:  # tension that reads as attraction
        return 0.3
    return -0.3 if aspect == "opposition" else -0.7


def synastry_aspects(
    positions_a: Dict[str, float], positions_b: Dict[str, float]
) -> List[Dict]:
    """Every major aspect from one person's points to the other's."""
    found = []
    for a, lon_a in positions_a.items():
        for b, lon_b in positions_b.items():
            if a == "Ascendant" and b == "Ascendant":
                continue
            diff = abs((lon_a - lon_b + 180) % 360 - 180)
            for angle, aspect, orb in ASPECTS:
                max_orb = orb + (LUMINARY_BONUS if {a, b} & {"Sun", "Moon"} else 0)
                gap = abs(diff - angle)
                if gap <= max_orb:
                    weight = _PAIR_WEIGHTS.get(frozenset([a, b]), _DEFAULT_WEIGHT)
                    tight = 1.0 - 0.5 * gap / max_orb
                    quality = _quality(a, b, aspect)
                    found.append(
                        {
                            "person_a_point": a,
                            "person_b_point": b,
                            "aspect": aspect,
                            "orb": round(gap, 2),
                            "weight": round(weight * tight, 3),
                            "effect": round(weight * tight * quality, 3),
                        }
                    )
                    break
    found.sort(key=lambda x: -abs(x["effect"]))
    return found


def describe(aspect: Dict, name_a: str = "Your", name_b: str = "their") -> str:
    fallback = (
        "an easy link between your charts"
        if aspect["effect"] >= 0
        else "friction that asks for patience"
    )
    themes = _THEMES.get(
        frozenset([aspect["person_a_point"], aspect["person_b_point"]])
    )
    theme = (themes[0] if aspect["effect"] >= 0 else themes[1]) if themes else fallback
    return (
        f"{name_a} {aspect['person_a_point']} {aspect['aspect']} {name_b} "
        f"{aspect['person_b_point']}: {theme}."
    )


def synastry_score(aspects: List[Dict]) -> int:
    """0-100: about 65 for a typical pair, higher when the key contacts flow."""
    total = sum(a["effect"] for a in aspects)
    score = 65 + 30 * math.tanh((total - _TYPICAL_TOTAL) / _SPREAD)
    return int(round(max(5.0, min(98.0, score))))
