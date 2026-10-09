from app.services.validation_service import get_validation_service
from app.services.password_service import get_password_service
from database import get_db
from fastapi import Depends
from fastapi import HTTPException
from app.models.users import User
from app.services.password_service import PasswordService
from app.services.validation_service import ValidationService
from app.schemas.users import UserCreate, UserUpdate
from sqlalchemy.orm import Session

class UserService:
    def __init__(self, 
        db:Session, 
        validation_service:ValidationService, 
        password_service:PasswordService):

        self.db = db
        self.validation_service = validation_service
        self.password_service = password_service

    
    def register_user(self, user_create : UserCreate):
        self.validation_service.check_if_username_exists(user_create.username)
        self.validation_service.check_if_email_exists(user_create.email)

        password_hash = self.password_service.hash_password(user_create.password)
        
        new_user = User(
            username = user_create.username,
            email = user_create.email,
            password = password_hash
        )
        self.db.add(new_user)
        self.db.commit()
        return new_user

    def update_user(self, user_update : UserUpdate):
        user = self.db.query(User).filter(User.id == user_update.id).first()
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        if user.username != user_update.username:
            self.validation_service.check_if_username_exists(user_update.username)
        if user.email != user_update.email:
            self.validation_service.check_if_email_exists(user_update.email)

        user.username = user_update.username
        user.email = user_update.email
        user.first_name = user_update.first_name
        user.last_name = user_update.last_name
        user.avatar_url = user_update.avatar_url
        user.timezone = user_update.timezone
        self.db.commit()
        return user
        

def get_user_service(db: Session = Depends(get_db)) -> UserService:
    validation_service = get_validation_service(db)
    password_service = get_password_service(db)
    return UserService(db, validation_service, password_service)