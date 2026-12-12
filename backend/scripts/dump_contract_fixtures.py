"""Save real server responses for the apps' decoding tests.

The iOS, Android and web apps each read these responses into their own models.
A field renamed on the server still answers 200, and the screen that needed it
simply shows an error on the device. The app test suites decode the files
written here with their real models, so that kind of break fails a test.

Run after changing any response an app reads:

    cd backend && python scripts/dump_contract_fixtures.py

Everyone in here is made up.
"""

from __future__ import annotations

import json
import os
import secrets
import sys
from pathlib import Path

os.environ.setdefault("TESTING", "1")
BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("EPHEMERIS_PATH", str(BACKEND / "app" / "ephemeris"))

from starlette.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

OUT = BACKEND.parent / "contract-fixtures" / "server"


def person(name, dob, tob, lat, lon, tz, place):
    data = {
        "name": name,
        "date_of_birth": dob,
        "latitude": lat,
        "longitude": lon,
        "timezone": tz,
        "place_of_birth": place,
        "house_system": "Placidus",
    }
    if tob:
        data["time_of_birth"] = tob
    return data


PEOPLE = {
    # Birth time and place known: the ordinary case.
    "full": person(
        "Tunde Example", "1990-04-12", "08:30", 6.5244, 3.3792, "Africa/Lagos", "Lagos"
    ),
    # No birth time: houses and rising sign are unknown.
    "no_time": person(
        "Mina Example", "1995-08-20", None, 40.7128, -74.006, "America/New_York", "NYC"
    ),
    # Inside the Arctic Circle in midsummer: Placidus houses do not exist.
    "polar": person(
        "Liv Example", "1988-06-21", "12:00", 69.6492, 18.9553, "Europe/Oslo", "Tromso"
    ),
}
PARTNER = person(
    "Ada Example", "1984-11-02", "22:15", 51.5072, -0.1276, "Europe/London", "London"
)


def calls(p):
    prof = {"profile": p}
    pair = {"person_a": p, "person_b": PARTNER}
    lat, lon, tz = p["latitude"], p["longitude"], p["timezone"]
    timing = {"activity": "business_meeting", "profile": p}
    yield "charts_natal", "POST", "/v2/charts/natal", prof, None
    yield "charts_progressed", "POST", "/v2/charts/progressed", prof, None
    yield "charts_solar_arc", "POST", "/v2/charts/solar-arc", prof, None
    yield "charts_lunar_return", "POST", "/v2/charts/lunar-return", prof, None
    yield "charts_profections", "POST", "/v2/charts/profections", prof, None
    yield "charts_declinations", "POST", "/v2/charts/declinations", prof, None
    yield "charts_relocation", "POST", "/v2/charts/relocation", {
        **prof,
        "new_latitude": 35.6762,
        "new_longitude": 139.6503,
        "new_timezone": "Asia/Tokyo",
    }, None
    yield "charts_synastry", "POST", "/v2/charts/synastry", pair, None
    yield "charts_composite", "POST", "/v2/charts/composite", pair, None
    yield "compat_romantic", "POST", "/v2/compatibility/romantic", pair, None
    yield "compat_friendship", "POST", "/v2/compatibility/friendship", pair, None
    yield "daily_affirmation", "POST", "/v2/daily/affirmation", p, None
    yield "daily_brief", "POST", "/v2/daily/brief", p, None
    yield "daily_do_dont", "POST", "/v2/daily/do-dont", p, None
    yield "daily_forecast", "POST", "/v2/daily/forecast", p, None
    yield "daily_reading", "POST", "/v2/daily/reading", p, None
    for scope in ("daily", "weekly", "monthly"):
        yield f"forecast_{scope}", "POST", f"/v2/forecasts/{scope}", {
            **prof,
            "scope": scope,
        }, None
    yield "moon_ritual", "POST", "/v2/moon/ritual", prof, None
    yield "numerology_core", "POST", "/v2/numerology/core", prof, None
    yield "numerology_profile", "POST", "/v2/numerology/profile", {
        **prof,
        "include_extended": True,
    }, None
    yield "numerology_compatibility", "POST", "/v2/numerology/compatibility", {
        **prof,
        "person_b": PARTNER,
    }, None
    yield "timing_advice", "POST", "/v2/timing/advice", timing, None
    yield "timing_advice_located", "POST", "/v2/timing/advice", {
        **timing,
        "latitude": lat,
        "longitude": lon,
        "tz": tz,
    }, None
    yield "timing_best_days", "POST", "/v2/timing/best-days", {
        **timing,
        "days_ahead": 7,
        "latitude": lat,
        "longitude": lon,
        "tz": tz,
    }, None
    yield "transits_daily", "POST", "/v2/transits/daily", prof, None
    yield "transits_upcoming_exact", "POST", "/v2/transits/upcoming-exact", prof, {
        "days_ahead": 30
    }
    yield "year_ahead", "POST", "/v2/year-ahead/forecast", prof, None
    yield "life_phase", "POST", "/v2/year-ahead/life-phase", p, None


