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
            user_id=user.id,
            name=habit_data.name,
            description=habit_data.description,
            start_date=habit_data.start_date,
            end_date=habit_data.end_date,
            frequency=habit_data.frequency,
            reminders=habit_data.reminders,
            tags=habit_data.tags,
            color=habit_data.color,
            is_public=habit_data.is_public,
            created_at=datetime.now(timezone.utc),
            created_by=user.id,
        )
        self.db.add(habit)
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Habit created successfully"
        }

    
    
    

def get_habit_service(
    db : Session = Depends(get_db),
    user_service : UserService = Depends(get_user_service)) -> HabitService:
    
    return HabitService(db, user_service)