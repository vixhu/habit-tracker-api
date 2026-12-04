from datetime import date

from app.services.streak_calculator import (
    InternalDayStatus,
    scheduled_dates,
    streak_length_backward,
)


class HabitStub:
    start_date = date(2026, 10, 1)
    end_date = None


def test_streak_length_backward():
    habit = HabitStub()
    days = scheduled_dates(habit, set(range(7)), date(2026, 10, 1), date(2026, 10, 7))
    status = {
        d: InternalDayStatus.SUCCESS if i < 5 else InternalDayStatus.FAILURE
        for i, d in enumerate(days)
    }
    assert (
        streak_length_backward(days, status, date(2026, 10, 5), date(2026, 10, 7)) == 5
    )


def test_main_import():
    from main import app

    assert app.title == "Habit Tracker API"


def test_health_route():
    from fastapi.testclient import TestClient

    from main import app

    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] in {"ok", "degraded"}
