from datetime import UTC, date, datetime

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.habit_event import HabitEvent
from app.services.habit_day_utils import (
    assert_habit_scheduled_on_date,
    assert_habit_trackable,
    assert_no_completion_or_skip_on_day,
    find_event_on_day,
    get_user_habit,
    utc_day_window,
)
from app.services.streak_calculator import user_timezone, user_today
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service
from database import get_db


class HabitTrackingService:
    def __init__(
        self,
        db: Session,
        user_service: UserService,
        validation_service: ValidationService,
    ):
        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service

    def _miss_payload(self, event: HabitEvent) -> dict:
        reason = None
        if isinstance(event.event_data, dict):
            reason = event.event_data.get("reason")
        return {
            "id": event.id,
            "habit_id": event.habit_id,
            "missed_at": event.event_date,
            "reason": reason,
        }

    def skip_habit(self, habit_id, token):
        user = self.user_service.get_user_from_token(token)
        habit = get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)

        now = datetime.now(UTC)
        today = user_today(user)
        assert_habit_scheduled_on_date(self.db, habit, today)
        assert_no_completion_or_skip_on_day(self.db, user, habit, today)

        self.db.add(
            HabitEvent(
                user_id=user.id,
                habit_id=habit.id,
                event_name="skipped",
                event_date=now,
                event_type="skipped",
                event_data={},
                created_at=now,
                created_by=user.id,
            )
        )
        self.db.commit()
        return {"status": "success", "message": "Habit skipped successfully"}

    def record_missed_habit(self, habit_id, token):
        user = self.user_service.get_user_from_token(token)
        habit = get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)

        now = datetime.now(UTC)
        today = user_today(user)
        assert_habit_scheduled_on_date(self.db, habit, today)
        assert_no_completion_or_skip_on_day(self.db, user, habit, today)

        if (
            find_event_on_day(
                self.db,
                user.id,
                habit.id,
                "missed",
                today,
                user_timezone(user),
            )
            is not None
        ):
            raise HTTPException(status_code=400, detail="Habit already missed")

        self.db.add(
            HabitEvent(
                user_id=user.id,
                habit_id=habit.id,
                event_name="missed",
                event_date=now,
                event_type="missed",
                event_data={},
                created_at=now,
                created_by=user.id,
            )
        )
        self.db.commit()
        return {"status": "success", "message": "Habit missed successfully"}

    def update_missed_reason(self, habit_id, missed_id, reason, token):
        user = self.user_service.get_user_from_token(token)
        habit = get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)

        miss_event = (
            self.db.query(HabitEvent)
            .filter(
                HabitEvent.id == missed_id,
                HabitEvent.user_id == user.id,
                HabitEvent.habit_id == habit.id,
                HabitEvent.event_type == "missed",
            )
            .first()
        )
        if miss_event is None:
            raise HTTPException(status_code=404, detail="Habit miss not found")

        data = miss_event.event_data if isinstance(miss_event.event_data, dict) else {}
        data = {**data, "reason": reason}
        miss_event.event_data = data
        self.db.commit()
        return {"status": "success", "message": "Reason updated successfully"}

    def undo_miss(self, habit_id, token):
        user = self.user_service.get_user_from_token(token)
        habit = get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)

        today = user_today(user)
        existing_miss = find_event_on_day(
            self.db,
            user.id,
            habit.id,
            "missed",
            today,
            user_timezone(user),
        )
        if existing_miss is None:
            raise HTTPException(status_code=400, detail="Habit not missed today")

        self.db.delete(existing_miss)
        self.db.commit()
        return {"status": "success", "message": "Miss undone successfully"}

    def undo_skip(self, habit_id, token):
        user = self.user_service.get_user_from_token(token)
        habit = get_user_habit(self.db, user.id, habit_id)
        assert_habit_trackable(habit)

        today = user_today(user)
        assert_habit_scheduled_on_date(self.db, habit, today)

        existing_skip = find_event_on_day(
            self.db,
            user.id,
            habit.id,
            "skipped",
            today,
            user_timezone(user),
        )
        if existing_skip is None:
            raise HTTPException(status_code=400, detail="Habit not skipped")

        self.db.delete(existing_skip)
        self.db.commit()
        return {"status": "success", "message": "Skip undone successfully"}

    def get_missed_habits(self, token):
        user = self.user_service.get_user_from_token(token)
        misses = (
            self.db.query(HabitEvent)
            .filter(HabitEvent.user_id == user.id, HabitEvent.event_type == "missed")
            .order_by(HabitEvent.event_date.desc())
            .all()
        )
        return [self._miss_payload(event) for event in misses]

    def get_miss_by_date(self, on_date: date, token):
        user = self.user_service.get_user_from_token(token)
        self.validation_service.validate_schedule_date(on_date)
        day_start, day_end = utc_day_window(on_date, user_timezone(user))
        misses = (
            self.db.query(HabitEvent)
            .filter(
                HabitEvent.user_id == user.id,
                HabitEvent.event_type == "missed",
                HabitEvent.event_date >= day_start,
                HabitEvent.event_date < day_end,
            )
            .all()
        )
        return [self._miss_payload(event) for event in misses]

    def get_miss_by_habit_id(self, habit_id: int, token):
        user = self.user_service.get_user_from_token(token)
        get_user_habit(self.db, user.id, habit_id)
        misses = (
            self.db.query(HabitEvent)
            .filter(
                HabitEvent.user_id == user.id,
                HabitEvent.habit_id == habit_id,
                HabitEvent.event_type == "missed",
            )
            .order_by(HabitEvent.event_date.desc())
            .all()
        )
        return [self._miss_payload(event) for event in misses]


def get_habit_tracking_service(
    db: Session = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> HabitTrackingService:
    return HabitTrackingService(db, user_service, validation_service)