SHARED = [
    ("moon_phase", "GET", "/v2/moon/phase", None, None),
    ("daily_moon_phase", "GET", "/v2/daily/moon-phase", None, None),
    ("moon_upcoming", "GET", "/v2/moon/upcoming", None, None),
    ("sky_planets", "GET", "/v2/sky/planets", None, None),
    ("timing_activities", "GET", "/v2/timing/activities", None, None),
    ("daily_tarot", "POST", "/v2/daily/tarot", None, None),
    ("daily_yes_no", "POST", "/v2/daily/yes-no", None, {"question": "Should I go?"}),
    ("relationships_venus_status", "GET", "/v2/relationships/venus-status", None, None),
    ("relationships_phases", "GET", "/v2/relationships/phases", None, None),
    ("relationships_events", "GET", "/v2/relationships/events", None, None),
    ("relationships_best_days", "GET", "/v2/relationships/best-days/Aries", None, None),
    ("relationships_timing", "POST", "/v2/relationships/timing", {
        "sun_sign": "Aries",
        "partner_sign": "Libra",
    }, None),
    ("relationships_timeline", "POST", "/v2/relationships/timeline", {
        "sun_sign": "Aries",
        "partner_sign": "Libra",
    }, None),
    ("learning_modules", "GET", "/v2/learning/modules", None, None),
    ("learning_glossary", "GET", "/v2/learning/glossary", None, None),
    ("journal_prompts", "GET", "/v2/journal/prompts", None, None),
    ("fixed_stars", "POST", "/v2/charts/fixed-stars", {
        "planets": [
            {"name": "Sun", "longitude": 69.9},
            {"name": "Moon", "longitude": 147.6},
            {"name": "Mars", "longitude": 204.2},
        ],
        "orb": 1.5,
    }, None),
]


def save(folder: str, name: str, response) -> bool:
    target = OUT / folder
    target.mkdir(parents=True, exist_ok=True)
    ok = response.status_code == 200
    if ok:
        (target / f"{name}.json").write_text(
            json.dumps(response.json(), ensure_ascii=False, separators=(",", ":"))
            + "\n"
        )
    else:
        print(f"  {folder}/{name}: HTTP {response.status_code} {response.text[:160]}")
    return ok


def owner_flows(client: TestClient) -> int:
    """Habits and friends, which need a per-install key."""
    saved = 0
    key = {"X-Owner-Key": secrets.token_hex(32)}
    created = client.post(
        "/v2/habits/create",
        json={"name": "Morning walk", "category": "exercise", "frequency": "daily"},
        headers=key,
    )
    saved += save("shared", "habits_create", created)
    if created.status_code == 200:
        habit_id = created.json()["data"]["id"]
        saved += save(
            "shared",
            "habits_log_entry",
            client.post(
                "/v2/habits/log-entry",
                json={"habit_id": habit_id, "completed": True},
                headers=key,
            ),
        )
        saved += save("shared", "habits_list", client.get("/v2/habits/list", headers=key))
        saved += save(
            "shared",
            "habits_delete",
            client.delete(f"/v2/habits/habit/{habit_id}", headers=key),
        )
    friend = {
        "id": "friend-1",
        "name": PARTNER["name"],
        "date_of_birth": PARTNER["date_of_birth"],
        "time_of_birth": PARTNER["time_of_birth"],
        "latitude": PARTNER["latitude"],
        "longitude": PARTNER["longitude"],
        "timezone": PARTNER["timezone"],
        "relationship_type": "friendship",
    }
    saved += save(
        "shared",
        "friends_add",
        client.post("/v2/friends/add", json={"friend": friend}, headers=key),
    )
    saved += save("shared", "friends_list", client.get("/v2/friends/list", headers=key))
    saved += save(
        "shared",
        "friends_compare_all",
        client.post(
            "/v2/friends/compare-all",
            json={"owner_profile": PEOPLE["full"]},
            headers=key,
        ),
    )
    client.delete("/v2/friends/remove/friend-1", headers=key)
    return saved


def main() -> int:
    client = TestClient(app, raise_server_exceptions=False)
    total = saved = 0
    for name, method, path, body, params in SHARED:
        total += 1
        saved += save("shared", name, client.request(method, path, json=body, params=params))
    for tag, p in PEOPLE.items():
        for name, method, path, body, params in calls(p):
            total += 1
            saved += save(tag, name, client.request(method, path, json=body, params=params))
    owner = owner_flows(client)
    print(f"saved {saved + owner} responses to {OUT} ({total - saved} did not return 200)")
    return 0 if saved == total else 1


if __name__ == "__main__":
    sys.exit(main())
