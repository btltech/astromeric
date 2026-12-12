"""Batch 3 of the logic audit: accented names, full tarot deck, transit alerts,
and the true void-of-course Moon."""

from datetime import date, datetime, timezone

import pytest

# --- Accented names ---------------------------------------------------------


@pytest.mark.parametrize(
    "accented, plain",
    [
        ("Adébáyọ̀ Ṣọlá", "Adebayo Sola"),
        ("José Muñoz", "Jose Munoz"),
        ("Zoë Strauß", "Zoe Strauss"),
        ("Søren Kierkegård", "Soren Kierkegard"),
        ("Chloé Ọlápọ̀", "Chloe Olapo"),
    ],
)
def test_accented_letters_count_as_their_plain_letter(accented, plain):
    from app.engine.numerology import (
        calculate_name_number,
        calculate_name_number_chaldean,
    )
    from app.engine.numerology_extended import (
        calculate_balance_number,
        calculate_expression_number,
        calculate_personality_number,
        calculate_soul_urge_number,
    )
    from app.numerology_engine import expression, personality, soul_urge

    for fn in (
        expression,
        soul_urge,
        personality,
        calculate_name_number,
        calculate_name_number_chaldean,
        calculate_expression_number,
        calculate_soul_urge_number,
        calculate_personality_number,
    ):
        assert fn(accented) == fn(plain), fn.__name__
    assert (
        calculate_balance_number(accented)["number"]
        == calculate_balance_number(plain)["number"]
    )


def test_an_accented_letter_is_not_dropped():
    from app.numerology_engine import expression

    # é used to count as zero, so "Renée" scored like "Rene".
    assert expression("Renée") == expression("Renee")
    assert expression("Renée") != expression("Rene")


# --- Tarot --------------------------------------------------------------------


def test_the_deck_has_all_78_cards():
    from app.engine.daily_features import TAROT_DECK

    assert sorted(TAROT_DECK) == list(range(78))
    names = [card["name"] for card in TAROT_DECK.values()]
    assert len(set(names)) == 78
    suits = {card["suit"] for card in TAROT_DECK.values()}
    assert suits == {"Major Arcana", "Wands", "Cups", "Swords", "Pentacles"}
    assert TAROT_DECK[22]["name"] == "Ace of Wands"
    assert TAROT_DECK[77]["name"] == "King of Pentacles"
    for card in TAROT_DECK.values():
        assert card["keywords"] and card["upright"] and card["reversed"]
        assert card["advice"]


def test_daily_draws_reach_the_minor_arcana():
    from app.engine.daily_features import get_daily_tarot

    draws = [
        get_daily_tarot(date(2027, 1, 1).replace(day=1 + i % 28), f"Person {i}")
        for i in range(300)
    ]
    assert any(d["card_number"] >= 22 for d in draws)
    assert any(d["card_number"] < 22 for d in draws)
    for d in draws:
        assert {"card", "card_number", "keywords", "message", "reversed"} <= set(d)


def test_tarot_endpoint_reports_the_real_suit(monkeypatch):
    from fastapi.testclient import TestClient

    import app.engine.daily_features as df
    from app.main import app

    monkeypatch.setattr(
        df,
        "get_tarot_card",
        lambda question=None: {
            "card": "Three of Cups",
            "card_number": 38,
            "suit": "Cups",
            "keywords": ["friendship"],
            "message": "Friends, laughter and shared good news.",
            "reversed": False,
            "daily_advice": "",
            "drawn_at": "",
        },
    )
    resp = TestClient(app).post("/v2/daily/tarot")
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["name"] == "Three of Cups"
    assert data["suit"] == "Cups"
    assert data["number"] == 38


# --- Transit alerts -----------------------------------------------------------


