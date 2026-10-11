from app.services.password_service import PasswordService
from fastapi import HTTPException
from app.models.users import User
from app.schemas.users import UserCreate
from app.services.token_service import TokenService
from app.services.user_service import UserService
from app.services.validation_service import ValidationService
from sqlalchemy.orm import Session

class AuthService:
    def __init__(self,
        db : Session,
        user_service : UserService,
        validation_service : ValidationService,
        token_service : TokenService,
        password_service : PasswordService):

        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service
        self.token_service = token_service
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
        return {
            "status" : "success",
            "message" : "User registered successfully"
        }


    def login_user(self, username : str, password : str):
        user = self.db.query(User).filter(User.username == username).first()
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        if not self.password_service.verify_password(password, user.password):
            raise HTTPException(status_code=401, detail="Invalid password")
        access_token = self.token_service.create_access_token(user.id)
        return {
            "access_token" : access_token,
            "token_type" : "bearer"
        }

    def refresh_token(self, refresh_token : str):
        user = self.token_service.verify_refresh_token(refresh_token)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        access_token = self.token_service.create_access_token(user.id)
        return {
            "access_token" : access_token,
            "token_type" : "bearer"
        }
    
    def logout_user(self, access_token : str):
        user = self.token_service.verify_access_token(access_token)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        self.token_service.remove_access_token(access_token)
        return {
            "status" : "success",
            "message" : "User logged out successfully"
        }
    
    def logout_all_devices(self, refresh_token : str):
        self.token_service.remove_all_refresh_tokens(refresh_token)
        return {
            "status" : "success",
            "message" : "User logged out of all devices successfully"
        }

    def forget_password(self, email : str):
        user = self.db.query(User).filter(User.email == email).first()
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        reset_token = self.token_service.create_reset_token(user.id, "user")
        return {
            "status" : "success",
            "reset_token" : reset_token
        }
        
    def reset_password(self, reset_token : str, new_password : str):
        self.password_service.check_password_strength(new_password)
        user_id = self.token_service.verify_temp_token(reset_token)
        if user_id is None:
            raise HTTPException(status_code=404, detail="User not found")
        new_password_hash = self.password_service.hash_password(new_password)
        self.user_service.update_password(user_id, new_password_hash)
        self.token_service.remove_temp_token(reset_token)
        return {
            "status" : "success",
            "message" : "Password reset successfully"
        }
        