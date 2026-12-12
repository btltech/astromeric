"""
Relationship Timeline Engine

Provides timeline analysis for relationships including:
- Key dates and periods (Venus/Mars transits, eclipses)
- Best and challenging periods
- Relationship phases and milestones
- Synastry transit forecasting
"""

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from app.interpretation.translations import get_translation

from . import sky_events

# Hand-written notes for particular eclipses; others are described from their sign.
_ECLIPSE_NOTES = {
    "2024-03-25": "Partnership revelations",
    "2024-10-02": "New relationship beginnings",
    "2025-03-14": "Service in relationships",
    "2025-03-29": "Individual identity in partnership",
    "2025-09-07": "Spiritual connection",
    "2025-09-21": "Practical relationship matters",
    "2026-02-17": "Innovation in relationships",
    "2026-03-03": "Healing and service in love",
    "2026-08-12": "Creative romance and self-expression",
    "2026-08-28": "Deep emotional release in partnerships",
}

# Sign compatibility for relationship guidance
SIGN_RELATIONSHIP_THEMES = {
    "Aries": {
        "love_style": "Passionate and direct",
        "needs": "Independence and adventure",
        "growth_area": "Patience and compromise",
        "best_dates": "Mars transit through fire signs",
    },
    "Taurus": {
        "love_style": "Sensual and devoted",
        "needs": "Security and consistency",
        "growth_area": "Flexibility and change",
        "best_dates": "Venus transit through earth signs",
    },
    "Gemini": {
        "love_style": "Communicative and playful",
        "needs": "Mental stimulation and variety",
        "growth_area": "Emotional depth",
        "best_dates": "Venus transit through air signs",
    },
    "Cancer": {
        "love_style": "Nurturing and protective",
        "needs": "Emotional security and home",
        "growth_area": "Independence",
        "best_dates": "Moon in water signs",
    },
    "Leo": {
        "love_style": "Generous and dramatic",
        "needs": "Appreciation and loyalty",
        "growth_area": "Sharing spotlight",
        "best_dates": "Venus transit through Leo",
    },
    "Virgo": {
        "love_style": "Devoted and practical",
        "needs": "Order and appreciation",
        "growth_area": "Accepting imperfection",
        "best_dates": "Venus transit through earth signs",
    },
    "Libra": {
        "love_style": "Romantic and harmonious",
        "needs": "Partnership and beauty",
        "growth_area": "Decisiveness",
        "best_dates": "Venus transit through Libra",
    },
    "Scorpio": {
        "love_style": "Intense and transformative",
        "needs": "Depth and loyalty",
        "growth_area": "Trust and vulnerability",
        "best_dates": "Mars transit through water signs",
    },
    "Sagittarius": {
        "love_style": "Adventurous and optimistic",
        "needs": "Freedom and exploration",
        "growth_area": "Commitment",
        "best_dates": "Venus transit through fire signs",
    },
    "Capricorn": {
        "love_style": "Committed and ambitious",
        "needs": "Respect and achievement",
        "growth_area": "Emotional expression",
        "best_dates": "Venus transit through earth signs",
    },
    "Aquarius": {
        "love_style": "Unconventional and intellectual",
        "needs": "Independence and friendship",
        "growth_area": "Emotional intimacy",
        "best_dates": "Venus transit through air signs",
    },
    "Pisces": {
        "love_style": "Romantic and compassionate",
        "needs": "Spiritual connection and romance",
        "growth_area": "Boundaries",
        "best_dates": "Venus transit through water signs",
    },
}

# Relationship phase themes by house
RELATIONSHIP_HOUSE_PHASES = {
    5: {
        "theme": "Romance & Dating",
        "description": "Creative self-expression, fun, flirtation",
    },
    7: {
        "theme": "Committed Partnership",
        "description": "Marriage, long-term commitment, balance",
    },
    8: {
        "theme": "Deep Intimacy",
        "description": "Transformation, shared resources, emotional depth",
    },
    4: {
        "theme": "Building Home",
        "description": "Family, domestic life, emotional foundation",
    },
    11: {
        "theme": "Friendship & Community",
        "description": "Shared ideals, social connections",
    },
}


