from datetime import datetime, timezone

from fastapi import Depends, HTTPException

from app.d1 import execute, fetch_all, fetch_one, placeholders
from app.schemas.users import (
    PrivateUserResponse,
    PublicHabitSummary,
    PublicProfileResponse,
    PublicUserResponse,
    UserUpdate,
)
from app.services.password_service import PasswordService, get_password_service
from app.services.token_service import (
    TokenService,
    get_token_service,
    normalize_bearer_token,
)
from app.services.validation_service import ValidationService, get_validation_service
from database import get_db


def _now() -> datetime:
    return datetime.now(timezone.utc)


class UserService:
    def __init__(
        self,
        db,
        validation_service: ValidationService,
        password_service: PasswordService,
        token_service: TokenService,
    ):
        self.db = db
        self.validation_service = validation_service
        self.password_service = password_service
        self.token_service = token_service

    async def update_profile(self, user_update: UserUpdate, token):
        user = await self.get_user_from_token(token)
        if user.id != user_update.id:
            raise HTTPException(
                status_code=403, detail="You are not authorized to update this user"
            )
        if user.username != user_update.username:
            await self.validation_service.check_if_username_exists(user_update.username)
        now = _now()
        await execute(
            self.db,
            """
            UPDATE users
            SET username = ?, first_name = ?, last_name = ?, updated_at = ?, updated_by = ?
            WHERE id = ?
            """,
            (
                user_update.username,
                user_update.first_name,
                user_update.last_name,
                now,
                user.id,
                user.id,
            ),
        )
        return {"status": "success", "message": "Profile updated successfully"}

    async def get_public_profile(self, username: str):
        user = await fetch_one(
            self.db, "SELECT * FROM users WHERE username = ?", (username,)
        )
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        habits = await fetch_all(
            self.db,
            """
            SELECT * FROM habits
            WHERE user_id = ? AND is_active = 1 AND is_public = 1 AND is_archived = 0
            """,
            (user.id,),
        )
        return PublicProfileResponse(
            user=PublicUserResponse.model_validate(user),
            habits=[PublicHabitSummary.model_validate(habit) for habit in habits],
        )

    async def get_me(self, token: str) -> PrivateUserResponse:
        user = await self.get_user_from_token(token)
        return PrivateUserResponse.model_validate(user)

    async def get_profile(self, username: str, token: str):
        user = await self.get_user_from_token(token)
        profile = await fetch_one(
            self.db, "SELECT * FROM users WHERE username = ?", (username,)
        )
        if profile is None:
            raise HTTPException(status_code=404, detail="User not found")
        if profile.id != user.id:
            raise HTTPException(
                status_code=403, detail="You are not authorized to view this profile"
            )
        return PrivateUserResponse.model_validate(profile)

    async def get_user_from_token(self, token):
        user_id = self.token_service.verify_access_token(normalize_bearer_token(token))
        if user_id is None:
            raise HTTPException(status_code=404, detail="User not found")
        return await self.get_user_by_id(int(user_id))

    async def assert_path_username(self, username: str, token):
        user = await self.get_user_from_token(token)
        if user.username != username:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to modify this profile",
            )
        return user

    async def update_email(self, email: str, token):
        user = await self.get_user_from_token(token)
        if user.email == email:
            return {
                "status": "success",
                "message": "Email is already the same",
                "requires_verification": False,
            }
        await self.validation_service.check_if_email_exists(email)
        now = _now()
        await execute(
            self.db,
            """
            UPDATE users
            SET email = ?, is_email_verified = 0, updated_at = ?, updated_by = ?
            WHERE id = ?
            """,
            (email, now, user.id, user.id),
        )
        return {
            "status": "success",
            "message": "Email updated. Verify your new address using the OTP we sent.",
            "requires_verification": True,
        }

    async def export_user_data(self, token: str) -> dict:
        user = await self.get_user_from_token(token)
        settings_row = await fetch_one(
            self.db, "SELECT * FROM user_settings WHERE user_id = ?", (user.id,)
        )
        habits = await fetch_all(
            self.db, "SELECT * FROM habits WHERE user_id = ?", (user.id,)
        )
        habit_ids = [habit.id for habit in habits]
        if habit_ids:
            schedules = await fetch_all(
                self.db,
                f"SELECT * FROM habit_schedules WHERE habit_id IN ({placeholders(len(habit_ids))})",
                tuple(habit_ids),
            )
        else:
            schedules = []
        completions = await fetch_all(
            self.db, "SELECT * FROM habit_completions WHERE user_id = ?", (user.id,)
        )
        events = await fetch_all(
            self.db, "SELECT * FROM habit_events WHERE user_id = ?", (user.id,)
        )
        return {
            "exported_at": _now().isoformat(),
            "user": PrivateUserResponse.model_validate(user).model_dump(mode="json"),
            "settings": settings_row.to_dict() if settings_row else None,
            "habits": [habit.to_dict() for habit in habits],
            "habit_schedules": [schedule.to_dict() for schedule in schedules],
            "habit_completions": [completion.to_dict() for completion in completions],
            "habit_events": [event.to_dict() for event in events],
        }

    async def update_avatar(self, avatar_url, token):
        user = await self.get_user_from_token(token)
        now = _now()
        await execute(
            self.db,
            """
            UPDATE users SET avatar_url = ?, updated_at = ?, updated_by = ? WHERE id = ?
            """,
            (avatar_url, now, user.id, user.id),
        )
        return {"status": "success", "message": "Avatar updated successfully"}

    async def update_timezone(self, tz: str, token):
        user = await self.get_user_from_token(token)
        now = _now()
        await execute(
            self.db,
            """
            UPDATE users SET timezone = ?, updated_at = ?, updated_by = ? WHERE id = ?
            """,
            (tz, now, user.id, user.id),
        )
        return {"status": "success", "message": "Timezone updated successfully"}

    async def delete_account(self, user_id, token):
        user = await self.get_user_from_token(token)
        if user.id != user_id:
            raise HTTPException(
                status_code=403, detail="You are not authorized to delete this account"
            )
        now = _now()
        await execute(
            self.db,
            """
            UPDATE users
            SET is_active = 0, deleted_at = ?, deleted_by = ?
            WHERE id = ?
            """,
            (now, user_id, user.id),
        )
        return {"status": "success", "message": "Account deleted successfully"}

    async def get_user_by_id(self, user_id: int):
        user = await fetch_one(self.db, "SELECT * FROM users WHERE id = ?", (user_id,))
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user


async def get_user_service(
    db=Depends(get_db),
    validation_service: ValidationService = Depends(get_validation_service),
    password_service: PasswordService = Depends(get_password_service),
    token_service: TokenService = Depends(get_token_service),
) -> UserService:
    return UserService(db, validation_service, password_service, token_service)
