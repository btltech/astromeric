"""Polar births, asteroid timing and one house rule for the whole chart."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

swe = pytest.importorskip("swisseph")
pytest.importorskip("flatlib")

from app.chart_service import (  # noqa: E402
    ASTEROID_POINTS,
    _get_house_for_longitude,
    _house_cusp_longitudes,
    build_natal_chart,
)

POLAR_PLACES = [
    ("Tromso", 69.6492, 18.9553, "Europe/Oslo"),
    ("Murmansk", 68.9585, 33.0827, "Europe/Moscow"),
    ("Longyearbyen", 78.2232, 15.6267, "Arctic/Longyearbyen"),
    ("Utqiagvik", 71.2906, -156.7886, "America/Anchorage"),
    ("McMurdo", -77.8419, 166.6863, "Antarctica/McMurdo"),
]
POLAR_BIRTHS = [
    ("1990-06-21", "12:00"),
    ("1990-12-21", "03:15"),
    ("1985-03-10", "18:40"),
]


def _profile(dob, time, lat, lon, tz, **extra):
    return {
        "name": "Made Up Person",
        "date_of_birth": dob,
        "time_of_birth": time,
        "latitude": lat,
        "longitude": lon,
        "timezone": tz,
        **extra,
    }


def _julian_day(dob, time, tz):
    local = datetime.fromisoformat(f"{dob}T{time}").replace(tzinfo=ZoneInfo(tz))
    utc = local.astimezone(timezone.utc)
    return swe.julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60.0)


def _separation(a, b):
    return abs((a - b + 180) % 360 - 180)


@pytest.mark.parametrize("place", POLAR_PLACES, ids=lambda p: p[0])
@pytest.mark.parametrize("birth", POLAR_BIRTHS, ids=lambda b: b[0])
def test_polar_births_get_the_real_sky(place, birth):
    _, lat, lon, tz = place
    dob, time = birth
    chart = build_natal_chart(_profile(dob, time, lat, lon, tz))

    assert chart["metadata"]["provider"] == "flatlib"
    jd = _julian_day(dob, time, tz)
    for name, body in (("Sun", swe.SUN), ("Moon", swe.MOON), ("Mars", swe.MARS)):
        expected = swe.calc_ut(jd, body)[0][0]
        planet = next(p for p in chart["planets"] if p["name"] == name)
        assert _separation(planet["absolute_degree"], expected) < 0.05, name

    assert len(chart["houses"]) == 12
    assert all(1 <= p["house"] <= 12 for p in chart["planets"])
    if chart["metadata"]["house_system"] != "Placidus":
        assert chart["metadata"]["house_system"] == "Porphyry"
        assert chart["metadata"]["house_system_requested"] == "Placidus"
        assert "Planet positions are exact" in chart["metadata"]["note"]


def test_midsummer_in_tromso_is_not_a_made_up_chart():
    # The Sun was at the very end of Gemini. The old fallback said 12 Cancer
    # here and other invented signs elsewhere.
    chart = build_natal_chart(
        _profile("1990-06-21", "12:00", 69.6492, 18.9553, "Europe/Oslo")
    )
    sun = next(p for p in chart["planets"] if p["name"] == "Sun")
    assert sun["sign"] == "Gemini"
    assert sun["degree"] > 29.5
    assert chart["metadata"]["house_system"] == "Porphyry"


def test_ordinary_births_keep_placidus_and_carry_no_note():
    chart = build_natal_chart(
        _profile("1990-04-12", "08:30", 6.5244, 3.3792, "Africa/Lagos")
    )
    assert chart["metadata"]["house_system"] == "Placidus"
    assert "note" not in chart["metadata"]
    assert "house_system_requested" not in chart["metadata"]


def test_an_unknown_house_system_is_still_refused():
    with pytest.raises(ValueError):
        build_natal_chart(
            _profile(
                "1990-06-21",
                "12:00",
                69.6492,
                18.9553,
                "Europe/Oslo",
                house_system="nonsense",
            )
        )


@pytest.mark.parametrize(
    "tz, lat, lon",
    [
        ("Pacific/Auckland", -36.8485, 174.7633),
        ("America/Los_Angeles", 34.0522, -118.2437),
        ("Africa/Lagos", 6.5244, 3.3792),
    ],
)
def test_asteroids_are_computed_for_the_utc_instant(tz, lat, lon):
    dob, time = "1990-04-12", "08:30"
    chart = build_natal_chart(_profile(dob, time, lat, lon, tz))
    asteroids = {p["name"]: p for p in chart["points"] if p["name"] in ASTEROID_POINTS}
    if not asteroids:
        pytest.skip("asteroid ephemeris files not installed")
    jd = _julian_day(dob, time, tz)
    for name, point in asteroids.items():
        expected = swe.calc_ut(jd, ASTEROID_POINTS[name])[0][0]
        assert _separation(point["absolute_degree"], expected) < 0.001, name


@pytest.mark.parametrize(
    "dob, time",
    [
        ("1990-04-12", "08:30"),
        ("1984-11-02", "22:15"),
        ("1975-07-23", "03:40"),
        ("2001-01-30", "15:05"),
    ],
)
def test_every_body_is_placed_by_the_same_house_rule(dob, time):
    chart = build_natal_chart(_profile(dob, time, 51.5072, -0.1276, "Europe/London"))
    cusps = _house_cusp_longitudes(chart["houses"])
    bodies = chart["planets"] + chart["points"]
    assert len(bodies) > 12
    for body in bodies:
        assert body["house"] == _get_house_for_longitude(
            body["absolute_degree"], cusps
        ), body["name"]


def test_a_body_just_before_a_cusp_stays_in_its_own_house():
    cusps = [float(i * 30) for i in range(12)]
    assert _get_house_for_longitude(29.0, cusps) == 1
    assert _get_house_for_longitude(30.0, cusps) == 2
    assert _get_house_for_longitude(359.9, cusps) == 12
