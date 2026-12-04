from datetime import datetime, timezone

from fastapi import Depends, HTTPException

from app.d1 import execute, fetch_one
from app.schemas.user_settings import UserSettingsRequest
from app.services.token_service import TokenService, get_token_service
from app.services.user_service import UserService, get_user_service
from database import get_db


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def create_default_user_settings(db, user_id: int):
    existing = await fetch_one(
        db, "SELECT * FROM user_settings WHERE user_id = ?", (user_id,)
    )
    if existing is not None:
        return existing
    now = _now()
    await execute(
        db,
        """
        INSERT INTO user_settings (
            user_id, theme, language, time_format, date_format,
            notifications_enabled, push_notifications, email_notifications,
            first_day_of_week, created_at, created_by, updated_at, updated_by
        ) VALUES (?, 'system', 'en', '12h', 'DD/MM/YYYY', 1, 1, 1, 0, ?, ?, ?, ?)
        """,
        (user_id, now, user_id, now, user_id),
    )
    return await fetch_one(
        db, "SELECT * FROM user_settings WHERE user_id = ?", (user_id,)
    )


class UserSettingsService:
    def __init__(self, db, token_service: TokenService, user_service: UserService):
        self.db = db
        self.token_service = token_service
        self.user_service = user_service

    async def get_settings(self, token):
        user = await self.user_service.get_user_from_token(token)
        user_settings = await fetch_one(
            self.db, "SELECT * FROM user_settings WHERE user_id = ?", (user.id,)
        )
        if user_settings is None:
            raise HTTPException(status_code=404, detail="User settings not found")
        return user_settings

    async def update_settings(self, settings_data: UserSettingsRequest, token):
        user = await self.user_service.get_user_from_token(token)
        user_settings = await fetch_one(
            self.db, "SELECT id FROM user_settings WHERE user_id = ?", (user.id,)
        )
        if user_settings is None:
            raise HTTPException(status_code=404, detail="User settings not found")
        await execute(
            self.db,
            """
            UPDATE user_settings
            SET theme = ?, language = ?, time_format = ?, date_format = ?,
                notifications_enabled = ?, push_notifications = ?,
                email_notifications = ?, first_day_of_week = ?,
                updated_at = ?, updated_by = ?
            WHERE user_id = ?
            """,
            (
                settings_data.theme,
                settings_data.language,
                settings_data.time_format,
                settings_data.date_format,
                settings_data.notifications_enabled,
                settings_data.push_notifications,
                settings_data.email_notifications,
                settings_data.first_day_of_week,
                _now(),
                user.id,
                user.id,
            ),
        )
        return {"status": "success", "message": "Settings updated successfully"}

    async def set_default_settings(self, token):
        user = await self.user_service.get_user_from_token(token)
        existing = await fetch_one(
            self.db, "SELECT id FROM user_settings WHERE user_id = ?", (user.id,)
        )
        if existing is None:
            await create_default_user_settings(self.db, user.id)
            return {
                "status": "success",
                "message": "Default settings created successfully",
            }
        return {"status": "success", "message": "User settings already exist"}


async def get_user_settings_service(
    db=Depends(get_db),
    token_service: TokenService = Depends(get_token_service),
    user_service: UserService = Depends(get_user_service),
) -> UserSettingsService:
    return UserSettingsService(db, token_service, user_service)
