"""
Dated sky events, checked against NASA.

Expected values come from NASA JPL Horizons planet positions and the NASA GSFC
eclipse pages for 2027 and 2028, not from the code under test.
"""

from datetime import date, datetime, timezone

import pytest
from app.engine.daily_features import check_retrograde_alerts
from app.engine.relationship_timeline import get_mars_transit, get_venus_transit
from app.engine.year_ahead import get_eclipses_for_year, get_ingresses_for_year
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    "year, expected",
    [
        (2027, ["02-06", "02-20", "07-18", "08-02", "08-17"]),
        (2028, ["01-12", "01-26", "07-06", "07-22", "12-31"]),
    ],
)
def test_eclipses_exist_after_2026(year, expected):
    dates = [e["date"] for e in get_eclipses_for_year(year)]
    assert dates == [f"{year}-{d}" for d in expected]


def test_planet_sign_changes_exist_after_2026():
    found = [(i["date"], i["planet"], i["sign"]) for i in get_ingresses_for_year(2027)]
    assert ("2027-07-26", "Jupiter", "Virgo") in found


@pytest.mark.parametrize(
    "day, sign",
    [
        (datetime(2026, 10, 15), "Scorpio"),
        (datetime(2026, 11, 10), "Libra"),
        (datetime(2026, 12, 20), "Scorpio"),
        (datetime(2027, 2, 15), "Capricorn"),
    ],
)
def test_venus_sign(day, sign):
    assert get_venus_transit(day)["sign"] == sign


def test_mars_sign():
    assert get_mars_transit(datetime(2026, 7, 5))["sign"] == "Gemini"


def test_mercury_retrograde_alert_in_2027():
    assert check_retrograde_alerts(date(2027, 2, 20))
    assert not check_retrograde_alerts(date(2027, 4, 1))


@pytest.mark.parametrize(
    "now, retrograde",
    [
        # Mercury and Venus were both retrograde on 1 Nov 2026, both direct on 3 Dec.
        (datetime(2026, 11, 1, 12, tzinfo=timezone.utc), True),
        (datetime(2026, 12, 3, 12, tzinfo=timezone.utc), False),
    ],
)
def test_do_dont_reports_retrogrades(monkeypatch, now, retrograde):
    from app.main import api
    from app.routers import daily_features

    monkeypatch.setattr(
        daily_features, "_resolve_profile_now", lambda profile: (now, now)
    )
    resp = TestClient(api).post(
        "/v2/daily/do-dont", json={"name": "Test", "date_of_birth": "1990-06-15"}
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["mercury_retrograde"] is retrograde
    assert data["venus_retrograde"] is retrograde
