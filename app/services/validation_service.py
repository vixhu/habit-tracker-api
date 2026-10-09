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



def get_validation_service(db : Session = Depends(get_db)) -> ValidationService:
    return ValidationService(db)