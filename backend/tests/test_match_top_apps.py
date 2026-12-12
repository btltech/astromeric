"""Batch 3 of the logic audit: accented names, full tarot deck, transit alerts,
and the true void-of-course Moon."""

import re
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


# --- Year Ahead: Solar Return and monthly transits ---------------------------

PROFILE = {
    "name": "Test Person",
    "date_of_birth": "1990-04-12",
    "time_of_birth": "08:30",
    "latitude": 6.5244,
    "longitude": 3.3792,
    "timezone": "Africa/Lagos",
}


def _year_ahead(profile=PROFILE, year=2027):
    pytest.importorskip("swisseph")
    pytest.importorskip("flatlib")
    from app.chart_service import build_natal_chart
    from app.engine.year_ahead import build_year_ahead_forecast

    natal = build_natal_chart(profile)
    return natal, build_year_ahead_forecast(profile, natal, year)


def test_solar_return_is_the_exact_moment_the_sun_returns():
    import swisseph as swe

    natal, forecast = _year_ahead()
    sr = forecast["solar_return"]
    moment = datetime.fromisoformat(sr["moment_utc"])
    jd = swe.julday(
        moment.year, moment.month, moment.day, moment.hour + moment.minute / 60
    )
    sun_then = swe.calc_ut(jd, swe.SUN)[0][0]
    natal_sun = next(p for p in natal["planets"] if p["name"] == "Sun")
    gap = abs((sun_then - natal_sun["absolute_degree"] + 180) % 360 - 180)
    assert gap < 0.001  # one minute of time is about 0.0007 degrees
    assert sr["date"] == "2027-04-12"
    assert sr["timezone"] == "Africa/Lagos"
    assert sr["time"] in sr["description"]
    assert sr["chart"]["ascendant"]["sign"]
    assert 1 <= sr["chart"]["sun_house"] <= 12


def test_solar_return_without_a_birth_time_has_no_chart():
    _, forecast = _year_ahead({**PROFILE, "time_of_birth": None})
    sr = forecast["solar_return"]
    assert "date" in sr
    assert "chart" not in sr
    # Without a birth time the moment is only known to about half a day,
    # so no exact clock time is claimed.
    assert sr["approximate"] is True
    assert sr["time"] is None
    assert not re.search(r"\d{1,2}:\d{2}", sr["description"])
    assert "birth time" in sr["description"]


def test_months_list_exact_slow_planet_transits():
    import swisseph as swe

    natal, forecast = _year_ahead()
    months = forecast["monthly_forecasts"]
    transits = [t for m in months for t in m["transits"]]
    assert transits
    natal_sun = next(p for p in natal["planets"] if p["name"] == "Sun")
    # Saturn crosses this person's Sun (22 Aries) in May 2027 and again,
    # retrograde, in November.
    saturn_sun = [
        t
        for t in transits
        if t["planet"] == "Saturn"
        and t["natal_point"] == "Sun"
        and t["aspect"] == "conjunction"
    ]
    assert [t["date"][:7] for t in saturn_sun] == ["2027-05", "2027-11"]
    assert saturn_sun[1]["retrograde"] is True
    for t in saturn_sun:
        day = datetime.fromisoformat(t["date"])
        jd = swe.julday(day.year, day.month, day.day, 12.0)
        sat = swe.calc_ut(jd, swe.SATURN)[0][0]
        assert abs((sat - natal_sun["absolute_degree"] + 180) % 360 - 180) < 0.2
    for m in months:
        for t in m["transits"]:
            assert t["date"].startswith(f"2027-{m['month']:02d}")
        if m["transits"]:
            assert m["transits"][0]["planet"] in m["highlights"][0]


# --- Compatibility from the aspects between two charts ------------------------

ADA = {
    "name": "Ada Example",
    "date_of_birth": "1984-11-02",
    "time_of_birth": "22:15",
    "latitude": 51.5072,
    "longitude": -0.1276,
    "timezone": "Europe/London",
}


def test_compatibility_scores_the_aspects_between_both_charts():
    pytest.importorskip("swisseph")
    from app.products.compatibility import build_compatibility

    result = build_compatibility(PROFILE, ADA)
    names = [d["name"] for d in result["dimensions"]]
    assert names[0] == "Chart Connection"
    chart = result["score_breakdown"]["chart_connection"]
    assert chart["weight"] == "30%"
    assert chart["aspects"], "expected real aspects between the two charts"
    weights = [v["weight"] for v in result["score_breakdown"].values()]
    assert sum(int(w.rstrip("%")) for w in weights) == 100
    # Strengths now name real contacts between the charts.
    assert any(" their " in s for s in result["strengths"])
    assert 0 <= result["overall_score"] <= 100


