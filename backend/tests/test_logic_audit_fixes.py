"""Regression tests for the first batch of fixes from docs/LOGIC_AUDIT.md."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.engine import moon_phases
from app.engine.astrology import get_zodiac_sign
from app.engine.guidance import _calculate_power_hour
from app.engine.numerology_extended import calculate_personal_year
from app.engine.planetary_timing import (
    calculate_planetary_hours,
    get_current_planetary_hour,
)
from app.engine.year_ahead import (
    calculate_eclipse_impact,
    calculate_solar_return_date,
    get_personal_year_number,
)

NEW_YORK = {"latitude": 40.7128, "longitude": -74.006, "timezone": "America/New_York"}


def _hours(day: datetime):
    return calculate_planetary_hours(
        day, NEW_YORK["latitude"], NEW_YORK["longitude"], NEW_YORK["timezone"]
    )


# --- Planetary hours ------------------------------------------------------


@pytest.mark.parametrize(
    "day, ruler",
    [
        (24, "Moon"),  # Monday 24 June 2024
        (25, "Mars"),
        (26, "Mercury"),
        (27, "Jupiter"),
        (28, "Venus"),
        (29, "Saturn"),
        (30, "Sun"),
    ],
)
def test_first_hour_of_each_day_belongs_to_the_day_ruler(day, ruler):
    noon = datetime(2024, 6, day, 12, 0, tzinfo=ZoneInfo(NEW_YORK["timezone"]))
    assert _hours(noon)[0]["planet"] == ruler


def test_hour_before_sunrise_belongs_to_the_previous_night():
    tz = ZoneInfo(NEW_YORK["timezone"])
    early_tuesday = datetime(2024, 6, 25, 3, 0, tzinfo=tz)

    result = get_current_planetary_hour(
        early_tuesday,
        NEW_YORK["latitude"],
        NEW_YORK["longitude"],
        NEW_YORK["timezone"],
    )

    monday_night = [
        h
        for h in _hours(datetime(2024, 6, 24, 12, 0, tzinfo=tz))
        if h["start_dt"] <= early_tuesday < h["end_dt"]
    ]
    assert len(monday_night) == 1
    assert result["is_day"] is False
    assert result["planet"] == monday_night[0]["planet"]
    assert result["start"] == monday_night[0]["start"]


def test_power_hour_is_for_the_forecast_day_not_today():
    natal = {"planets": [], "metadata": {}}
    tz = ZoneInfo(NEW_YORK["timezone"])

    def power_hour(day: datetime) -> str:
        transit = {"planets": [], "metadata": {"datetime": day.isoformat()}}
        return _calculate_power_hour(natal, transit, **NEW_YORK)

    friday = power_hour(datetime(2024, 6, 28, 12, 0, tzinfo=tz))
    saturday = power_hour(datetime(2024, 6, 29, 12, 0, tzinfo=tz))

    # Friday opens with its own Venus hour; Saturday's first favourable hour is
    # Jupiter's, the second of the day.
    assert "(Venus hour)" in friday
    assert "(Jupiter hour)" in saturday
    assert friday != saturday


# --- Moon phase -----------------------------------------------------------


@pytest.mark.parametrize(
    "angle, name",
    [
        (0, "New Moon"),
        (20, "New Moon"),
        (30, "Waxing Crescent"),
        (90, "First Quarter"),
        (135, "Waxing Gibbous"),
        (180, "Full Moon"),
        (225, "Waning Gibbous"),
        (270, "Last Quarter"),
        (302, "Waning Crescent"),
        (340, "New Moon"),
    ],
)
def test_phase_names_are_centred_on_the_main_phases(monkeypatch, angle, name):
    monkeypatch.setattr(moon_phases, "moon_phase_angle", lambda _date: float(angle))

    result = moon_phases.calculate_moon_phase(datetime(2026, 1, 1))

    assert result["phase_name"] == name
    assert result["is_waxing"] == (angle < 180)


def test_two_days_after_new_moon_is_a_waxing_crescent():
    # The audit's live example: the app called this "New Moon".
    result = moon_phases.calculate_moon_phase(datetime(2026, 12, 11, 16, 0))

    assert result["phase_name"] == "Waxing Crescent"


def test_aware_times_are_converted_to_utc():
    lagos = datetime(2026, 12, 11, 17, 0, tzinfo=ZoneInfo("Africa/Lagos"))
    utc = datetime(2026, 12, 11, 16, 0)

    assert moon_phases.moon_phase_angle(lagos) == pytest.approx(
        moon_phases.moon_phase_angle(utc)
    )


def test_new_and_full_moon_match_the_almanac():
    pytest.importorskip("swisseph")
    start = datetime(2024, 4, 1)

    # 8 April 2024 total solar eclipse (new moon 18:21 UTC), full moon 23 April 23:49 UTC
    new_moon = moon_phases.next_phase_moment(0.0, start)
    full_moon = moon_phases.next_phase_moment(180.0, start)

    assert abs(new_moon - datetime(2024, 4, 8, 18, 21)) < timedelta(minutes=30)
    assert abs(full_moon - datetime(2024, 4, 23, 23, 49)) < timedelta(minutes=30)


def test_upcoming_events_list_every_new_and_full_moon_in_range():
    events = moon_phases.get_upcoming_moon_events(60, now=datetime(2024, 4, 1))

    kinds = [e["type"] for e in events]
    assert kinds.count("New Moon") == 2
    assert kinds.count("Full Moon") == 2
    assert [e["days_away"] for e in events] == sorted(e["days_away"] for e in events)
    for event in events:
        assert event["phase"] == event["type"]
        assert event["description"]
        assert event["datetime"].startswith(event["date"])


# --- Progressions ---------------------------------------------------------


def test_progressed_chart_moves_between_birthdays():
    pytest.importorskip("flatlib")
    from app.chart_service import build_progressed_chart

    profile = {
        "name": "Test",
        "date_of_birth": "1990-04-12",
        "time_of_birth": "08:30",
        "latitude": 6.5244,
        "longitude": 3.3792,
        "timezone": "Africa/Lagos",
    }

    def moon(target: str) -> float:
        chart = build_progressed_chart(profile, target)
        return next(p for p in chart["planets"] if p["name"] == "Moon")[
            "absolute_degree"
        ]

    # Both dates sit between the same two birthdays. Six months is half a
    # progressed day, so the Moon should have moved about six degrees.
    moved = (moon("2025-11-15") - moon("2025-05-15")) % 360
    assert 4 < moved < 9


# --- Year Ahead -----------------------------------------------------------


def test_leap_day_birthday_has_a_solar_return_every_year():
    assert calculate_solar_return_date("1992-02-29", 2027) == datetime(2027, 2, 28)
    assert calculate_solar_return_date("1992-02-29", 2028) == datetime(2028, 2, 29)


def test_eclipse_on_the_midheaven_is_found():
    eclipse = {"sign": "Aries", "degree": 10}
    natal = {
        "planets": [],
        "ascendant": {"absolute_degree": 200.0},
        "midheaven": {"absolute_degree": 11.0},
        "metadata": {"birth_time_assumed": False},
    }

    impact = calculate_eclipse_impact(eclipse, natal)

    assert impact is not None
    assert [i["name"] for i in impact["impacts"]] == ["Midheaven"]


def test_eclipse_ignores_angles_when_birth_time_is_unknown():
    eclipse = {"sign": "Aries", "degree": 10}
    natal = {
        "planets": [],
        "ascendant": {"absolute_degree": 10.0},
        "midheaven": {"absolute_degree": 11.0},
        "metadata": {"birth_time_assumed": True},
    }

    assert calculate_eclipse_impact(eclipse, natal) is None


@pytest.mark.parametrize("year", range(2024, 2032))
def test_year_ahead_uses_the_shared_personal_year(year):
    for dob in ("1990-07-15", "1985-11-29", "2001-02-09", "1978-12-25"):
        assert get_personal_year_number(dob, year) == calculate_personal_year(dob, year)


# --- Sun sign -------------------------------------------------------------


def test_sun_sign_follows_the_real_sun_on_boundary_days():
    pytest.importorskip("swisseph")

    # In 2000 the Sun entered Aries on 20 March at 07:35 UTC, a day before the
    # calendar table's 21 March.
    assert get_zodiac_sign("2000-03-20") == "Aries"
    assert get_zodiac_sign("2000-03-20", "02:00", "UTC") == "Pisces"
    assert get_zodiac_sign("2000-03-20", "09:00", "Africa/Lagos") == "Aries"
    assert get_zodiac_sign("2000-03-20", "08:00", "Africa/Lagos") == "Pisces"


def test_sun_sign_survives_an_unusable_birth_time():
    assert get_zodiac_sign("1990-08-01", "noon", "Nowhere/Invalid") == "Leo"


# --- Timing advice --------------------------------------------------------


def test_timing_advice_reads_todays_sky_not_the_birth_chart(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import api
    from app.routers import timing

    seen = {}

    def fake_advice(**kwargs):
        seen.update(kwargs)
        return {"activity": "x", "today": {}, "best_upcoming": []}

    monkeypatch.setattr(timing, "get_timing_advice", fake_advice)

    response = TestClient(api).post(
        "/v2/timing/advice",
        json={
            "activity": "business_meeting",
            "latitude": 6.5244,
            "longitude": 3.3792,
            "tz": "Africa/Lagos",
            "profile": {
                "name": "Test",
                "date_of_birth": "1990-04-12",
                "time_of_birth": "08:30",
                "latitude": 6.5244,
                "longitude": 3.3792,
                "timezone": "Africa/Lagos",
            },
        },
    )

    assert response.status_code == 200
    metadata = seen["transit_chart"]["metadata"]
    assert metadata["chart_type"] == "transit"
    # Cast for now, so it cannot carry the 1990 birth date.
    assert not metadata["datetime"].startswith("1990")


# --- Personal cycles ------------------------------------------------------


def test_personal_cycles_are_always_one_to_nine():
    from app.engine.numerology_extended import (
        calculate_personal_day,
        calculate_personal_month,
    )
    from app.numerology_engine import build_numerology

    # 9 February in 2025: 2 + 9 + 2025 = 2036 -> 11, which used to be kept as
    # a master year. It is a 2.
    assert calculate_personal_year("1990-02-09", 2025) == 2

    for year in range(2024, 2030):
        for dob in ("1990-02-09", "1985-11-29", "1978-12-25", "2001-07-04"):
            personal_year = calculate_personal_year(dob, year)
            assert 1 <= personal_year <= 9
            for month in range(1, 13):
                personal_month = calculate_personal_month(personal_year, month)
                assert 1 <= personal_month <= 9
                for day in (1, 9, 11, 20, 22, 29, 31):
                    assert 1 <= calculate_personal_day(personal_month, day) <= 9

    cycles = build_numerology(
        "Maria Yolanda Brown", "1990-02-09", datetime(2025, 9, 2)
    )["cycles"]
    assert cycles["personal_year"]["number"] == 2
    for key in ("personal_year", "personal_month", "personal_day"):
        assert 1 <= cycles[key]["number"] <= 9


def test_master_day_is_a_note_on_the_reading_not_the_day_number():
    from datetime import date, timedelta as delta

    from app.interpretation.numerology_library import MASTER_DAYS, daily_reading

    masters = 0
    day = date(2027, 1, 1)
    while day.year == 2027:
        # A master Personal Year reads the same as its root.
        reading = daily_reading(11, day)
        assert reading == daily_reading(2, day)
        assert 1 <= reading["personal_day"] <= 9
        assert 1 <= reading["personal_month"] <= 9
        if reading["master_day"] is not None:
            assert reading["master_day"] in MASTER_DAYS
            masters += 1
        day += delta(days=1)
    assert masters > 0