def _transit(planet: str, emoji: str, date: datetime) -> Optional[Dict[str, Any]]:
    period = sky_events.sign_period(planet, date.date())
    return {**period, "emoji": emoji} if period else None


def get_venus_transit(date: datetime) -> Optional[Dict[str, Any]]:
    """
    Get the current Venus transit for a date.

    Args:
        date: Date to check

    Returns:
        Dict with Venus sign and dates, or None if it can't be calculated
    """
    return _transit("Venus", "💕", date)


def get_mars_transit(date: datetime) -> Optional[Dict[str, Any]]:
    """
    Get the current Mars transit for a date.

    Args:
        date: Date to check

    Returns:
        Dict with Mars sign and dates, or None if it can't be calculated
    """
    return _transit("Mars", "🔥", date)


def is_venus_retrograde(date: datetime, lang: str = "en") -> Dict[str, Any]:
    """
    Check if Venus is retrograde on a date.

    Args:
        date: Date to check
        lang: Language code

    Returns:
        Dict with retrograde status and details
    """
    for retrograde in sky_events.retrograde_periods("Venus", date.date(), date.date()):
        if retrograde["start"] <= date.strftime("%Y-%m-%d") <= retrograde["end"]:
            datetime.strptime(retrograde["start"], "%Y-%m-%d")
            end_dt = datetime.strptime(retrograde["end"], "%Y-%m-%d")
            # Strip timezone to compare against naive parsed dates
            date_naive = date.replace(tzinfo=None) if date.tzinfo else date
            days_remaining = (end_dt - date_naive).days

            warning_trans = get_translation(lang, "venus_retro_warning")
            warning = (
                warning_trans[0]
                if warning_trans
                else "Venus retrograde is not ideal for starting new relationships or making major romantic decisions. Focus on reflection and reconnecting."
            )

            return {
                "is_retrograde": True,
                "sign": retrograde["sign"],
                "start": retrograde["start"],
                "end": retrograde["end"],
                "days_remaining": max(0, days_remaining),
                "warning": warning,
                "emoji": "💔↩️",
            }

    msg_trans = get_translation(lang, "venus_direct_msg")
    message = (
        msg_trans[0]
        if msg_trans
        else "Venus is direct - favorable for love and relationships"
    )

    return {"is_retrograde": False, "message": message, "emoji": "💕✨"}


