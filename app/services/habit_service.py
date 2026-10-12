from fastapi import HTTPException
from app.services.user_service import get_user_service
from fastapi import Depends
from database import get_db
from datetime import datetime
from datetime import timezone
from app.schemas.habits import HabitCreate
from app.models.habits import Habit
from app.services.user_service import UserService
from sqlalchemy.orm import Session

class HabitService:
    def __init__(self, 
        db : Session,
        user_service : UserService):

        self.db = db
        self.user_service = user_service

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
        habit = self.db.query(Habit).filter(Habit.id == id, Habit.user_id == user.id).first()
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        return habit
    
    def get_all_habits(self, token):
        user = self.user_service.get_user_from_token(token)
        habits = self.db.query(Habit).filter(Habit.user_id == user.id).all()
        if habits is None:
            raise HTTPException(status_code=404, detail="No habits found")
        return habits
    

def get_habit_service(
    db : Session = Depends(get_db),
    user_service : UserService = Depends(get_user_service)) -> HabitService:
    
    return HabitService(db, user_service)