def _planet(name, sign, degree):
    signs = [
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
    return {
        "name": name,
        "sign": sign,
        "degree": degree,
        "absolute_degree": signs.index(sign) * 30 + degree,
    }


NATAL = {
    "metadata": {},
    "planets": [
        _planet("Sun", "Aries", 10.0),
        _planet("Moon", "Cancer", 10.0),
        _planet("Jupiter", "Leo", 20.0),
    ],
    "ascendant": {"sign": "Libra", "degree": 10.0},
    "midheaven": {"sign": "Capricorn", "degree": 10.0},
}
SKY = {
    "planets": [
        _planet("Moon", "Aries", 10.5),
        _planet("Mars", "Aries", 10.8),
        _planet("Pluto", "Capricorn", 10.2),
        _planet("Uranus", "Leo", 20.5),
    ]
}


def test_alerts_lead_with_slow_planets_and_skip_the_moon(monkeypatch):
    import app.transit_alerts as ta

    monkeypatch.setattr(ta, "build_natal_chart", lambda profile: NATAL)
    monkeypatch.setattr(ta, "build_transit_chart", lambda profile, when: SKY)
    result = ta.check_daily_transits({"name": "Made Up"})
    planets = [a["transit_planet"] for a in result["transits"]]
    assert "Moon" not in planets
    assert planets[0] == "Pluto"
    assert "Uranus" in planets
    points = {a["natal_point"] for a in result["transits"]}
    # Midheaven and natal Jupiter are now checked; the Ascendant is found.
    assert {"Midheaven", "Jupiter", "Ascendant"} <= points
    pluto_mc = next(
        a
        for a in result["transits"]
        if a["transit_planet"] == "Pluto" and a["natal_point"] == "Midheaven"
    )
    assert "career" in get_text(ta, pluto_mc)
    assert result["alert_level"] == "high"


def get_text(ta, aspect):
    return ta.get_transit_interpretation(aspect)


def test_angles_are_skipped_when_the_birth_time_is_unknown(monkeypatch):
    import app.transit_alerts as ta

    natal = {**NATAL, "metadata": {"birth_time_assumed": True}}
    monkeypatch.setattr(ta, "build_natal_chart", lambda profile: natal)
    monkeypatch.setattr(ta, "build_transit_chart", lambda profile, when: SKY)
    points = {
        a["natal_point"] for a in ta.check_daily_transits({"name": "x"})["transits"]
    }
    assert not points & {"Ascendant", "Midheaven"}


def test_synastry_and_daily_advice_still_compare_the_moon():
    from app.transit_alerts import find_transit_aspects

    planets = {a["transit_planet"] for a in find_transit_aspects(NATAL, SKY)}
    assert "Moon" in planets
    assert "Pluto" not in planets


# --- Void-of-course Moon ------------------------------------------------------


def _voc(when):
    from app.engine.planetary_timing import calculate_void_of_course_moon

    return calculate_void_of_course_moon(
        {
            "metadata": {"datetime": when.isoformat()},
            "planets": [_planet("Moon", "Capricorn", 16.0)],
        }
    )


def test_a_long_void_period_is_found():
    pytest.importorskip("swisseph")
    # On 10 December 2026 the Moon squared Saturn at 8 Capricorn at 19:12 UTC
    # and made no other major aspect before entering Aquarius at 16:05 on the
    # 12th. The old rule only looked at the last 2 degrees of the sign.
    mid = _voc(datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc))
    assert mid["is_void"] is True
    assert mid["void_start"].startswith("2026-12-10T19:1")
    assert mid["void_end"].startswith("2026-12-12T16:0")
    assert mid["last_aspect"]["planet"] == "Saturn"
    assert mid["last_aspect"]["aspect"] == "square"
    assert mid["hours_until_sign_change"] == pytest.approx(28.1, abs=0.2)


def test_the_moon_is_active_before_its_last_aspect():
    pytest.importorskip("swisseph")
    before = _voc(datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc))
    assert before["is_void"] is False
    assert before["hours_until_sign_change"] is None
    assert any(a["planet"] == "Saturn" for a in before["applying_aspects"])


def test_void_answer_keeps_its_old_keys():
    pytest.importorskip("swisseph")
    result = _voc(datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc))
    for key in (
        "is_void",
        "current_sign",
        "moon_degree",
        "applying_aspects",
        "next_sign",
        "hours_until_sign_change",
        "advice",
    ):
        assert key in result
