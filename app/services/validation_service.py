from datetime import date, datetime

from fastapi import Depends, HTTPException

from app.d1 import fetch_one
from app.services.token_service import TokenService, normalize_bearer_token
from database import get_db


class ValidationService:
    def __init__(self, db):
        self.db = db

    async def username_taken(self, username: str) -> bool:
        row = await fetch_one(
            self.db,
            "SELECT id FROM users WHERE username = ?",
            (username,),
        )
        return row is not None

    async def email_taken(self, email: str) -> bool:
        row = await fetch_one(
            self.db,
            "SELECT id FROM users WHERE email = ?",
            (email,),
        )
        return row is not None

    async def check_if_username_exists(self, username):
        if await self.username_taken(username):
            raise HTTPException(status_code=400, detail="Username already exists")
        return False

    async def check_if_email_exists(self, email):
        if await self.email_taken(email):
            raise HTTPException(status_code=400, detail="Email already exists")
        return False

    def _user_id_from_token(self, token) -> int:
        return int(TokenService.verify_access_token(normalize_bearer_token(token)))

    async def check_if_user_habit_exists(self, habit_id, token):
        user_id = self._user_id_from_token(token)
        habit = await fetch_one(
            self.db,
            "SELECT * FROM habits WHERE id = ? AND user_id = ?",
            (habit_id, user_id),
        )
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        return habit

    async def check_if_user_habit_schedule_exists(self, schedule_id, token):
        user_id = self._user_id_from_token(token)
        habit_schedule = await fetch_one(
            self.db,
            """
            SELECT habit_schedules.*
            FROM habit_schedules
            JOIN habits ON habits.id = habit_schedules.habit_id
            WHERE habit_schedules.id = ? AND habits.user_id = ?
            """,
            (schedule_id, user_id),
        )
        if habit_schedule is None:
            raise HTTPException(status_code=404, detail="Habit schedule not found")
        return habit_schedule

    def validate_schedule_days(self, day_of_week):
        if not 0 <= day_of_week <= 6:
            raise HTTPException(
                status_code=400, detail="Day of week must be between 0 and 6"
            )
        return True

    def validate_schedule_time(self, target_time):
        if not target_time:
            raise HTTPException(status_code=400, detail="Target time is required")
        return True

    def validate_schedule_entry(self, schedule) -> None:
        self.validate_schedule_days(schedule.day_of_week)
        if getattr(schedule, "target_time", None) is not None:
            self.validate_schedule_time(schedule.target_time)

    def validate_schedule(self, habit_schedule):
        self.validate_schedule_entry(habit_schedule)
        return True

    def validate_schedule_date(self, schedule_date):
        if isinstance(schedule_date, datetime):
            schedule_date = schedule_date.date()
        if not isinstance(schedule_date, date):
            raise HTTPException(status_code=400, detail="A valid date is required")
        return schedule_date

    def validate_completion(self, habit_completion):
        self.validate_completion_value(habit_completion.value)
        self.validate_completion_source(habit_completion.source)
        self.validate_completion_date(habit_completion.completed_at)
        return True

    def validate_completion_value(self, value):
        if not isinstance(value, int):
            raise HTTPException(status_code=400, detail="Value must be an integer")
        return True

    def validate_completion_source(self, source):
        if not isinstance(source, str):
            raise HTTPException(status_code=400, detail="Source must be a string")
        return True

    def validate_completion_date(self, completed_at):
        if not isinstance(completed_at, datetime):
            raise HTTPException(
                status_code=400, detail="Completed at must be a datetime"
            )
        return True

    async def check_if_user_habit_completion_exists(self, completion_id, token):
        user_id = self._user_id_from_token(token)
        habit_completion = await fetch_one(
            self.db,
            "SELECT * FROM habit_completions WHERE id = ? AND user_id = ?",
            (completion_id, user_id),
        )
        if habit_completion is None:
            raise HTTPException(status_code=404, detail="Habit completion not found")
        return habit_completion


async def get_validation_service(db=Depends(get_db)) -> ValidationService:
    return ValidationService(db)
