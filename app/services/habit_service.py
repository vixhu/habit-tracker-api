from app.schemas.habits import HabitUpdate
from fastapi import HTTPException
from app.services.user_service import get_user_service
from fastapi import Depends
from database import get_db
from datetime import datetime
from datetime import timezone
from app.schemas.habits import HabitCreate
from app.models.habits import Habit
from app.services.user_service import UserService
from app.services.validation_service import ValidationService
from app.services.validation_service import get_validation_service
from sqlalchemy.orm import Session

class HabitService:
    def __init__(self, 
        db : Session,
        user_service : UserService,
        validation_service: ValidationService):

        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service

    def create_habit(self, habit_data : HabitCreate , token):
        user = self.user_service.get_user_from_token(token)
        habit = Habit(
            user_id = user.id,
            title = habit_data.title,
            description = habit_data.description,
            start_date = habit_data.start_date,
            end_date = habit_data.end_date,
            frequency_type = habit_data.frequency_type,
            frequency_value = habit_data.frequency_value,
            target_value = habit_data.target_value,
            target_unit = habit_data.target_unit,
            is_active = 1,
            is_public = 0,
            is_archived = 0,
            is_completed = 0,
            created_at = datetime.now(timezone.utc),
            created_by = user.id,
    
        )
        self.db.add(habit)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit created successfully"
        }

    def get_habit_by_id(self, id, token):
        user = self.user_service.get_user_from_token(token)
        habit = self.validation_service.check_if_user_habit_exists(id, token)
        return habit
    
    def get_all_habits(self, token):
        user = self.user_service.get_user_from_token(token)
        habits = self.db.query(Habit).filter(Habit.user_id == user.id).all()
        if habits is None:
            raise HTTPException(status_code=404, detail="No habits found")
        return habits
    
    def update_habit(self, habit_data : HabitUpdate, token):
        user = self.user_service.get_user_from_token(token)
        habit = self.validation_service.check_if_user_habit_exists(habit_data.id, token)
        
        habit.title = habit_data.title
        habit.description = habit_data.description
        habit.start_date = habit_data.start_date
        habit.end_date = habit_data.end_date
        habit.frequency_type = habit_data.frequency_type
        habit.frequency_value = habit_data.frequency_value
        habit.target_value = habit_data.target_value
        habit.target_unit = habit_data.target_unit
        habit.is_active = habit_data.is_active
        habit.is_public = habit_data.is_public
        habit.is_archived = habit_data.is_archived
        habit.updated_at = datetime.now(timezone.utc)
        habit.updated_by = user.id

        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit updated successfully"
        }
        
    def archive_habit(self, id, token):
        user = self.user_service.get_user_from_token(token)
        habit = self.validation_service.check_if_user_habit_exists(id, token)
        habit.is_archived = 1
        habit.updated_at = datetime.now(timezone.utc)
        habit.updated_by = user.id
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit archived successfully"
        }

    def restore_habit(self, id, token):
        user = self.user_service.get_user_from_token(token)
        habit = self.validation_service.check_if_user_habit_exists(id, token)

        habit.is_archived = 0
        habit.updated_at = datetime.now(timezone.utc)
        habit.updated_by = user.id
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit restored successfully"
        }

    def delete_habit(self, id, token):
        user = self.user_service.get_user_from_token(token)
        habit = self.validation_service.check_if_user_habit_exists(id, token)
        
        self.db.delete(habit)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit deleted successfully"
        }

    def get_archived_habits(self, token):
        user = self.user_service.get_user_from_token(token)
        habits = self.db.query(Habit).filter(Habit.user_id == user.id, Habit.is_archived == 1).all()
        if habits is None:
            raise HTTPException(status_code=404, detail="No archived habits found")
        return habits

    def get_completed_habits(self, token):
        user = self.user_service.get_user_from_token(token)
        habits = self.db.query(Habit).filter(Habit.user_id == user.id, Habit.is_completed == 1).all()
        if habits is None:
            raise HTTPException(status_code=404, detail="No completed habits found")
        return habits


def get_habit_service(
    db : Session = Depends(get_db),
    user_service : UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> HabitService:
    
    return HabitService(db, user_service, validation_service)