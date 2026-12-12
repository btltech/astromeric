import secrets
import warnings

from starlette.testclient import TestClient

from backend.app.main import app

# Suppress the deprecation warning - TestClient still works fine
warnings.filterwarnings("ignore", message="The 'app' shortcut is now deprecated")
client = TestClient(app)


def _owner():
    return {"X-Owner-Key": secrets.token_hex(32)}


def _create(headers, name="Drink water"):
    resp = client.post(
        "/v2/habits/create",
        json={"name": name, "category": "health", "frequency": "daily"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


def test_v2_habits_log_entry_accepts_int_habit_id():
    headers = _owner()
    habit_id_str = _create(headers)["id"]
    assert habit_id_str.isdigit()

    # iOS sends `habit_id` as an Int; accept it.
    log_payload = {"habit_id": int(habit_id_str), "completed": True, "note": None}
    resp = client.post("/v2/habits/log-entry", json=log_payload, headers=headers)
    assert resp.status_code == 200
    log_body = resp.json()
    assert log_body["status"] == "success"
    assert log_body["data"]["completed"] is True
    assert log_body["data"]["streak_days"] == 1

    # Whole seconds with an explicit UTC offset, which the apps' parsers need.
    listed = client.get("/v2/habits/list", headers=headers).json()["data"][0]
    last = listed["summary"]["last_completed"]
    assert last.endswith("Z") or last.endswith("+00:00")
    assert "." not in last


def test_habits_need_an_owner_key():
    for key in (None, "-1", "12345"):
        headers = {"X-Owner-Key": key} if key else {}
        assert client.get("/v2/habits/list", headers=headers).status_code == 403
        resp = client.post(
            "/v2/habits/create",
            json={"name": "x", "category": "health"},
            headers=headers,
        )
        assert resp.status_code == 403


def test_each_install_sees_only_its_own_habits():
    alice, bob = _owner(), _owner()
    habit = _create(alice, "Morning run")
    _create(bob, "Read")

    alice_list = client.get("/v2/habits/list", headers=alice).json()["data"]
    bob_list = client.get("/v2/habits/list", headers=bob).json()["data"]
    assert [h["name"] for h in alice_list] == ["Morning run"]
    assert [h["name"] for h in bob_list] == ["Read"]

    # Bob can't tick off, read or delete Alice's habit.
    resp = client.post(
        "/v2/habits/log-entry",
        json={"habit_id": habit["id"], "completed": True},
        headers=bob,
    )
    assert resp.status_code == 404
    assert client.get(f"/v2/habits/habit/{habit['id']}", headers=bob).status_code == 404
    client.delete(f"/v2/habits/habit/{habit['id']}", headers=bob)
    assert len(client.get("/v2/habits/list", headers=alice).json()["data"]) == 1


def test_ticking_twice_in_a_day_counts_once_and_unticking_undoes_it():
    headers = _owner()
    habit_id = _create(headers)["id"]
    for completed in (True, True):
        client.post(
            "/v2/habits/log-entry",
            json={"habit_id": habit_id, "completed": completed},
            headers=headers,
        )
    summary = client.get(f"/v2/habits/habit/{habit_id}", headers=headers).json()
    assert summary["data"]["completed_days"] == 1
    assert summary["data"]["current_streak"] == 1

    client.post(
        "/v2/habits/log-entry",
        json={"habit_id": habit_id, "completed": False},
        headers=headers,
    )
    summary = client.get(f"/v2/habits/habit/{habit_id}", headers=headers).json()
    assert summary["data"]["completed_days"] == 0
    assert summary["data"]["current_streak"] == 0


def test_old_small_ids_are_not_found():
    headers = _owner()
    _create(headers)
    resp = client.post(
        "/v2/habits/log-entry",
        json={"habit_id": 1, "completed": True},
        headers=headers,
    )
    assert resp.status_code == 404


def test_delete_removes_the_habit():
    headers = _owner()
    habit_id = _create(headers)["id"]
    resp = client.delete(f"/v2/habits/habit/{habit_id}", headers=headers)
    assert resp.json()["data"]["deleted"] is True
    assert client.get("/v2/habits/list", headers=headers).json()["data"] == []
