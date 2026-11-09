from datetime import date


def test_get_all_habits_empty_list(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    response = client.get("/habits/get-all", headers=headers)
    assert response.status_code == 200
    assert response.json() == []


def test_habit_crud_ownership(client, auth_headers):
    headers = {"Authorization": auth_headers["Authorization"]}
    payload = {
        "title": "Read",
        "description": "Daily reading",
        "start_date": date.today().isoformat(),
        "end_date": date.today().isoformat(),
        "frequency_type": "daily",
        "frequency_value": 1,
        "target_value": 1,
        "target_unit": "count",
    }
    create = client.post("/habits/create", headers=headers, json=payload)
    assert create.status_code == 200

    listing = client.get("/habits/get-all", headers=headers)
    assert listing.status_code == 200
    habits = listing.json()
    assert len(habits) == 1
    assert habits[0]["title"] == "Read"
