from datetime import date


def test_users_me(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    response = client.get("/users/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["username"] == auth_headers["username"]


def test_auth_me(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    response = client.get("/auth/me", headers=headers)
    assert response.status_code == 200


def test_check_username_available(client):
    response = client.get("/auth/check-username", params={"username": "brand_new_user"})
    assert response.status_code == 200
    assert response.json()["available"] is True


def test_export_data(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    response = client.get("/users/me/export", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert "user" in body
    assert "habits" in body


def test_insights_empty(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    response = client.get("/insights", headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_sessions_list(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    response = client.get("/auth/sessions", headers=headers)
    assert response.status_code == 200
    assert len(response.json()["sessions"]) >= 1


def test_update_timezone(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    response = client.put(
        f"/users/{auth_headers['username']}/timezone",
        headers=headers,
        params={"timezone": "Asia/Kolkata"},
    )
    assert response.status_code == 200

    profile = client.get("/users/me", headers=headers)
    assert profile.json()["timezone"] == "Asia/Kolkata"


def test_update_timezone_rejects_invalid_zone(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    response = client.put(
        f"/users/{auth_headers['username']}/timezone",
        headers=headers,
        params={"timezone": "Not/A_Real_Zone"},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid timezone"


def test_undo_miss(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    today = date.today()
    habit = {
        "title": "Miss test",
        "description": "x",
        "start_date": today.isoformat(),
        "end_date": today.isoformat(),
        "frequency_type": "daily",
        "frequency_value": 1,
        "target_value": 1,
        "target_unit": "count",
    }
    client.post("/habits/create", headers=headers, json=habit)
    habit_id = client.get("/habits/get-all", headers=headers).json()[0]["id"]
    client.post(
        "/habit-schedule/create",
        headers=headers,
        json={
            "habit_id": habit_id,
            "day_of_week": today.weekday(),
            "target_time": "09:00:00",
        },
    )
    miss = client.post(f"/habit-tracking/miss-habit/{habit_id}", headers=headers)
    assert miss.status_code == 200
    undo = client.post(f"/habit-tracking/undo-miss/{habit_id}", headers=headers)
    assert undo.status_code == 200
