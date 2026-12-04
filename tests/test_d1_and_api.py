import asyncio
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.d1 import (
    DatabaseError,
    LocalDatabase,
    execute_batch,
    fetch_one,
    to_py,
)
from app.rows import Row
from app.services.password_service import PasswordService
from database import get_db
from main import app, failed_routers, router_modules


class JsValue:
    def __init__(self, value):
        self.value = value

    def to_py(self):
        return self.value


class JsDatabase:
    """Minimal D1 stand-in whose results are JavaScript-like proxies."""

    def __init__(self):
        self.local = LocalDatabase()
        self.local.apply_migrations()

    def prepare(self, sql):
        return JsStatement(self.local, sql)

    async def batch(self, statements):
        pairs = [(statement.sql, statement.params) for statement in statements]
        outputs = self.local.execute_batch(pairs)
        return JsValue(
            [
                {
                    "results": [row.to_dict() for row in item["rows"]],
                    "success": True,
                    "meta": {
                        "changes": item["changes"],
                        "last_row_id": item["last_row_id"],
                    },
                }
                for item in outputs
            ]
        )


class JsStatement:
    def __init__(self, local: LocalDatabase, sql: str):
        self.local = local
        self.sql = sql
        self.params = ()

    def bind(self, *params):
        self.params = params
        return self

    async def first(self):
        row = self.local.fetch_one(self.sql, self.params)
        if row is None:
            return None
        return JsValue(row.to_dict())

    async def all(self):
        rows = self.local.fetch_all(self.sql, self.params)
        return JsValue(
            {
                "results": [row.to_dict() for row in rows],
                "success": True,
                "meta": {},
            }
        )

    async def run(self):
        result = self.local.execute(self.sql, self.params)
        return JsValue(
            {
                "success": True,
                "meta": {
                    "changes": result["changes"],
                    "last_row_id": result["last_row_id"],
                },
            }
        )


@pytest.fixture()
def database():
    db = LocalDatabase()
    db.apply_migrations()
    return db


@pytest.fixture()
def client(database):
    async def override_db():
        return database

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_check_username_does_not_use_a_thread(client, monkeypatch):
    def _no_threads(*_args, **_kwargs):
        raise RuntimeError("can't start new thread")

    monkeypatch.setattr("fastapi.dependencies.utils.run_in_threadpool", _no_threads)
    available = client.get("/auth/check-username", params={"username": "ada"})
    assert available.status_code == 200, available.text
    missing = client.get("/habits/get-all")
    assert missing.status_code == 403


def test_every_router_imports():
    assert failed_routers == {}
    assert len(router_modules) == 11


def test_to_py_unwraps_nested_proxies():
    payload = JsValue({"results": [JsValue({"id": 1})], "meta": JsValue({"changes": 1})})
    converted = to_py(payload)
    assert converted["results"][0]["id"] == 1
    assert converted["meta"]["changes"] == 1


def test_js_proxy_query_and_batch_rollback(database):
    js_db = JsDatabase()

    async def _query():
        return await fetch_one(js_db, "SELECT 1 AS connected")

    row = asyncio.run(_query())
    assert isinstance(row, Row)
    assert int(row.connected) == 1

    async def _failing_batch():
        await execute_batch(
            database,
            [
                (
                    """
                    INSERT INTO users (
                        username, email, password, first_name, last_name, timezone,
                        last_login_at, created_at, created_by, updated_at, updated_by
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, 0)
                    """,
                    (
                        "ada",
                        "ada@example.com",
                        "hash",
                        "Ada",
                        "Lovelace",
                        "UTC",
                        "2026-01-01T00:00:00+00:00",
                        "2026-01-01T00:00:00+00:00",
                        "2026-01-01T00:00:00+00:00",
                    ),
                ),
                ("INSERT INTO missing_table (id) VALUES (1)", ()),
            ],
        )

    with pytest.raises(DatabaseError):
        asyncio.run(_failing_batch())
    leftover = database.fetch_one(
        "SELECT id FROM users WHERE username = ?", ("ada",)
    )
    assert leftover is None