def test_birth_time_changes_the_moon_used():
    pytest.importorskip("swisseph")
    from app.products.compatibility import build_compatibility

    # Born 1990-04-12 in Lagos: the Moon moved about 6 degrees in the day,
    # crossing from Scorpio into Sagittarius late on the 12th (UTC).
    early = build_compatibility({**PROFILE, "time_of_birth": "00:30"}, ADA)
    late = build_compatibility({**PROFILE, "time_of_birth": "23:30"}, ADA)
    moon = lambda r: r["score_breakdown"]["moon_connection"]["moon1"]  # noqa: E731
    assert early["score_breakdown"]["chart_connection"]["aspects"] != late[
        "score_breakdown"
    ]["chart_connection"]["aspects"] or moon(early) != moon(late)


def test_synastry_score_is_calibrated():
    pytest.importorskip("swisseph")
    import random
    import statistics

    from app.engine.synastry_score import (
        synastry_aspects,
        synastry_positions,
        synastry_score,
    )

    rng = random.Random(3)

    def person():
        return {
            "date_of_birth": f"{rng.randint(1965, 2005)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
            "time_of_birth": f"{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}",
            "timezone": "Europe/London",
        }

    scores = [
        synastry_score(
            synastry_aspects(synastry_positions(person()), synastry_positions(person()))
        )
        for _ in range(300)
    ]
    # About 65 with a rising sign, about 60 without (fewer contacts).
    assert 55 <= statistics.mean(scores) <= 70
    assert min(scores) < 45 and max(scores) > 85


def test_without_the_ephemeris_the_old_scoring_is_used(monkeypatch):
    import app.products.compatibility as pc

    monkeypatch.setattr(pc, "synastry_positions", lambda person: None)
    result = pc.build_compatibility(PROFILE, ADA)
    assert "chart_connection" not in result["score_breakdown"]
    assert result["score_breakdown"]["element_harmony"]["weight"] == "20%"


def test_tense_contacts_are_described_as_friction():
    from app.engine.synastry_score import describe

    text = describe(
        {
            "person_a_point": "Saturn",
            "person_b_point": "Jupiter",
            "aspect": "square",
            "effect": -0.4,
        }
    )
    assert "friction" in text


def test_named_contacts_read_differently_when_easy_or_hard():
    """A square must not get the same happy sentence as a trine."""
    from app.engine.synastry_score import _THEMES, describe

    def text(a, b, aspect, effect):
        return describe(
            {
                "person_a_point": a,
                "person_b_point": b,
                "aspect": aspect,
                "effect": effect,
            }
        )

    assert text("Venus", "Jupiter", "trine", 0.9).endswith("generosity and fun.")
    hard = text("Venus", "Jupiter", "square", -0.7)
    assert "generosity and fun" not in hard
    assert "excess" in hard
    assert "quick tempers" not in text("Mars", "Moon", "trine", 0.9)
    assert "quick tempers" in text("Mars", "Moon", "square", -0.7)
    for easy, tense in _THEMES.values():
        assert easy != tense


def test_year_ahead_and_transit_routes_know_when_the_birth_time_is_missing():
    """The routes must not fill in noon as if it were a real birth time."""
    pytest.importorskip("swisseph")
    from starlette.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    no_time = {
        "name": "Mina Example",
        "date_of_birth": "1995-08-20",
        "latitude": 40.7128,
        "longitude": -74.006,
        "timezone": "America/New_York",
    }
    r = client.post("/v2/year-ahead/forecast", json={"profile": no_time, "year": 2026})
    assert r.status_code == 200
    sr = r.json()["data"]["solar_return"]
    assert sr["approximate"] is True and sr["time"] is None
    assert "chart" not in sr
    months = r.json()["data"]["monthly_forecasts"]
    angles = {"Ascendant", "Midheaven"}
    assert not [t for m in months for t in m["transits"] if t["natal_point"] in angles]

    r = client.post(
        "/v2/transits/upcoming-exact?days_ahead=60", json={"profile": no_time}
    )
    assert r.status_code == 200
    assert not [t for t in r.json()["data"] if t["natal_point"] in angles]
