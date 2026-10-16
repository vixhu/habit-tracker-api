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
        

def get_validation_service(db : Session = Depends(get_db)) -> ValidationService:
    return ValidationService(db)