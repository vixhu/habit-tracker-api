import json
from datetime import date, datetime, timezone

from fastapi import Depends, HTTPException

from app.d1 import execute, fetch_all, fetch_one
from app.services.habit_day_utils import (
    assert_habit_scheduled_on_date,
    assert_habit_trackable,
    assert_no_completion_or_skip_on_day,
    find_event_on_day,
    get_user_habit,
    utc_day_window,
)
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service
from database import get_db


def _now() -> datetime:
    return datetime.now(timezone.utc)


class HabitEventService:
    def __init__(
        self, db, user_service: UserService, validation_service: ValidationService
    ):
        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service

    def _miss_payload(self, event) -> dict:
        reason = None
        data = event.event_data if isinstance(event.event_data, dict) else {}
        reason = data.get("reason")
        return {
            "id": event.id,
            "habit_id": event.habit_id,
            "missed_at": event.event_date,
            "reason": reason,
        }

    async def _insert_event(self, user, habit, event_type: str, now: datetime) -> None:
        await execute(
            self.db,
            """
            INSERT INTO habit_events (
                user_id, habit_id, event_name, event_date, event_type,
                event_data, created_at, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user.id,
                habit.id,
                event_type,
                now,
                event_type,
                json.dumps({}),
                now,
                user.id,
            ),
        )

    async def skip_habit(self, habit_id, token):
        user = await self.user_service.get_user_from_token(token)
        habit = await get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)
        now = _now()
        today = now.date()
        await assert_habit_scheduled_on_date(self.db, habit, today)
        await assert_no_completion_or_skip_on_day(self.db, user, habit, today)
        await self._insert_event(user, habit, "skipped", now)
        return {"status": "success", "message": "Habit skipped successfully"}

    async def record_missed_habit(self, habit_id, token):
        user = await self.user_service.get_user_from_token(token)
        habit = await get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)
        now = _now()
        today = now.date()
        await assert_habit_scheduled_on_date(self.db, habit, today)
        await assert_no_completion_or_skip_on_day(self.db, user, habit, today)
        if (
            await find_event_on_day(self.db, user.id, habit.id, "missed", today)
            is not None
        ):
            raise HTTPException(status_code=400, detail="Habit already missed")
        await self._insert_event(user, habit, "missed", now)
        return {"status": "success", "message": "Habit missed successfully"}

    async def update_missed_reason(self, habit_id, miss_id, reason, token):
        user = await self.user_service.get_user_from_token(token)
        habit = await get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)
        miss_event = await fetch_one(
            self.db,
            """
            SELECT * FROM habit_events
            WHERE id = ? AND user_id = ? AND habit_id = ? AND event_type = 'missed'
            """,
            (miss_id, user.id, habit.id),
        )
        if miss_event is None:
            raise HTTPException(status_code=404, detail="Habit miss not found")
        data = miss_event.event_data if isinstance(miss_event.event_data, dict) else {}
        data = {**data, "reason": reason}
        await execute(
            self.db,
            "UPDATE habit_events SET event_data = ? WHERE id = ?",
            (json.dumps(data), miss_event.id),
        )
        return {"status": "success", "message": "Reason updated successfully"}

    async def undo_miss(self, habit_id, token):
        user = await self.user_service.get_user_from_token(token)
        habit = await get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)
        today = _now().date()
        existing_miss = await find_event_on_day(
            self.db, user.id, habit.id, "missed", today
        )
        if existing_miss is None:
            raise HTTPException(status_code=400, detail="Habit not missed today")
        await execute(
            self.db, "DELETE FROM habit_events WHERE id = ?", (existing_miss.id,)
        )
        return {"status": "success", "message": "Miss undone successfully"}

    async def undo_skip(self, habit_id, token):
        user = await self.user_service.get_user_from_token(token)
        habit = await get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)
        today = _now().date()
        await assert_habit_scheduled_on_date(self.db, habit, today)
        existing_skip = await find_event_on_day(
            self.db, user.id, habit.id, "skipped", today
        )
        if existing_skip is None:
            raise HTTPException(status_code=400, detail="Habit not skipped")
        await execute(
            self.db, "DELETE FROM habit_events WHERE id = ?", (existing_skip.id,)
        )
        return {"status": "success", "message": "Skip undone successfully"}

    async def list_missed_habits(self, token):
        user = await self.user_service.get_user_from_token(token)
        misses = await fetch_all(
            self.db,
            """
            SELECT * FROM habit_events
            WHERE user_id = ? AND event_type = 'missed'
            ORDER BY event_date DESC
            """,
            (user.id,),
        )
        return [self._miss_payload(event) for event in misses]

    async def list_misses_by_date(self, on_date: date, token):
        user = await self.user_service.get_user_from_token(token)
        self.validation_service.validate_schedule_date(on_date)
        day_start, day_end = utc_day_window(on_date)
        misses = await fetch_all(
            self.db,
            """
            SELECT * FROM habit_events
            WHERE user_id = ?
              AND event_type = 'missed'
              AND event_date >= ?
              AND event_date < ?
            """,
            (user.id, day_start, day_end),
        )
        return [self._miss_payload(event) for event in misses]

    async def list_habit_misses(self, habit_id: int, token):
        user = await self.user_service.get_user_from_token(token)
        await get_user_habit(self.db, user.id, habit_id)
        misses = await fetch_all(
            self.db,
            """
            SELECT * FROM habit_events
            WHERE user_id = ? AND habit_id = ? AND event_type = 'missed'
            ORDER BY event_date DESC
            """,
            (user.id, habit_id),
        )
        return [self._miss_payload(event) for event in misses]


async def get_habit_event_service(
    db=Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> HabitEventService:
    return HabitEventService(db, user_service, validation_service)
