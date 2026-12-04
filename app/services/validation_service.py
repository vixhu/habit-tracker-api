from datetime import date, datetime

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.habit_completions import HabitCompletion
from app.models.habit_schedules import HabitSchedule
from app.models.habits import Habit
from app.models.users import User
from app.services.token_service import TokenService, normalize_bearer_token
from database import get_db


class ValidationService:
    def __init__(self, db: Session):
        self.db = db

    def username_taken(self, username: str) -> bool:
        return (
            self.db.query(User).filter(User.username == username).first() is not None
        )

    def email_taken(self, email: str) -> bool:
        return self.db.query(User).filter(User.email == email).first() is not None

    def check_if_username_exists(self, username):
        if self.username_taken(username):
            raise HTTPException(status_code=400, detail="Username already exists")
        return False

    def check_if_email_exists(self, email):
        if self.email_taken(email):
            raise HTTPException(status_code=400, detail="Email already exists")
        return False

    def _user_id_from_token(self, token) -> int:
        return int(TokenService.verify_access_token(normalize_bearer_token(token)))

    def check_if_user_habit_exists(self, habit_id, token):
        user_id = self._user_id_from_token(token)
        habit = (
            self.db.query(Habit)
            .filter(Habit.id == habit_id, Habit.user_id == user_id)
            .first()
        )
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        return habit

    def check_if_user_habit_schedule_exists(self, id, token):
        user_id = self._user_id_from_token(token)
        habit_schedule = (
            self.db.query(HabitSchedule)
            .join(Habit, Habit.id == HabitSchedule.habit_id)
            .filter(HabitSchedule.id == id, Habit.user_id == user_id)
            .first()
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

    def validate_completion(self, habit_completion: HabitCompletion):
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

    def check_if_user_habit_completion_exists(self, id, token):
        user_id = self._user_id_from_token(token)
        habit_completion = (
            self.db.query(HabitCompletion)
            .filter(HabitCompletion.id == id, HabitCompletion.user_id == user_id)
            .first()
        )
        if habit_completion is None:
            raise HTTPException(status_code=404, detail="Habit completion not found")
        return habit_completion


def get_validation_service(db: Session = Depends(get_db)) -> ValidationService:
    return ValidationService(db)
