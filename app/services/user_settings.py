from app.schemas.user_settings import UserSettingsRequest
from datetime import timezone
from datetime import datetime
from app.models.user_settings import UserSetting
from fastapi import HTTPException
from app.services.user_service import get_user_service
from app.services.token_service import get_token_service
from app.services.user_service import UserService
from app.services.token_service import TokenService
from fastapi import Depends
from database import get_db
from sqlalchemy.orm import Session

class UserSettingsService:
    def __init__(self, 
        db:Session,
        token_service : TokenService,
        user_service : UserService):

        self.db = db
        self.token_service = token_service
        self.user_service = user_service

    
    def get_settings(self, token):
        user_id = self.token_service.verify_access_token(token)
        user = self.user_service.get_user_by_id(int(user_id))
        user_settings = self.db.query(UserSetting).filter(UserSetting.user_id == user.id).first()
        if user_settings is None:
            raise HTTPException(status_code=404, detail="User settings not found")
        return user_settings
        
    def update_settings(self, settings_data : UserSettingsRequest , token):
        user = self.user_service.get_user_from_token(token)
        user_settings = self.db.query(UserSetting).filter(UserSetting.user_id == user.id).first()
        if user_settings:
            user_settings.theme = settings_data.theme
            user_settings.language = settings_data.language
            user_settings.time_format = settings_data.time_format
            user_settings.date_format = settings_data.date_format
            user_settings.notifications_enabled = settings_data.notifications_enabled
            user_settings.push_notifications = settings_data.push_notifications
            user_settings.email_notifications = settings_data.email_notifications
            user_settings.first_day_of_week = settings_data.first_day_of_week
            user_settings.updated_at = datetime.now(timezone.utc)
            user_settings.updated_by = user.id
            self.db.commit()
            return {
                "status" : "success",
                "message" : "Settings updated successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="User settings not found")

    def set_default_settings(self, token):
        user = self.user_service.get_user_from_token(token)
        user_settings = self.db.query(UserSetting).filter(UserSetting.user_id == user.id).first()
        if user_settings is None:
            user_settings = UserSetting(
                user_id=user.id,
                theme="light",
                language="en",
                time_format="12",
                date_format="DD-MM-YYYY",
                notifications_enabled=1,
                push_notifications=1,
                email_notifications=1,
                first_day_of_week=0,
                created_at=datetime.now(timezone.utc),
                created_by=user.id,
            )
            self.db.add(user_settings)
            self.db.commit()
            return {
                "status" : "success",
                "message" : "Default settings created successfully"
            }
        else:
            return None


def get_user_settings_service(db : Session = Depends(get_db),
        token_service : TokenService = Depends(get_token_service),
        user_service : UserService = Depends(get_user_service)) -> UserSettingsService:
    return UserSettingsService(db, token_service, user_service)