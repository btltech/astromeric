"""The day score: what today's sky does to a birth chart, hard days included."""

from datetime import date, timedelta

import pytest

from app.products.forecast import (
    _PERSONAL_DAY_NUDGE,
    _PERSONAL_MONTH_NUDGE,
    _overall_score,
    _ratings,
    _transit_balance,
)

NO_CYCLES = {"cycles": {}}
EASY = {"general": 0.5, "career": 0.3, "love": 0.3}
HARD = {"challenge": 0.8}


def _result(*blocks):
    return {"selected_blocks": list(blocks)}


def _transit(weights, weight=1.0, source="Transit Sun trine natal Moon"):
    return {"source": source, "weight": weight, "weights": weights}


def _score(*blocks, numerology=NO_CYCLES, scope="daily"):
    return _overall_score(_transit_balance(_result(*blocks)), numerology, scope)


def test_a_quiet_sky_scores_in_the_middle():
    assert 5.5 <= _score() <= 6.5


def test_hard_aspects_pull_the_score_down():
    hard_day = _score(*[_transit(HARD) for _ in range(6)])
    assert hard_day < 4.0
    assert hard_day >= 2.5


def test_easy_aspects_lift_the_score():
    easy_day = _score(*[_transit(EASY) for _ in range(6)])
    assert 7.0 < easy_day <= 9.8


def test_each_extra_hard_aspect_lowers_the_score():
    scores = [
        _score(*([_transit(EASY)] * 4 + [_transit(HARD)] * hard)) for hard in range(7)
    ]
    assert scores == sorted(scores, reverse=True)
    assert scores[0] > scores[-1] + 2.0


def test_a_tight_aspect_counts_more_than_a_wide_one():
    assert _score(_transit(HARD, weight=1.5)) < _score(_transit(HARD, weight=0.2))


def test_the_birth_chart_itself_does_not_move_the_score():
    natal = [
        {"source": "Sun in Aries", "weight": 3.0, "weights": {"general": 2.0}},
        {"source": "Mars square Saturn", "weight": 3.0, "weights": HARD},
        {"source": "Personal Day 4", "weight": 2.0, "weights": {"career": 1.0}},
    ]
    transits = [_transit(EASY), _transit(HARD)]
    assert _score(*transits) == _score(*transits, *natal)


def test_numerology_nudges_but_never_decides():
    for table in (_PERSONAL_DAY_NUDGE, _PERSONAL_MONTH_NUDGE):
        assert set(table) == set(range(1, 10))
        assert abs(sum(table.values())) < 1e-9
        assert max(abs(v) for v in table.values()) <= 0.3

    def numerology(day):
        return {"cycles": {"personal_day": {"number": day}}}

    hard = [_transit(HARD) for _ in range(6)]
    best = max(_score(*hard, numerology=numerology(d)) for d in range(1, 10))
    assert best < 4.5


def test_ratings_follow_the_day_and_stay_one_to_five():
    quiet = _ratings(_result(), NO_CYCLES)
    easy = _ratings(_result(*[_transit(EASY, weight=1.5) for _ in range(8)]), NO_CYCLES)
    hard = _ratings(_result(*[_transit(HARD, weight=1.5) for _ in range(8)]), NO_CYCLES)
    assert set(quiet) == {"love", "career", "emotional", "general"}
    for ratings in (quiet, easy, hard):
        assert all(1 <= value <= 5 for value in ratings.values())
    assert all(easy[topic] > hard[topic] for topic in easy)
    assert easy["general"] >= 4
    assert hard["general"] <= 2


def test_real_forecasts_spread_across_the_scale():
    pytest.importorskip("swisseph")
    pytest.importorskip("flatlib")
    from app.products.forecast import build_forecast

    profile = {
        "name": "Test Person",
        "date_of_birth": "1990-04-12",
        "time_of_birth": "08:30",
        "latitude": 6.5244,
        "longitude": 3.3792,
        "timezone": "Africa/Lagos",
    }
    start = date(2026, 12, 12)
    scores = []
    ratings = set()
    for offset in range(0, 120, 2):
        day = (start + timedelta(days=offset)).isoformat()
        forecast = build_forecast(profile, scope="daily", target_date=day)
        scores.append(forecast["overall_score"])
        ratings.add(tuple(sorted(forecast["ratings"].items())))

    assert all(2.5 <= score <= 9.8 for score in scores)
    assert min(scores) < 4.5
    assert max(scores) > 7.5
    # Ratings used to be 3 for every topic on every day.
    assert len(ratings) > 10
