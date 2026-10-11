from app.models.habits import Habit
from datetime import timezone
from datetime import datetime
from app.services.token_service import TokenService
from app.services.token_service import get_token_service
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
        password_service:PasswordService,
        token_service:TokenService):

        self.db = db
        self.validation_service = validation_service
        self.password_service = password_service
        self.token_service = token_service

    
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
        return {
            "status" : "success",
            "message" : "User registered successfully"
        }

    def update_profile(self, user_update : UserUpdate, token):
        user = self.get_user_from_token(token)
        if user.id != user_update.id:
            raise HTTPException(status_code=403, detail="You are not authorized to update this user")

        if user.username != user_update.username:
            self.validation_service.check_if_username_exists(user_update.username)

        user.username = user_update.username
        user.first_name = user_update.first_name
        user.last_name = user_update.last_name
        user.updated_at = datetime.now(timezone.utc)
        user.updated_by = user.id
        self.db.commit()
        return {
            "status" : "success",
            "message" : "Profile updated successfully"
        }

    def get_public_profile(self, username : str):
        user = self.db.query(User).filter(User.username == username).first()
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        habits = self.db.query(Habit).filter(
            Habit.user_id == user.id,
            Habit.is_active == True,
            Habit.is_public == True,
            Habit.is_archived == False
            ).all()
        
        return {
            "user" : user,
            "habits" : habits
        }
    
    def get_profile(self, username : str):
        user = self.db.query(User).filter(User.username == username).first()
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user
        
    def get_user_from_token(self, token):
        user = self.token_service.verify_access_token(token)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user
        
    def update_email(self, email : str, token):
        user = self.get_user_from_token(token)
        if user.email != email:
            self.validation_service.check_if_email_exists(email)
            user.email = email
            self.db.commit()
            return{
                "status": "success",
                "message": "Email updated successfully"
            }
        else:
            return{
                "status": "success",
                "message": "Email is already the same"
            }

    def update_avatar(self, avatar_url, token):
        user = self.get_user_from_token(token)
        user.avatar_url = avatar_url
        user.updated_at = datetime.now(timezone.utc)
        user.updated_by = user.id
        self.db.commit()
        return{
            "status": "success",
            "message": "Avatar updated successfully"
        }

    def update_timezone(self, timezone, token):
        user = self.get_user_from_token(token)
        user.timezone = timezone
        user.updated_at = datetime.now(timezone.utc)
        user.updated_by = user.id
        self.db.commit()
        return{
            "status": "success",
            "message": "Timezone updated successfully"
        }

    def delete_account(self, user_id, token):
        user = self.get_user_from_token(token)
        if user.id == user_id:
            user.is_active = False
            user.deleted_at = datetime.now(timezone.utc)
            user.deleted_by = user_id
            self.db.commit()
            return{
                "status": "success",
                "message": "Account deleted successfully"
            }
        else:
            raise HTTPException(status_code=403, detail="You are not authorized to delete this account")


def get_user_service(db: Session = Depends(get_db),
    validation_service = Depends(get_validation_service),
    password_service = Depends(get_password_service),
    token_service = Depends(get_token_service)) -> UserService:
    return UserService(db, validation_service, password_service, token_service)