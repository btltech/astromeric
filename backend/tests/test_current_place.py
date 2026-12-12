"""Today, sunrise and planetary hours follow where the person is now."""

from datetime import datetime, timezone

import pytest

from app.engine.current_place import current_place, valid_timezone, zone_city

LAGOS_BIRTH = {
    "name": "Test Person",
    "date_of_birth": "1990-04-12",
    "time_of_birth": "08:30",
    "latitude": 6.5244,
    "longitude": 3.3792,
    "timezone": "Africa/Lagos",
}


def test_without_a_current_timezone_the_birth_place_is_used():
    assert current_place(LAGOS_BIRTH) == {
        "latitude": 6.5244,
        "longitude": 3.3792,
        "timezone": "Africa/Lagos",
    }


def test_same_zone_as_birth_keeps_the_exact_birth_place():
    here = current_place({**LAGOS_BIRTH, "current_timezone": "Africa/Lagos"})
    assert (here["latitude"], here["longitude"]) == (6.5244, 3.3792)


def test_living_in_london_uses_london():
    here = current_place({**LAGOS_BIRTH, "current_timezone": "Europe/London"})
    assert here["timezone"] == "Europe/London"
    assert here["latitude"] == pytest.approx(51.5, abs=0.1)
    assert here["longitude"] == pytest.approx(-0.13, abs=0.1)


@pytest.mark.parametrize("bad", ["", "   ", "Not/AZone", "../etc/passwd", None, 42])
def test_a_bad_timezone_falls_back_to_the_birth_place(bad):
    assert valid_timezone(bad) is None
    assert current_place({**LAGOS_BIRTH, "current_timezone": bad})["timezone"] == (
        "Africa/Lagos"
    )


def test_old_zone_names_are_understood():
    assert zone_city("Asia/Calcutta") == zone_city("Asia/Kolkata")
    assert zone_city("US/Eastern") == zone_city("America/New_York")
    assert zone_city("Europe/London") is not None


def test_works_with_profile_objects_too():
    from app.schemas import ProfilePayload

    profile = ProfilePayload(**LAGOS_BIRTH, current_timezone="Asia/Tokyo")
    here = current_place(profile)
    assert here["timezone"] == "Asia/Tokyo"
    assert here["latitude"] == pytest.approx(35.65, abs=0.2)


def test_the_forecast_day_rolls_over_where_the_person_is():
    from app.products.forecast import _resolve_anchor_datetime

    # 23:30 in London on 11 December is already 12 December in Tokyo.
    from unittest.mock import patch

    fixed = datetime(2026, 12, 11, 23, 30, tzinfo=timezone.utc)

    class _Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed if tz else fixed.replace(tzinfo=None)

    with patch("app.products.forecast.datetime", _Clock):
        london = _resolve_anchor_datetime(
            current_place({**LAGOS_BIRTH, "current_timezone": "Europe/London"}), None
        )
        tokyo = _resolve_anchor_datetime(
            current_place({**LAGOS_BIRTH, "current_timezone": "Asia/Tokyo"}), None
        )
    assert london.date().isoformat() == "2026-12-11"
    assert tokyo.date().isoformat() == "2026-12-12"


def test_forecast_power_hour_is_given_in_the_current_timezone():
    pytest.importorskip("swisseph")
    pytest.importorskip("flatlib")
    pytest.importorskip("astral")
    from app.products.forecast import build_forecast

    lagos = build_forecast(LAGOS_BIRTH, target_date="2026-12-14")
    tokyo = build_forecast(
        {**LAGOS_BIRTH, "current_timezone": "Asia/Tokyo"}, target_date="2026-12-14"
    )
    # Same chart, same day: the sky is identical, only the clock times move.
    assert lagos["charts"]["natal"]["planets"] == tokyo["charts"]["natal"]["planets"]
    lagos_time = lagos["guidance"]["embrace"]["time"]
    tokyo_time = tokyo["guidance"]["embrace"]["time"]
    assert lagos_time and tokyo_time
    assert lagos_time != tokyo_time


def test_old_clients_that_send_nothing_new_are_unchanged():
    from app.schemas import ProfilePayload

    profile = ProfilePayload(**LAGOS_BIRTH)
    assert profile.current_timezone is None
    assert current_place(profile)["timezone"] == "Africa/Lagos"
