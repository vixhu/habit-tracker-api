import os
import uuid

os.environ["APP_ENV"] = "development"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["D1_BRIDGE_URL"] = ""
os.environ["D1_BRIDGE_SECRET"] = ""
os.environ["BOOTSTRAP_TABLES"] = "true"
os.environ["DEBUG_RETURN_OTP"] = "true"
os.environ["EMAIL_PROVIDER"] = "log"

import pytest
from fastapi.testclient import TestClient

from app.db_bootstrap import ensure_tables
from config import settings
from main import app

object.__setattr__(settings, "debug_return_otp", True)


@pytest.fixture()
def client():
    ensure_tables()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers(client):
    suffix = uuid.uuid4().hex[:8]
    username = f"user_{suffix}"
    password = "securepass1"
    client.post(
        "/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": password,
            "first_name": "Test",
            "last_name": "User",
            "timezone": "UTC",
        },
    )
    login = client.post(
        "/auth/login", json={"username": username, "password": password}
    )
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}", "username": username}
