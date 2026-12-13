"""
compatibility.py
Builds a compatibility report using Pro-Level synastry and numerology between two profiles.
Uses the 6-dimension weighted scoring system (Moon, Venus, Modality, Element, Life Path, Soul Urge).
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..engine.compatibility import calculate_combined_compatibility
from ..engine.synastry_score import describe, synastry_positions
from ..interpretation.numerology_library import life_path_pair_reading


def build_compatibility(
    person_a: Dict,
    person_b: Dict,
    lang: str = "en",
    relationship_type: str = "romantic",
) -> Dict[str, Any]:
    """
    Build a full compatibility report using Pro-Level engine.

    Returns a structure matching the v2 API CompatibilityData schema:
    - overall_score: 0.0-1.0 normalized score
    - summary: Overall assessment text
    - dimensions: List of scored compatibility dimensions
    - strengths: Relationship strengths
    - challenges: Potential friction areas
    - recommendations: Actionable advice
    """
    # Both people's planets at their moment of birth (midday if no time)
    try:
        positions_a = synastry_positions(person_a)
        positions_b = synastry_positions(person_b)
    except Exception:
        positions_a = positions_b = None

    # Use the Pro-Level combined compatibility engine
    result = calculate_combined_compatibility(
        name1=person_a["name"],
        dob1=person_a["date_of_birth"],
        name2=person_b["name"],
        dob2=person_b["date_of_birth"],
        relationship_type=relationship_type,
        lang=lang,
        positions1=positions_a,
        positions2=positions_b,
    )

    # Transform engine output to API response format
    score_breakdown = result.get("score_breakdown", {})

    # Build dimensions array from score breakdown
    dimensions = _build_dimensions(score_breakdown, result)

    # Extract strengths from astrology data
    astro = result.get("astrology", {})
    strengths = astro.get("strengths", [])

    # Build challenges from numerology friction
    numerology = result.get("numerology", {})
    challenges = []

    # The real contacts between the two charts lead strengths and challenges.
    cross = score_breakdown.get("chart_connection", {}).get("aspects", [])
    flowing = [describe(a) for a in cross if a["effect"] > 0][:3]
    tense = [describe(a) for a in cross if a["effect"] < 0][:2]
    strengths = flowing + list(strengths or [])
    challenges.extend(tense)
    if numerology.get("potential_friction"):
        challenges.append(numerology["potential_friction"])

    # Build recommendations from top_advice
    recommendations = result.get("top_advice", [])
    if isinstance(recommendations, str):
        recommendations = [recommendations]

    return {
        "overall_score": float(result.get("combined_score", 70)),  # 0-100 scale
        "summary": result.get("overall_assessment", ""),
        "dimensions": dimensions,
        "strengths": strengths[:5] if strengths else _default_strengths(astro),
        "challenges": challenges[:3] if challenges else [],
        "recommendations": recommendations[:3],
        # Back-compat alias used by some clients/tests.
        "advice": recommendations[:3],
        # Include detailed breakdown for advanced views
        "score_breakdown": score_breakdown,
        "astrology": astro,
        "numerology": numerology,
        # Data quality confidence: reduced 25% per person missing birth time
        "data_confidence": _data_confidence(person_a, person_b),
    }


def _data_confidence(person_a: Dict, person_b: Dict) -> Dict[str, Any]:
    """Return a confidence score and note based on birth time completeness."""
    a_has_time = bool(person_a.get("time_of_birth"))
    b_has_time = bool(person_b.get("time_of_birth"))
    missing = []
    penalty = 0
    if not a_has_time:
        missing.append(person_a.get("name", "Person A"))
        penalty += 25
    if not b_has_time:
        missing.append(person_b.get("name", "Person B"))
        penalty += 25
    confidence = max(50, 100 - penalty)
    note = None
    if missing:
        note = (
            f"Birth time unknown for {', '.join(missing)}. Midday is used, so the "
            "Moon may be a few degrees out (or in the next sign) and the rising "
            "sign is left out of the chart comparison."
        )
    return {"score": confidence, "note": note}


def _build_dimensions(score_breakdown: Dict, result: Dict) -> List[Dict[str, Any]]:
    """Transform score_breakdown into CompatibilityScore dimensions."""
    dimensions = []

    # Aspects between the two charts (30% when both charts are known)
    chart = score_breakdown.get("chart_connection", {})
    if chart:
        top = chart.get("aspects", [])[:2]
        dimensions.append(
            {
                "name": "Chart Connection",
                "score": float(chart.get("score", 65)),
                "interpretation": (
                    " ".join(describe(a) for a in top)
                    or "Few close contacts between your charts."
                ),
            }
        )

    # Element Harmony
    element = score_breakdown.get("element_harmony", {})
    if element:
        dimensions.append(
            {
                "name": "Element Harmony",
                "score": float(element.get("score", 70)),  # 0-100 scale
                "interpretation": element.get("desc", ""),
            }
        )

    # Modality Match (15%)
    modality = score_breakdown.get("modality_match", {})
    if modality:
        dimensions.append(
            {
                "name": "Modality Match",
                "score": float(modality.get("score", 70)),  # 0-100 scale
                "interpretation": modality.get("desc", ""),
            }
        )

    # Moon Connection (20%)
    moon = score_breakdown.get("moon_connection", {})
    if moon:
        moon_desc = moon.get("desc", "")
        moon1 = moon.get("moon1", "")
        moon2 = moon.get("moon2", "")
        if moon1 and moon2 and not moon_desc:
            moon_desc = f"Moon in {moon1} & {moon2}"
        dimensions.append(
            {
                "name": "Emotional Connection",
                "score": float(moon.get("score", 70)),  # 0-100 scale
                "interpretation": moon_desc,
            }
        )

    # Venus Harmony (15%)
    venus = score_breakdown.get("venus_harmony", {})
    if venus:
        venus_desc = venus.get("desc", "")
        venus1 = venus.get("venus1", "")
        venus2 = venus.get("venus2", "")
        if venus1 and venus2 and not venus_desc:
            venus_desc = f"Venus in {venus1} & {venus2}"
        dimensions.append(
            {
                "name": "Love Style",
                "score": float(venus.get("score", 70)),  # 0-100 scale
                "interpretation": venus_desc,
            }
        )

    # Life Path (20%)
    life_path = score_breakdown.get("life_path", {})
    numerology = result.get("numerology", {})
    if life_path or numerology:
        lp_score = life_path.get("score", numerology.get("life_path_harmony", 70))
        lp1 = numerology.get("person1", {}).get("life_path", 0)
        lp2 = numerology.get("person2", {}).get("life_path", 0)
        dimensions.append(
            {
                "name": "Life Path",
                "score": float(lp_score),  # 0-100 scale
                "interpretation": life_path_pair_reading(lp1, lp2)
                or f"Life Paths {lp1} and {lp2} - {numerology.get('advice', '')}",
            }
        )

    # Soul Urge (10%)
    soul = score_breakdown.get("soul_urge", {})
    if soul or numerology:
        soul_score = soul.get("score", numerology.get("soul_connection", 70))
        dimensions.append(
            {
                "name": "Soul Connection",
                "score": float(soul_score),  # 0-100 scale
                "interpretation": _soul_connection_reading(
                    numerology.get("person1", {}).get("soul_urge"),
                    numerology.get("person2", {}).get("soul_urge"),
                    float(soul_score),
                ),
            }
        )

    return dimensions


def _soul_connection_reading(soul1, soul2, score: float) -> str:
    """Describe the Soul Urge pair the Soul Connection score is based on.

    It used to repeat the Life Path summary, so its text quoted a different
    percentage from its own bar.
    """
    if not soul1 or not soul2:
        return "How closely what you each want at heart lines up."
    if soul1 == soul2:
        return f"You both have Soul Urge {soul1}: at heart you want the same things."
    pair = f"Soul Urge {soul1} and {soul2}"
    if score >= 80:
        return f"{pair}: what you each want at heart is close."
    if score >= 65:
        return f"{pair}: different inner needs that fit with some care."
    return f"{pair}: quite different inner needs, so say plainly what matters to you."


def _default_strengths(astro: Dict) -> List[str]:
    """Generate default strengths from astrology data."""
    strengths = []
    p1 = astro.get("person1", {})
    p2 = astro.get("person2", {})

    if p1.get("element") and p2.get("element"):
        if p1["element"] == p2["element"]:
            strengths.append(
                f"Both share {p1['element']} energy - natural understanding"
            )
        else:
            strengths.append(
                f"{p1['element']} and {p2['element']} create balanced dynamic"
            )

    if p1.get("sign") and p2.get("sign"):
        strengths.append(
            f"{p1['sign']} brings initiative, {p2['sign']} offers stability"
        )

    return strengths