def get_upcoming_relationship_dates(
    start_date: datetime,
    days_ahead: int = 90,
    sun_sign: str = None,
    lang: str = "en",
) -> List[Dict[str, Any]]:
    """
    Get upcoming important dates for relationships.

    Args:
        start_date: Starting date
        days_ahead: How many days ahead to look
        sun_sign: Optional natal sun sign for personalized events
        lang: Language code

    Returns:
        List of relationship events sorted by date
    """
    events = []
    end_date = start_date + timedelta(days=days_ahead)
    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")

    # Add Venus ingresses
    for ingress in sky_events.sign_changes("Venus", start_date.date(), end_date.date()):
        if start_str <= ingress["date"] <= end_str:
            is_personal = sun_sign and ingress["sign"] == sun_sign

            title_trans = get_translation(lang, "venus_ingress_title")
            title = (
                title_trans[0].format(sign=ingress["sign"])
                if title_trans
                else f"Venus enters {ingress['sign']}"
            )

            desc_trans = get_translation(lang, "venus_ingress_desc")
            desc_base = (
                desc_trans[0].format(sign=ingress["sign"])
                if desc_trans
                else f"Love and attraction take on {ingress['sign']} qualities."
            )

            if is_personal:
                personal_trans = get_translation(lang, "venus_ingress_personal")
                personal_msg = (
                    personal_trans[0]
                    if personal_trans
                    else "This is your sign - expect increased charm and romantic opportunities!"
                )
                description = f"{desc_base} {personal_msg}"
            else:
                general_trans = get_translation(lang, "venus_ingress_general")
                general_msg = (
                    general_trans[0] if general_trans else "Good for relationships."
                )
                description = f"{desc_base} {general_msg}"

            events.append(
                {
                    "date": ingress["date"],
                    "type": "venus_ingress",
                    "title": title,
                    "emoji": "💕",
                    "impact": "love_focus",
                    "is_personal": is_personal,
                    "description": description,
                    "rating": 5 if is_personal else 4,
                }
            )

    # Add Mars ingresses
    for ingress in sky_events.sign_changes("Mars", start_date.date(), end_date.date()):
        if start_str <= ingress["date"] <= end_str:
            title_trans = get_translation(lang, "mars_ingress_title")
            title = (
                title_trans[0].format(sign=ingress["sign"])
                if title_trans
                else f"Mars enters {ingress['sign']}"
            )

            desc_trans = get_translation(lang, "mars_ingress_desc")
            description = (
                desc_trans[0].format(sign=ingress["sign"])
                if desc_trans
                else f"Passion and desire express through {ingress['sign']} energy. Channel energy constructively."
            )

            events.append(
                {
                    "date": ingress["date"],
                    "type": "mars_ingress",
                    "title": title,
                    "emoji": "🔥",
                    "impact": "passion_focus",
                    "is_personal": False,
                    "description": description,
                    "rating": 3,
                }
            )

    # Add Venus retrogrades
    for retrograde in sky_events.retrograde_periods(
        "Venus", start_date.date(), end_date.date()
    ):
        if start_str <= retrograde["start"] <= end_str:
            title_trans = get_translation(lang, "venus_retro_start_title")
            title = title_trans[0] if title_trans else "Venus Retrograde Begins"

            desc_trans = get_translation(lang, "venus_retro_start_desc")
            description = (
                desc_trans[0]
                if desc_trans
                else "Not ideal for starting new relationships. Past lovers may reappear. Reflect on love patterns."
            )

            events.append(
                {
                    "date": retrograde["start"],
                    "type": "venus_retrograde_start",
                    "title": title,
                    "emoji": "💔↩️",
                    "impact": "caution",
                    "is_personal": False,
                    "description": description,
                    "rating": 2,
                }
            )
        if start_str <= retrograde["end"] <= end_str:
            title_trans = get_translation(lang, "venus_retro_end_title")
            title = title_trans[0] if title_trans else "Venus Retrograde Ends"

            desc_trans = get_translation(lang, "venus_retro_end_desc")
            description = (
                desc_trans[0]
                if desc_trans
                else "Venus goes direct! Love matters clarify and relationships can move forward."
            )

            events.append(
                {
                    "date": retrograde["end"],
                    "type": "venus_retrograde_end",
                    "title": title,
                    "emoji": "💕✨",
                    "impact": "positive",
                    "is_personal": False,
                    "description": description,
                    "rating": 5,
                }
            )

    # Add eclipses
    eclipses = [
        e
        for year in range(start_date.year, end_date.year + 1)
        for e in sky_events.eclipses(year)
    ]
    for eclipse in eclipses:
        if start_str <= eclipse["date"] <= end_str:
            luminary = "Solar" if "Solar" in eclipse["type"] else "Lunar"
            needs = SIGN_RELATIONSHIP_THEMES[eclipse["sign"]]["needs"]
            note = _ECLIPSE_NOTES.get(
                eclipse["date"], f"A turning point around {needs.lower()}"
            )

            title_trans = get_translation(lang, "eclipse_title")
            title = (
                title_trans[0].format(type=luminary, sign=eclipse["sign"])
                if title_trans
                else f"{luminary} Eclipse in {eclipse['sign']}"
            )

            desc_trans = get_translation(lang, "eclipse_desc")
            desc_suffix = (
                desc_trans[0] if desc_trans else "Major relationship shifts possible."
            )

            # The notes are English only; the suffix is localized.
            description = f"{note}. {desc_suffix}"

            events.append(
                {
                    "date": eclipse["date"],
                    "type": "eclipse",
                    "title": title,
                    "emoji": "🌑" if luminary == "Solar" else "🌕",
                    "impact": "transformative",
                    "is_personal": sun_sign and eclipse["sign"] == sun_sign,
                    "description": description,
                    "rating": 4,
                }
            )

    # Sort by date
    events.sort(key=lambda x: x["date"])

    return events


