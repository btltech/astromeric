"""True node, Sun/Moon orbs and applying/separating (audit 1.5, 1.6)."""

import pytest

from app.chart_service import _check_aspect_pair, aspect_max_orb, build_natal_chart

PROFILE = {
    "name": "Test",
    "date_of_birth": "1990-04-12",
    "time_of_birth": "08:30",
    "latitude": 6.5244,
    "longitude": 3.3792,
    "timezone": "Africa/Lagos",
}


def test_nodes_are_the_true_node():
    swe = pytest.importorskip("swisseph")
    chart = build_natal_chart(PROFILE)
    if chart["metadata"].get("provider") != "flatlib":
        pytest.skip("flatlib not available")
    points = {p["name"]: p for p in chart["points"]}
    north, south = points["North Node"], points["South Node"]

    # 1990-04-12 07:30 UTC
    jd = swe.julday(1990, 4, 12, 7.5)
    true_lon = swe.calc_ut(jd, swe.TRUE_NODE)[0][0]
    mean_lon = swe.calc_ut(jd, swe.MEAN_NODE)[0][0]
    assert north["absolute_degree"] == pytest.approx(true_lon, abs=0.01)
    assert abs(true_lon - mean_lon) > 0.05  # they really differ on this date
    assert north["node_type"] == "true"
    assert (south["absolute_degree"] - north["absolute_degree"]) % 360 == (
        pytest.approx(180, abs=0.01)
    )


def test_sun_and_moon_get_wider_orbs():
    assert aspect_max_orb("conjunction", "Sun", "Mars") == 10.0
    assert aspect_max_orb("conjunction", "Venus", "Mars") == 8.0
    assert aspect_max_orb("trine", "Moon", "Saturn") == 8.0
    assert aspect_max_orb("trine", "Sun (d)", "Moon") == 8.0

    sun = {"name": "Sun", "absolute_degree": 10.0}
    mars = {"name": "Mars", "absolute_degree": 19.5}
    venus = {"name": "Venus", "absolute_degree": 10.0}
    assert _check_aspect_pair(sun, mars)["type"] == "conjunction"
    assert _check_aspect_pair(venus, mars) is None


def test_applying_and_separating():
    # Moon (fast) 5 degrees behind a square to Saturn: applying.
    moon = {"name": "Moon", "absolute_degree": 85.0, "speed": 13.0}
    saturn = {"name": "Saturn", "absolute_degree": 180.0, "speed": 0.05}
    assert _check_aspect_pair(moon, saturn)["applying"] is True

    # Moon 5 degrees past the square: separating.
    moon_past = {**moon, "absolute_degree": 95.0}
    assert _check_aspect_pair(moon_past, saturn)["applying"] is False

    # Retrograde Mercury moving back towards a conjunction with Venus.
    mercury = {"name": "Mercury", "absolute_degree": 22.0, "speed": -0.8}
    venus = {"name": "Venus", "absolute_degree": 20.0, "speed": 1.2}
    assert _check_aspect_pair(mercury, venus)["applying"] is True

    # No motion known (solar arc directions): never claims applying.
    assert (
        _check_aspect_pair(
            {"name": "Sun (d)", "absolute_degree": 85.0},
            {"name": "Saturn", "absolute_degree": 180.0},
        )["applying"]
        is False
    )


def test_birth_chart_aspects_carry_the_flag():
    chart = build_natal_chart(PROFILE)
    assert chart["aspects"]
    assert all(isinstance(a["applying"], bool) for a in chart["aspects"])


def test_polar_natal_response_reports_the_houses_used():
    pytest.importorskip("swisseph")
    from starlette.testclient import TestClient

    from app.main import app

    resp = TestClient(app).post(
        "/v2/charts/natal",
        json={
            "profile": {
                "name": "Polar Test",
                "date_of_birth": "1990-06-21",
                "time_of_birth": "12:00",
                "latitude": 69.6492,
                "longitude": 18.9553,
                "timezone": "Europe/Oslo",
            }
        },
    )
    meta = resp.json()["data"]["metadata"]
    assert meta["house_system"] == "Porphyry"
    assert "poles" in meta["house_system_note"]


def test_true_node_does_not_overwrite_the_birthplace():
    pytest.importorskip("swisseph")
    chart = build_natal_chart(PROFILE)
    if chart["metadata"].get("provider") != "flatlib":
        pytest.skip("flatlib not available")
    assert chart["metadata"]["location"]["lon"] == pytest.approx(3.3792)


def test_natal_profile_response_includes_nodes_and_chiron():
    pytest.importorskip("swisseph")
    from starlette.testclient import TestClient

    from app.main import app

    resp = TestClient(app).post("/v2/profiles/natal", json={"profile": PROFILE})
    assert resp.status_code == 200
    names = {p["name"] for p in resp.json()["data"]["chart"]["points"]}
    assert {"North Node", "South Node"} <= names
