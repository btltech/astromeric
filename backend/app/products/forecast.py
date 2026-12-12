"""
forecast.py
Builds daily/weekly forecasts using transit-to-natal aspects, numerology cycles, and rule engine.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from ..chart_service import build_natal_chart, build_transit_chart
from ..engine.current_place import current_place
from ..engine.guidance import get_daily_guidance
from ..numerology_engine import build_numerology
from ..rule_engine import RuleEngine

VALID_READING_TONES = {
    "very_practical",
    "balanced_practical",
    "balanced_mystical",
    "very_mystical",
}


def build_forecast(
    profile: Dict,
    scope: str = "daily",
    lang: str = "en",
    target_date: Optional[str] = None,
    tone: Optional[str] = None,
) -> Dict:
    """
    Build a forecast centered on `target_date` (YYYY-MM-DD).

    If `target_date` is omitted, uses today's date in the user's timezone.
    Forecast calculations are anchored at local noon to avoid DST/midnight edge-cases.
    """
    here = current_place(profile)
    anchor = _resolve_anchor_datetime(here, target_date)
    natal = build_natal_chart(profile)
    transit = build_transit_chart(profile, anchor)
    numerology = build_numerology(profile["name"], profile["date_of_birth"], anchor)
    engine = RuleEngine()

    transit_filter = _transit_planets(scope)
    synastry_priority = _synastry_priority_pairs()

    result = engine.evaluate(
        f"{scope}_forecast",
        natal,
        numerology=numerology,
        comparison_chart=transit,
        transit_planet_filter=transit_filter,
        synastry_priority=synastry_priority,
        lang=lang,
    )

    smoothed = _smooth_topic_scores(
        profile,
        natal,
        numerology,
        anchor,
        scope,
        engine,
        transit_filter,
        synastry_priority,
    )

    # Generate daily guidance (Avoid/Embrace) with location for power hours
    guidance = get_daily_guidance(
        natal,
        transit,
        numerology,
        scope,
        latitude=here["latitude"],
        longitude=here["longitude"],
        timezone=here["timezone"],
        lang=lang,
    )

    balance = _transit_balance(result)
    overall_score = _overall_score(balance, numerology, scope)

    return {
        "scope": scope,
        "date": anchor.date().isoformat(),
        "sections": _sections(result, smoothed, numerology, scope, tone=tone),
        "theme": _top_theme(result),
        "numerology": numerology,
        "charts": {"natal": natal, "transit": transit},
        "ratings": _ratings(result, numerology),
        "guidance": guidance,
        "overall_score": overall_score,
    }


def _resolve_anchor_datetime(profile: Dict, target_date: Optional[str]) -> datetime:
    tz_name = (profile.get("timezone") or "UTC").strip()

    # Build a tz-aware datetime at local noon on the requested (or current) date.
    if target_date:
        date_part = target_date
    else:
        now_utc = datetime.now(timezone.utc)
        if tz_name in ("UTC", "GMT"):
            date_part = now_utc.date().isoformat()
        else:
            from zoneinfo import ZoneInfo

            date_part = now_utc.astimezone(ZoneInfo(tz_name)).date().isoformat()

    # Attach timezone information without converting (we're defining a local time).
    naive_noon = datetime.fromisoformat(f"{date_part}T12:00:00")
    if tz_name in ("UTC", "GMT"):
        return naive_noon.replace(tzinfo=timezone.utc)

    from zoneinfo import ZoneInfo

    return naive_noon.replace(tzinfo=ZoneInfo(tz_name))


def _normalize_tone(tone: Optional[str]) -> str:
    if tone in VALID_READING_TONES:
        return tone
    return "balanced_mystical"


def _terminal_punctuation(text: str) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        return ""
    if cleaned[-1] in ".!?":
        return cleaned
    return f"{cleaned}."


def _compose_summary(highlights: list[str], tone: Optional[str]) -> str:
    normalized = _normalize_tone(tone)
    if not highlights:
        fallback = {
            "very_practical": "Bottom line: keep things simple and stay present.",
            "balanced_practical": "Key theme: stay present and work with what is in front of you.",
            "balanced_mystical": "Cosmic weather: the sky is quiet, so stay present and grounded.",
            "very_mystical": "The stars are quiet here, asking for presence more than force.",
        }
        return fallback[normalized]

    first = _terminal_punctuation(highlights[0])
    second = _terminal_punctuation(highlights[1]) if len(highlights) > 1 else ""

    if normalized == "very_practical":
        if second:
            return f"Bottom line: {first} Practical focus: {second}"
        return f"Bottom line: {first}"

    if normalized == "balanced_practical":
        if second:
            return f"Key theme: {first} Keep it grounded with this: {second}"
        return f"Key theme: {first}"

    if normalized == "very_mystical":
        if second:
            return f"The stars gather around this theme: {first} A deeper current moves underneath it: {second}"
        return f"The stars gather around this theme: {first}"

    if second:
        return f"Cosmic weather: {first} Beneath the surface: {second}"
    return f"Cosmic weather: {first}"


def _sections(
    result: Dict,
    smoothed_scores: Dict,
    numerology: Dict,
    scope: str = "daily",
    tone: Optional[str] = None,
) -> list:
    blocks = result["selected_blocks"]
    sections = []
    used_sources: set = set()  # Track sources to avoid repetition

    sections.append(
        _topic_section(
            "Overview",
            None,
            blocks,
            smoothed_scores,
            numerology,
            used_sources,
            scope,
            tone=tone,
        )
    )
    sections.append(
        _topic_section(
            "Love & Relationships",
            "love",
            blocks,
            smoothed_scores,
            numerology,
            used_sources,
            scope,
            tone=tone,
        )
    )
    sections.append(
        _topic_section(
            "Career & Money",
            "career",
            blocks,
            smoothed_scores,
            numerology,
            used_sources,
            scope,
            tone=tone,
        )
    )
    sections.append(
        _topic_section(
            "Emotional & Spiritual",
            "emotional",
            blocks,
            smoothed_scores,
            numerology,
            used_sources,
            scope,
            tone=tone,
        )
    )
    return sections


def _top_theme(result: Dict) -> str:
    if not result["top_themes"]:
        return "Steady"
    return result["top_themes"][0]["text"]


# --- Day score ---------------------------------------------------------------
#
# The score answers one question: how does today's sky sit against this birth
# chart? Only transit aspects count. The birth chart's own placements never
# change, so they say nothing about one day versus another, and the hard
# aspects (squares, oppositions) pull the score down instead of adding to it.

# A hard aspect weighs twice an easy one: an easy aspect spreads its weight
# over several topics (about 1.1 in all), a hard one carries about 0.8.
_STRAIN_FACTOR = 2.0
# Typical balance, measured over a year of charts, so that an ordinary day,
# week or month lands in the middle of the scale.
_BALANCE_MIDPOINT = -0.3
_BALANCE_SPREAD = 7.0
_SCORE_MIDDLE = 6.0
_SCORE_REACH = 2.9
_SCORE_MIN = 2.5
_SCORE_MAX = 9.8

# Numerology nudges the score; it does not set it. Each table averages zero.
_PERSONAL_DAY_NUDGE = {
    1: 0.3,
    2: -0.05,
    3: 0.25,
    4: -0.3,
    5: 0.1,
    6: 0.0,
    7: -0.25,
    8: -0.1,
    9: 0.05,
}
_PERSONAL_MONTH_NUDGE = {
    1: 0.15,
    2: 0.0,
    3: 0.1,
    4: -0.15,
    5: 0.05,
    6: 0.0,
    7: -0.1,
    8: -0.05,
    9: 0.0,
}

_RATED_TOPICS = ("love", "career", "emotional", "general")
# Typical supportive transit weight per topic on an ordinary day.
_TOPIC_TYPICAL = {"love": 1.6, "career": 1.5, "emotional": 1.7, "general": 3.3}
_STRAIN_TYPICAL = 3.5


def _is_transit_block(block: Dict) -> bool:
    return str(block.get("source", "")).startswith("Transit")


def _transit_balance(result: Dict) -> Dict[str, float]:
    """Supportive and hard transit weight for the moment the result describes."""
    support = 0.0
    strain = 0.0
    topics = {topic: 0.0 for topic in _RATED_TOPICS}
    for block in result.get("selected_blocks", []):
        if not _is_transit_block(block):
            continue
        weight = block.get("weight", 1.0)
        for topic, value in block.get("weights", {}).items():
            if topic == "challenge":
                strain += weight * value
                continue
            support += weight * value
            if topic in topics:
                topics[topic] += weight * value
    return {"support": support, "strain": strain, "topics": topics}


def _overall_score(balance: Dict, numerology: Dict, scope: str = "daily") -> float:
    """Score out of 10: about 6 on an ordinary day, low when hard aspects lead."""
    net = balance["support"] - _STRAIN_FACTOR * balance["strain"]
    score = _SCORE_MIDDLE + _SCORE_REACH * math.tanh(
        (net - _BALANCE_MIDPOINT) / _BALANCE_SPREAD
    )

    cycles = numerology.get("cycles", {})
    personal_day = cycles.get("personal_day", {}).get("number")
    personal_month = cycles.get("personal_month", {}).get("number")
    if scope == "daily":
        score += _PERSONAL_DAY_NUDGE.get(personal_day, 0.0)
    score += _PERSONAL_MONTH_NUDGE.get(personal_month, 0.0)

    return round(max(_SCORE_MIN, min(_SCORE_MAX, score)), 1)


def _ratings(result: Dict, numerology: Dict) -> Dict:
    """One to five per topic: 3 is an ordinary day for that topic."""
    balance = _transit_balance(result)
    bias = _numerology_bias(numerology)
    strain = balance["strain"] / _STRAIN_TYPICAL - 1.0
    topics = dict(balance["topics"])
    # Few transits speak to feelings directly, so the emotional rating also
    # leans on the general tone of the day.
    topics["emotional"] += 0.5 * topics["general"]
    ratings = {}
    for topic in _RATED_TOPICS:
        support = topics[topic] / _TOPIC_TYPICAL[topic] - 1.0
        scaled = 3.0 + 1.5 * max(-1.0, min(1.5, support)) - 1.2 * strain
        scaled += 2.5 * bias.get(topic, 0.0)
        ratings[topic] = max(1, min(5, int(round(scaled))))
    return ratings


def _smooth_topic_scores(
    profile: Dict,
    natal: Dict,
    numerology: Dict,
    anchor: datetime,
    scope: str,
    engine: RuleEngine,
    transit_filter: List[str],
    synastry_priority: List[str],
) -> Dict:
    if scope == "weekly":
        delta = 3
    elif scope == "monthly":
        delta = 10
    else:
        delta = 1
    dates = [anchor - timedelta(days=delta), anchor, anchor + timedelta(days=delta)]
    scores_list = []
    for d in dates:
        transit = build_transit_chart(profile, d)
        res = engine.evaluate(
            f"{scope}_forecast",
            natal,
            numerology=numerology,
            comparison_chart=transit,
            transit_planet_filter=transit_filter,
            synastry_priority=synastry_priority,
        )
        scores_list.append(res["topic_scores"])
    smoothed: Dict[str, float] = {}
    for key in set().union(*scores_list):
        vals = [s.get(key, 0.0) for s in scores_list]
        smoothed[key] = round(sum(vals) / len(vals), 3)
    return smoothed


def _transit_planets(scope: str) -> List[str]:
    if scope == "daily":
        return ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]
    if scope == "weekly":
        return [
            "Mars",
            "Jupiter",
            "Saturn",
            "Uranus",
            "Neptune",
            "Pluto",
            "Sun",
            "Venus",
            "Mercury",
        ]
    if scope == "monthly":
        return [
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
    return []


def _synastry_priority_pairs() -> List[str]:
    pairs = [
        "Sun-Sun",
        "Sun-Moon",
        "Moon-Moon",
        "Moon-Venus",
        "Venus-Mars",
        "Sun-Asc",
        "Moon-Asc",
        "Sun-MC",
        "Moon-MC",
        "Mercury-Mercury",
        "Mars-Mars",
        "Saturn-Sun",
        "Saturn-Moon",
        "Mercury-Sun",
        "Mercury-Moon",
        "Saturn-Venus",
    ]
    return pairs


def _topic_section(
    title: str,
    topic_key: Optional[str],
    blocks: List[Dict],
    scores: Dict,
    numerology: Dict,
    used_sources: Optional[set] = None,
    scope: str = "daily",
    tone: Optional[str] = None,
) -> Dict:
    """Build a section with highlights relevant to the topic, avoiding repetition."""
    if used_sources is None:
        used_sources = set()

    # Scope-specific source preferences
    # Daily: emphasize transits and fast-moving indicators
    # Weekly: emphasize Mars, Venus transits and medium-term themes
    # Monthly: emphasize Jupiter, Saturn and structural themes
    scope_source_boost = {
        "daily": ["Transit Moon", "Transit Mercury", "Transit Sun", "personal day"],
        "weekly": [
            "Transit Mars",
            "Transit Venus",
            "Transit Jupiter",
            "personal month",
        ],
        "monthly": [
            "Transit Jupiter",
            "Transit Saturn",
            "Transit Pluto",
            "personal year",
            "Life Path",
        ],
    }
    preferred_sources = scope_source_boost.get(scope, [])

    def source_boost(b):
        source = b.get("source", "")
        for pref in preferred_sources:
            if pref.lower() in source.lower():
                return 0.5
        return 0.0

    def _is_transit_block(b: Dict) -> bool:
        return b.get("source", "").startswith("Transit ")

    if topic_key:
        # Sort by how relevant blocks are to THIS specific topic
        def topic_relevance(b):
            weights = b.get("weights", {})
            tags = b.get("tags", [])
            # Primary: direct weight for this topic
            direct_weight = weights.get(topic_key, 0)
            # Secondary: tag match
            tag_match = 0.5 if topic_key in tags else 0
            # Penalty for blocks that are more relevant to OTHER topics
            other_weight = sum(v for k, v in weights.items() if k != topic_key)
            # Add scope-specific source boost
            boost = source_boost(b)
            # Include block weight from rule engine
            block_weight = b.get("weight", 1.0)
            return (
                direct_weight + tag_match - (other_weight * 0.3) + boost
            ) * block_weight

        # Filter to blocks that have SOME relevance to this topic
        relevant = [
            b
            for b in blocks
            if topic_key in b.get("weights", {}) or topic_key in b.get("tags", [])
        ]
        # Sort by topic-specific relevance
        relevant = sorted(relevant, key=topic_relevance, reverse=True)
    else:
        # Overview: prefer blocks with high general weight, avoid topic-specific ones
        def overview_relevance(b):
            weights = b.get("weights", {})
            general = weights.get("general", 0)
            # Bonus for blocks that span multiple topics
            breadth = len([v for v in weights.values() if v > 0.2])
            # Add scope-specific source boost
            boost = source_boost(b)
            # Include block weight from rule engine
            block_weight = b.get("weight", 1.0)
            return (general + (breadth * 0.1) + boost) * block_weight

        relevant = sorted(blocks, key=overview_relevance, reverse=True)

    # For forecast scopes, transit blocks (date-sensitive) must lead each section.
    # Without this, high-weight natal blocks always win and all dates look identical.
    if scope in ("daily", "weekly", "monthly"):
        transit_blocks = [b for b in relevant if _is_transit_block(b)]
        natal_blocks = [b for b in relevant if not _is_transit_block(b)]
        relevant = transit_blocks + natal_blocks

    # Select highlights, avoiding already-used sources
    # Output clean text only (no source prefix for cleaner UX)
    highlights = []
    for b in relevant:
        source = b.get("source", "")
        # Skip if this exact source was already used in a previous section
        if source in used_sources:
            continue
        # Clean text only - no technical prefixes
        highlights.append(b["text"])
        used_sources.add(source)
        if len(highlights) >= 4:
            break

    # If we couldn't find enough unique blocks, allow some overlap
    if len(highlights) < 2:
        for b in relevant[:4]:
            text = b["text"]
            if text not in highlights:
                highlights.append(text)
            if len(highlights) >= 4:
                break

    numerology_note = _numerology_hook(topic_key, numerology)
    if numerology_note:
        highlights.append(numerology_note)

    # Provide section-specific topic scores so the UI can render meaningful ratings.
    if topic_key:
        section_scores = {
            topic_key: scores.get(topic_key, 0.0),
            "general": scores.get("general", 0.0),
        }
    else:
        section_scores = scores

    # Generate summary from highlights
    summary = _compose_summary(highlights[:2], tone)

    # Extract avoid/embrace from guidance (if available in result)
    avoid_list = []
    embrace_list = []

    # Look through blocks for avoid/embrace tags
    for b in relevant[:10]:
        tags = b.get("tags", [])
        if "avoid" in tags and len(avoid_list) < 3:
            avoid_text = b.get("text", "")
            if avoid_text and avoid_text not in avoid_list:
                avoid_list.append(avoid_text)
        if "embrace" in tags and len(embrace_list) < 3:
            embrace_text = b.get("text", "")
            if embrace_text and embrace_text not in embrace_list:
                embrace_list.append(embrace_text)

    return {
        "title": title,
        "summary": summary,
        "highlights": highlights or ["Quiet sky; stay present."],
        "topics": section_scores,
        "topic_scores": section_scores,
        "avoid": avoid_list,
        "embrace": embrace_list,
    }


def _numerology_bias(numerology: Dict) -> Dict[str, float]:
    biases = {"love": 0.0, "career": 0.0, "emotional": 0.0, "general": 0.0}
    pd = numerology.get("cycles", {}).get("personal_day", {}).get("number")
    if pd in [2, 6]:
        biases["love"] += 0.2
    if pd in [8, 4]:
        biases["career"] += 0.2
    if pd in [7, 9]:
        biases["emotional"] += 0.2
    return biases


def _numerology_hook(topic: Optional[str], numerology: Dict) -> Optional[str]:
    if not topic:
        return None
    key_map = {
        "love": "personal_day",
        "career": "personal_year",
        "emotional": "personal_month",
    }
    target = key_map.get(topic)
    if not target:
        return None
    cycle = numerology.get("cycles", {}).get(target)
    if not cycle:
        return None
    meaning = cycle.get("meaning")
    if not meaning:
        return None
    # Return just the meaning - clean and concise
    return meaning