def analyze_relationship_timing(
    date: datetime,
    person1_sign: str,
    person2_sign: str = None,
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Analyze relationship timing for a date.

    Args:
        date: Date to analyze
        person1_sign: First person's sun sign
        person2_sign: Second person's sun sign (optional)
        lang: Language code

    Returns:
        Dict with timing analysis
    """
    venus = get_venus_transit(date)
    mars = get_mars_transit(date)
    venus_rx = is_venus_retrograde(date, lang=lang)

    # Calculate timing score
    score = 50  # Base score
    factors = []
    warnings = []
    recommendations = []

    # Venus retrograde is a major factor
    if venus_rx.get("is_retrograde"):
        score -= 20

        warn_trans = get_translation(lang, "rel_timing_venus_rx")
        warning = (
            warn_trans[0]
            if warn_trans
            else "Venus retrograde - not ideal for new romantic beginnings"
        )
        warnings.append(warning)

        factors.append({"factor": "Venus Retrograde", "impact": -20, "emoji": "💔"})
    else:
        factors.append({"factor": "Venus Direct", "impact": 10, "emoji": "💕"})
        score += 10

    # Venus in compatible sign
    if venus:
        venus_sign = venus["sign"]
        SIGN_RELATIONSHIP_THEMES.get(person1_sign, {})

        # Check if Venus is in person's sign
        if venus_sign == person1_sign:
            score += 15

            factor_trans = get_translation(lang, "rel_timing_venus_sign")
            factor_msg = (
                factor_trans[0].format(sign=person1_sign)
                if factor_trans
                else f"Venus in your sign ({person1_sign})"
            )
            factors.append({"factor": factor_msg, "impact": 15, "emoji": "⭐"})

            rec_trans = get_translation(lang, "rel_timing_venus_sign_rec")
            rec_msg = (
                rec_trans[0].format(sign=person1_sign)
                if rec_trans
                else f"Venus in {person1_sign} enhances your natural charm and attractiveness!"
            )
            recommendations.append(rec_msg)

        # Check element compatibility with Venus
        fire_signs = ["Aries", "Leo", "Sagittarius"]
        earth_signs = ["Taurus", "Virgo", "Capricorn"]
        air_signs = ["Gemini", "Libra", "Aquarius"]
        water_signs = ["Cancer", "Scorpio", "Pisces"]

        person_element = None
        venus_element = None

        for elem, signs in [
            ("Fire", fire_signs),
            ("Earth", earth_signs),
            ("Air", air_signs),
            ("Water", water_signs),
        ]:
            if person1_sign in signs:
                person_element = elem
            if venus_sign in signs:
                venus_element = elem

        if person_element and venus_element:
            compatible_elements = {
                "Fire": ["Fire", "Air"],
                "Earth": ["Earth", "Water"],
                "Air": ["Air", "Fire"],
                "Water": ["Water", "Earth"],
            }
            if venus_element in compatible_elements.get(person_element, []):
                score += 10
                factors.append(
                    {
                        "factor": f"Venus in compatible {venus_element} element",
                        "impact": 10,
                        "emoji": "✨",
                    }
                )

    # Mars energy
    if mars:
        mars_sign = mars["sign"]
        if mars_sign in ["Aries", "Scorpio"]:  # Mars rules these
            score += 5
            factors.append(
                {"factor": f"Mars strong in {mars_sign}", "impact": 5, "emoji": "🔥"}
            )
            recommendations.append(
                "Passion and initiative are heightened - take action!"
            )

    # Calculate rating
    if score >= 80:
        rating = "Excellent"
        rating_emoji = "💖💖💖"
    elif score >= 65:
        rating = "Good"
        rating_emoji = "💕💕"
    elif score >= 50:
        rating = "Moderate"
        rating_emoji = "💗"
    elif score >= 35:
        rating = "Challenging"
        rating_emoji = "💔"
    else:
        rating = "Difficult"
        rating_emoji = "⚠️"

    return {
        "date": date.strftime("%Y-%m-%d"),
        "score": min(100, max(0, score)),
        "rating": rating,
        "rating_emoji": rating_emoji,
        "venus_transit": venus,
        "mars_transit": mars,
        "venus_retrograde": venus_rx,
        "factors": factors,
        "warnings": warnings,
        "recommendations": recommendations,
        "person1_sign": person1_sign,
        "person2_sign": person2_sign,
        "love_themes": SIGN_RELATIONSHIP_THEMES.get(person1_sign, {}),
    }


def _key_factor(factors: List[Dict[str, Any]]) -> Optional[str]:
    """The thing that sets this day apart.

    "Venus Direct" is true most days of the year, so it is only named when
    nothing more specific is going on.
    """
    if not factors:
        return None
    specific = [f for f in factors if f["factor"] != "Venus Direct"]
    pool = specific or factors
    return max(pool, key=lambda f: abs(f.get("impact", 0)))["factor"]


def get_best_relationship_days(
    start_date: datetime, sun_sign: str, days_ahead: int = 30
) -> List[Dict[str, Any]]:
    """
    Find the best days for relationship activities in a period.

    Args:
        start_date: Starting date
        sun_sign: Person's sun sign
        days_ahead: How many days ahead to check

    Returns:
        List of days sorted by relationship score
    """
    days = []

    for i in range(days_ahead):
        check_date = start_date + timedelta(days=i)
        analysis = analyze_relationship_timing(check_date, sun_sign)

        days.append(
            {
                "date": analysis["date"],
                "weekday": check_date.strftime("%A"),
                "score": analysis["score"],
                "rating": analysis["rating"],
                "rating_emoji": analysis["rating_emoji"],
                "is_today": i == 0,
                "days_away": i,
                "key_factor": _key_factor(analysis["factors"]),
                "warnings": analysis["warnings"],
            }
        )

    # Sort by score descending
    days.sort(key=lambda x: x["score"], reverse=True)

    return days


def build_relationship_timeline(
    sun_sign: str,
    partner_sign: str = None,
    start_date: datetime = None,
    months_ahead: int = 6,
) -> Dict[str, Any]:
    """
    Build a comprehensive relationship timeline.

    Args:
        sun_sign: Person's sun sign
        partner_sign: Partner's sun sign (optional)
        start_date: Starting date (defaults to today)
        months_ahead: How many months ahead to forecast

    Returns:
        Complete relationship timeline
    """
    if start_date is None:
        start_date = datetime.now()

    days_ahead = months_ahead * 30

    # Get today's analysis
    today_analysis = analyze_relationship_timing(start_date, sun_sign, partner_sign)

    # Get upcoming events
    events = get_upcoming_relationship_dates(start_date, days_ahead, sun_sign)

    # Get best days in next 30 days
    best_days = get_best_relationship_days(start_date, sun_sign, 30)[:5]

    # Group events by month
    events_by_month = defaultdict(list)
    for event in events:
        month_key = event["date"][:7]  # YYYY-MM
        events_by_month[month_key].append(event)

    # Calculate overall period score
    period_scores = [
        analyze_relationship_timing(start_date + timedelta(days=i), sun_sign)["score"]
        for i in range(0, days_ahead, 7)
    ]
    avg_score = sum(period_scores) / len(period_scores) if period_scores else 50

    # Get love themes for sign
    love_themes = SIGN_RELATIONSHIP_THEMES.get(sun_sign, {})

    return {
        "generated_at": datetime.now().isoformat(),
        "sun_sign": sun_sign,
        "partner_sign": partner_sign,
        "period": {
            "start": start_date.strftime("%Y-%m-%d"),
            "end": (start_date + timedelta(days=days_ahead)).strftime("%Y-%m-%d"),
            "months": months_ahead,
        },
        "today": today_analysis,
        "period_score": round(avg_score, 1),
        "period_outlook": (
            "Excellent period for love!"
            if avg_score >= 70
            else (
                "Good romantic potential ahead."
                if avg_score >= 55
                else (
                    "Mixed influences - choose timing carefully."
                    if avg_score >= 40
                    else "Challenging period - focus on self-love and reflection."
                )
            )
        ),
        "best_upcoming_days": best_days,
        "events": events,
        "events_by_month": dict(events_by_month),
        "love_themes": love_themes,
        "total_events": len(events),
        "personal_events": len([e for e in events if e.get("is_personal")]),
    }


def get_relationship_phases() -> Dict[str, Any]:
    """
    Get information about relationship phases and their astrological houses.

    Returns:
        Dict with relationship phase information
    """
    return {
        "phases": RELATIONSHIP_HOUSE_PHASES,
        "house_order": [5, 7, 8, 4, 11],
        "description": "Relationships typically evolve through these astrological phases, "
        "though the journey is unique for each couple.",
    }