def test_password_round_trip():
    service = PasswordService()
    hashed = service.hash_password("correct horse")
    assert hashed.startswith("d1pbkdf2$")
    assert service.verify_password("correct horse", hashed) is True
    assert service.verify_password("wrong", hashed) is False
    assert service.verify_password("correct horse", "$2b$12$not-valid") is False


def _auth(client: TestClient):
    register = client.post(
        "/auth/register",
        json={
            "username": "ada",
            "email": "ada@example.com",
            "password": "correct-horse",
            "first_name": "Ada",
            "last_name": "Lovelace",
            "timezone": "UTC",
        },
    )
    assert register.status_code == 200, register.text
    login = client.post(
        "/auth/login",
        json={"username": "ada", "password": "correct-horse"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_login_habit_schedule_and_dashboard(client):
    headers = _auth(client)
    me = client.get("/auth/me", headers=headers)
    assert me.status_code == 200
    body = me.json()
    assert body["username"] == "ada"
    assert body["is_active"] is True

    created = client.post(
        "/habits/create",
        headers=headers,
        json={
            "title": "Read",
            "description": "Ten pages",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "frequency_type": "daily",
            "frequency_value": 1,
            "target_value": 1,
            "target_unit": "count",
        },
    )
    assert created.status_code == 200, created.text
    habits = client.get("/habits/get-all", headers=headers)
    assert habits.status_code == 200
    habit_id = habits.json()[0]["id"]

    replaced = client.put(
        "/habit-schedule/replace",
        headers=headers,
        json={
            "habit_id": habit_id,
            "schedules": [
                {"day_of_week": 0, "target_time": "08:00:00", "is_active": True},
                {"day_of_week": 2, "target_time": "08:00:00", "is_active": True},
            ],
        },
    )
    assert replaced.status_code == 200, replaced.text
    schedules = client.get("/habit-schedule/get-all", headers=headers)
    assert schedules.status_code == 200
    assert len(schedules.json()) == 2

    duplicate = client.put(
        "/habit-schedule/replace",
        headers=headers,
        json={
            "habit_id": habit_id,
            "schedules": [
                {"day_of_week": 0, "target_time": "08:00:00", "is_active": True},
                {"day_of_week": 0, "target_time": "08:00:00", "is_active": True},
            ],
        },
    )
    assert duplicate.status_code == 400
    schedules_after = client.get("/habit-schedule/get-all", headers=headers)
    assert len(schedules_after.json()) == 2

    completed = client.post(
        "/habit-completion/complete",
        headers=headers,
        json={
            "habit_id": habit_id,
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "value": 1,
            "source": "manual",
        },
    )
    assert completed.status_code == 200, completed.text

    dashboard = client.get("/dashboard/today", headers=headers)
    assert dashboard.status_code == 200, dashboard.text
    streak = client.get(f"/streaks/habit/{habit_id}/current", headers=headers)
    assert streak.status_code == 200, streak.text

    settings = client.get("/user-settings/", headers=headers)
    assert settings.status_code == 200
    assert settings.json()["theme"] == "system"

    public = client.get("/public/ada")
    assert public.status_code == 200
    assert public.json()["habits"] == []


def test_database_health(client):
    response = client.get("/health/database")
    assert response.status_code == 200
    assert response.json()["connected"] is True


def test_refresh_rotates_session(client, database):
    headers = _auth(client)
    login = client.post(
        "/auth/login",
        json={"username": "ada", "password": "correct-horse"},
    )
    refresh_token = login.json()["refresh_token"]
    refreshed = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["refresh_token"] != refresh_token
    again = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert again.status_code == 401
    assert headers["Authorization"].startswith("Bearer ")
    row = database.fetch_one(
        "SELECT id, created_by FROM users WHERE username = ?", ("ada",)
    )
    settings_row = database.fetch_one(
        "SELECT user_id FROM user_settings WHERE user_id = ?", (row.id,)
    )
    assert int(row.created_by) == int(row.id)
    assert settings_row is not None
    assert int(settings_row.user_id) == int(row.id)
