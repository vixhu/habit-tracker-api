from sqlalchemy import Date
from ctypes import cast
from app.models.habit_misses import HabitMiss
from datetime import date
from datetime import datetime
from datetime import time
from datetime import timedelta
from datetime import timezone
from app.models.habit_completions import HabitCompletion
from app.models.habit_events import HabitEvent
from app.models.habit_schedules import HabitSchedule
from app.models.habits import Habit
from app.schemas.habit_completion import HabitCompletionCreate
from app.schemas.habit_completion import HabitCompletionUpdate
from app.schemas.habits import HabitUpdate
from app.services.user_service import UserService
from app.services.user_service import get_user_service
from app.services.validation_service import ValidationService
from app.services.validation_service import get_validation_service
from database import get_db
from fastapi import Depends
from fastapi import HTTPException
from sqlalchemy.orm import Session

class HabitTrackingService:
    def __init__(self, 
        db : Session,
        user_service : UserService,
        validation_service : ValidationService):

        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service

    def skip_habit(self, habit_id, token):
        user_id = self.user_service.token_service.verify_access_token(token)
        user = self.user_service.get_user_by_id(int(user_id))
        habit = self.db.query(Habit).filter(
            Habit.id == habit_id,
            Habit.user_id == user.id,
        ).first()
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        if habit.is_archived or habit.is_completed or not habit.is_active:
            raise HTTPException(status_code=400, detail="Habit cannot be skipped")

        now = datetime.now(timezone.utc)
        today = now.date()
        if habit.start_date > today or (habit.end_date is not None and habit.end_date < today):
            raise HTTPException(status_code=400, detail="Habit is not scheduled for this date")

        schedule = self.db.query(HabitSchedule).filter(
            HabitSchedule.habit_id == habit.id,
            HabitSchedule.day_of_week == today.weekday(),
            HabitSchedule.is_active == True,
        ).first()
        if schedule is None:
            raise HTTPException(status_code=400, detail="Habit is not scheduled for this date")

        day_start = datetime.combine(today, time.min, tzinfo=timezone.utc)
        day_end = day_start + timedelta(days=1)
        existing_skip = self.db.query(HabitEvent).filter(
            HabitEvent.user_id == user.id,
            HabitEvent.habit_id == habit.id,
            HabitEvent.event_type == "skipped",
            HabitEvent.event_date >= day_start,
            HabitEvent.event_date < day_end,
        ).first()
        if existing_skip is not None:
            raise HTTPException(status_code=400, detail="Habit already skipped")

        completion = self.db.query(HabitCompletion).filter(
            HabitCompletion.user_id == user.id,
            HabitCompletion.habit_id == habit.id,
            HabitCompletion.completion_date == today,
        ).first()
        if completion is not None:
            raise HTTPException(status_code=400, detail="Habit already completed")

        habit_event = HabitEvent(
            user_id = user.id,
            habit_id = habit.id,
            event_name = "skipped",
            event_date = now,
            event_type = "skipped",
            event_data = {},
            created_at = now,
            created_by = user.id,
        )
        self.db.add(habit_event)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit skipped successfully"
        }

    def record_missed_habit(self, habit_id, token):
        user_id = self.user_service.token_service.verify_access_token(token)
        user = self.user_service.get_user_by_id(int(user_id))
        habit = self.db.query(Habit).filter(
            Habit.id == habit_id,
            Habit.user_id == user.id,
        ).first()
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        if habit.is_archived or habit.is_completed or not habit.is_active:
            raise HTTPException(status_code=400, detail="Habit cannot be recorded as missed")

        now = datetime.now(timezone.utc)
        today = now.date()
        if habit.start_date > today or (habit.end_date is not None and habit.end_date < today):
            raise HTTPException(status_code=400, detail="Habit is not scheduled for this date")

        schedule = self.db.query(HabitSchedule).filter(
            HabitSchedule.habit_id == habit.id,
            HabitSchedule.day_of_week == today.weekday(),
            HabitSchedule.is_active == True,
        ).first()
        if schedule is None:
            raise HTTPException(status_code=400, detail="Habit is not scheduled for this date")

        day_start = datetime.combine(today, time.min, tzinfo=timezone.utc)
        day_end = day_start + timedelta(days=1)
        existing_skip = self.db.query(HabitEvent).filter(
            HabitEvent.user_id == user.id,
            HabitEvent.habit_id == habit.id,
            HabitEvent.event_type == "skipped",
            HabitEvent.event_date >= day_start,
            HabitEvent.event_date < day_end,
        ).first()
        if existing_skip is not None:
            raise HTTPException(status_code=400, detail="Habit already skipped")

        completion = self.db.query(HabitCompletion).filter(
            HabitCompletion.user_id == user.id,
            HabitCompletion.habit_id == habit.id,
            HabitCompletion.completion_date == today,
        ).first()
        if completion is not None:
            raise HTTPException(status_code=400, detail="Habit already completed")

        existing_miss = self.db.query(HabitEvent).filter(
            HabitEvent.user_id == user.id,
            HabitEvent.habit_id == habit.id,
            HabitEvent.event_type == "missed",
            HabitEvent.event_date >= day_start,
            HabitEvent.event_date < day_end,
        ).first()
        if existing_miss is not None:
            raise HTTPException(status_code=400, detail="Habit already missed")

        habit_event = HabitEvent(
            user_id = user.id,
            habit_id = habit.id,
            event_name = "missed",
            event_date = now,
            event_type = "missed",
            event_data = {},
            created_at = now,
            created_by = user.id,
        )
        self.db.add(habit_event)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit missed successfully"
        }

    def update_missed_reason(self, habit_id, missed_id, reason, token):
        user = self.user_service.get_user_from_token(token)

        habit = self.db.query(Habit).filter(
            Habit.id == habit_id,
            Habit.user_id == user.id,
        ).first()
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        if habit.is_archived or habit.is_completed or not habit.is_active:
            raise HTTPException(status_code=400, detail="Habit cannot be recorded as missed")

        miss = self.db.query(HabitMiss).filter(
            HabitMiss.id == missed_id,
            HabitMiss.user_id == user.id,
            HabitMiss.habit_id == habit.id,
        ).first()
        if miss is None:
            raise HTTPException(status_code=404, detail="Habit miss not found")

        miss.reason = reason
        miss.updated_at = datetime.now(timezone.utc)
        miss.updated_by = user.id

        self.db.commit()
        return {
            "status" : "success",
            "message" : "Reason updated successfully"
        }   

    def undo_skip(self, habit_id, token):
        user = self.user_service.get_user_from_token(token)

        habit = self.db.query(Habit).filter(
            Habit.id == habit_id,
            Habit.user_id == user.id,
        ).first()
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        if habit.is_archived or habit.is_completed or not habit.is_active:
            raise HTTPException(status_code=400, detail="Habit cannot be recorded as missed")

        now = datetime.now(timezone.utc)
        today = now.date()
        if habit.start_date > today or (habit.end_date is not None and habit.end_date < today):
            raise HTTPException(status_code=400, detail="Habit is not scheduled for this date")

        schedule = self.db.query(HabitSchedule).filter(
            HabitSchedule.habit_id == habit.id,
            HabitSchedule.day_of_week == today.weekday(),
            HabitSchedule.is_active == True,
        ).first()
        if schedule is None:
            raise HTTPException(status_code=400, detail="Habit is not scheduled for this date")

        day_start = datetime.combine(today, time.min, tzinfo=timezone.utc)
        day_end = day_start + timedelta(days=1)
        existing_skip = self.db.query(HabitEvent).filter(
            HabitEvent.user_id == user.id,
            HabitEvent.habit_id == habit.id,
            HabitEvent.event_type == "skipped",
            HabitEvent.event_date >= day_start,
            HabitEvent.event_date < day_end,
        ).first()
        if existing_skip is None:
            raise HTTPException(status_code=400, detail="Habit not skipped")

        self.db.delete(existing_skip)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Skip undone successfully"
        } 

    def get_missed_habits(self, token):
        user = self.user_service.get_user_from_token(token)

        misses = self.db.query(HabitMiss).filter(HabitMiss.user_id == user.id).all()

        missed_habits = []
        for miss in misses:
            missed_habits.append({
                "id" : miss.id,
                "habit_id" : miss.habit_id,
                "missed_at" : miss.missed_at,
                "reason" : miss.reason,
            })

        return missed_habits

    def get_miss_by_date(self, date: date, token):
        user = self.user_service.get_user_from_token(token)

        misses = self.db.query(HabitMiss).filter(HabitMiss.user_id == user.id, cast(HabitMiss.missed_at, Date) == date).all()

        missed_habits = []
        for miss in misses:
            missed_habits.append({
                "id" : miss.id,
                "habit_id" : miss.habit_id,
                "missed_at" : miss.missed_at,
                "reason" : miss.reason,
            })

        return missed_habits

    def get_miss_by_habit_id(self, habit_id: int, token):
        user = self.user_service.get_user_from_token(token)

        misses = self.db.query(HabitMiss).filter(HabitMiss.user_id == user.id, HabitMiss.habit_id == habit_id).all()

        missed_habits = []
        for miss in misses:
            missed_habits.append({
                "id" : miss.id,
                "habit_id" : miss.habit_id,
                "missed_at" : miss.missed_at,
                "reason" : miss.reason,
            })

        return missed_habits

def get_habit_tracking_service(
    db : Session = Depends(get_db),
    user_service : UserService = Depends(get_user_service),
    validation_service : ValidationService = Depends(get_validation_service)) -> HabitTrackingService:
    
    return HabitTrackingService(db, user_service, validation_service)