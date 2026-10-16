from datetime import date
from datetime import datetime
from app.models.habit_schedules import HabitSchedule
from app.models.habits import Habit
from fastapi import Depends
from database import get_db
from fastapi import HTTPException
from app.models.users import User
from sqlalchemy.orm import Session

class ValidationService:
    def __init__(self, db:Session):
        self.db = db

    def check_if_username_exists(self, username):
        username = self.db.query(User).filter(User.username == username).first()
        if username:
            raise HTTPException(status_code=400, detail="Username already exists")
        return False

    def check_if_email_exists(self, email):
        email = self.db.query(User).filter(User.email == email).first()
        if email:
            raise HTTPException(status_code=400, detail="Email already exists")
        return False

    def check_if_user_habit_exists(self, habit_id, token):
        user = self.user_service.get_user_from_token(token)
        habit = self.db.query(Habit).filter(Habit.id == habit_id, Habit.user_id == user.id).first()
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        return habit
        
    def check_if_user_habit_schedule_exists(self, id, token):
        user = self.user_service.get_user_from_token(token)
        habit_schedule = self.db.query(HabitSchedule).filter(HabitSchedule.id == id, HabitSchedule.user_id == user.id).first()
        if habit_schedule is None:
            raise HTTPException(status_code=404, detail="Habit schedule not found")
        return habit_schedule

    def validate_schedule_days(self, day_of_week):
        if not 0 <= day_of_week <= 6:
            raise HTTPException(status_code=400, detail="Day of week must be between 0 and 6")
        return True

    def validate_schedule_time(self, target_time):
        if not target_time:
            raise HTTPException(status_code=400, detail="Target time is required")
        return True

    def validate_schedule(self, habit_schedule: HabitSchedule):
        self.validate_schedule_days(habit_schedule.day_of_week)
        self.validate_schedule_time(habit_schedule.target_time)
        return True

    def validate_schedule_date(self, schedule_date):
        if isinstance(schedule_date, datetime):
            schedule_date = schedule_date.date()
        if not isinstance(schedule_date, date):
            raise HTTPException(status_code=400, detail="A valid date is required")
        return schedule_date

def get_validation_service(db : Session = Depends(get_db)) -> ValidationService:
    return ValidationService(db)