from datetime import date
from app.schemas.habit_completion import HabitCompletionUpdate
from app.services.validation_service import get_validation_service
from app.services.validation_service import ValidationService
from app.schemas.habit_completion import HabitCompletionCreate
from app.schemas.habits import HabitUpdate
from fastapi import HTTPException
from app.services.user_service import get_user_service
from fastapi import Depends
from database import get_db
from datetime import datetime
from datetime import timezone
from app.models.habit_completions import HabitCompletion
from app.services.user_service import UserService
from sqlalchemy.orm import Session

class HabitCompletionService:
    def __init__(self, 
        db : Session,
        user_service : UserService,
        validation_service : ValidationService):

        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service


    def complete_habit(self, habit_completion_data : HabitCompletionCreate, token):
        user = self.user_service.get_user_from_token(token)
        self.validation_service.validate_completion(habit_completion_data)
        habit = self.validation_service.check_if_user_habit_exists(habit_completion_data.habit_id, token)
        self.validation_service.validate_completion(habit_completion_data)
        
        habit_completion = HabitCompletion(
            user_id = user.id,
            habit_id = habit.id,
            completed_at = datetime.now(timezone.utc),
            value = habit_completion_data.value,
            source = habit_completion_data.source
        )
        self.db.add(habit_completion)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit completed successfully"
        }

    def undo_habit_completion(self, habit_completion_id, token):
        user = self.user_service.get_user_from_token(token)
        habit_completion = self.validation_service.check_if_user_habit_completion_exists(habit_completion_id, token)
        self.db.delete(habit_completion)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit completion undone successfully"
        }

    def update_habit_completion(self, habit_completion_data : HabitCompletionUpdate, token):
        user = self.user_service.get_user_from_token(token)
        self.validation_service.validate_completion(habit_completion_data)
        self.validation_service.check_if_user_habit_exists(habit_completion_data.habit_id, token)
        
        habit_completion = self.validation_service.check_if_user_habit_completion_exists(habit_completion_data.id, token)
        
        habit_completion.value = habit_completion_data.value
        habit_completion.source = habit_completion_data.source
        habit_completion.completed_at = datetime.now(timezone.utc)
        habit_completion.updated_at = datetime.now(timezone.utc)
        habit_completion.updated_by = user.id
        
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit completion updated successfully"
        }

    def get_completion_by_date(self, date : date, token):
        user = self.user_service.get_user_from_token(token)
        habit_completions = self.db.query(HabitCompletion).filter(
            HabitCompletion.user_id == user.id,
            HabitCompletion.completion_date == date).all()
        return habit_completions

    def get_all_habit_completions(self, habit_id, token):
        user = self.user_service.get_user_from_token(token)
        habit_completions = self.db.query(HabitCompletion).filter(
            HabitCompletion.user_id == user.id,
            HabitCompletion.habit_id == habit_id).all()
        if not habit_completions:
            raise HTTPException(status_code=404, detail="No habit completions found")
        return habit_completions

    def get_daily_completions(self, date : date, token):
        user = self.user_service.get_user_from_token(token)
        self.validation_service.validate_schedule_date(date)

        habit_completions = self.db.query(HabitCompletion).filter(
            HabitCompletion.user_id == user.id,
            HabitCompletion.completion_date == date).all()
        return habit_completions

    def get_completions_by_date_range(self, from_date: date, to_date: date, token):
        user = self.user_service.get_user_from_token(token)
        self.validation_service.validate_schedule_date(from_date)
        self.validation_service.validate_schedule_date(to_date)

        habit_completions = self.db.query(HabitCompletion).filter(
            HabitCompletion.user_id == user.id,
            HabitCompletion.completion_date >= from_date,
            HabitCompletion.completion_date <= to_date).all()

        if not habit_completions:
            raise HTTPException(status_code=404, detail="No habit completions found for the given date range")
        return habit_completions


def get_habit_completion_service(
    db : Session = Depends(get_db),
    user_service : UserService = Depends(get_user_service),
    validation_service : ValidationService = Depends(get_validation_service)) -> HabitCompletionService:
    
    return HabitCompletionService(db, user_service, validation_service)