from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.habit import Habit
from app.models.habit_completion import HabitCompletion
from app.models.habit_event import HabitEvent
from app.models.habit_schedule import HabitSchedule
from app.models.user import User
from app.models.user_setting import UserSetting
from app.schemas.user import (
    PublicHabitSummary,
    PublicProfileResponse,
    UserPrivate,
    UserPublic,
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


class UserService:
    def __init__(
        self,
        db: Session,
        validation_service: ValidationService,
        password_service: PasswordService,
        token_service: TokenService,
    ):

        self.db = db
        self.validation_service = validation_service
        self.password_service = password_service
        self.token_service = token_service

    def update_profile(self, user_update: UserUpdate, token):
        user = self.get_user_from_token(token)
        if user.id != user_update.id:
            raise HTTPException(
                status_code=403, detail="You are not authorized to update this user"
            )

        if user.username != user_update.username:
            self.validation_service.check_if_username_exists(user_update.username)

        user.username = user_update.username
        user.first_name = user_update.first_name
        user.last_name = user_update.last_name
        user.updated_at = datetime.now(UTC)
        user.updated_by = user.id
        self.db.commit()
        return {"status": "success", "message": "Profile updated successfully"}

    def get_public_profile(self, username: str):
        user = self.db.query(User).filter(User.username == username).first()
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        habits = (
            self.db.query(Habit)
            .filter(
                Habit.user_id == user.id,
                Habit.is_active == True,
                Habit.is_public == True,
                Habit.is_archived == False,
            )
            .all()
        )

        return PublicProfileResponse(
            user=UserPublic.model_validate(user),
            habits=[PublicHabitSummary.model_validate(h) for h in habits],
        )

    def get_me(self, token: str) -> UserPrivate:
        user = self.get_user_from_token(token)
        return UserPrivate.model_validate(user)

    def get_profile(self, username: str, token: str):
        user = self.get_user_from_token(token)
        profile = self.db.query(User).filter(User.username == username).first()
        if profile is None:
            raise HTTPException(status_code=404, detail="User not found")
        if profile.id != user.id:
            raise HTTPException(
                status_code=403, detail="You are not authorized to view this profile"
            )
        return UserPrivate.model_validate(profile)

    def get_user_from_token(self, token):
        user_id = self.token_service.verify_access_token(normalize_bearer_token(token))
        if user_id is None:
            raise HTTPException(status_code=404, detail="User not found")
        return self.get_user_by_id(int(user_id))

    def assert_path_username(self, username: str, token) -> User:
        user = self.get_user_from_token(token)
        if user.username != username:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to modify this profile",
            )
        return user

    def update_email(self, email: str, token):
        user = self.get_user_from_token(token)
        if user.email == email:
            return {
                "status": "success",
                "message": "Email is already the same",
                "requires_verification": False,
            }
        self.validation_service.check_if_email_exists(email)
        user.email = email
        user.is_email_verified = False
        user.updated_at = datetime.now(UTC)
        user.updated_by = user.id
        self.db.commit()
        return {
            "status": "success",
            "message": (
                "Email updated. Verify your new address using the OTP sent "
                "to your inbox."
            ),
            "requires_verification": True,
        }

    def export_user_data(self, token: str) -> dict:
        user = self.get_user_from_token(token)
        settings_row = (
            self.db.query(UserSetting).filter(UserSetting.user_id == user.id).first()
        )
        habits = self.db.query(Habit).filter(Habit.user_id == user.id).all()
        habit_ids = [h.id for h in habits]
        schedules = (
            self.db.query(HabitSchedule)
            .filter(HabitSchedule.habit_id.in_(habit_ids))
            .all()
            if habit_ids
            else []
        )
        completions = (
            self.db.query(HabitCompletion)
            .filter(HabitCompletion.user_id == user.id)
            .all()
        )
        events = self.db.query(HabitEvent).filter(HabitEvent.user_id == user.id).all()
        return {
            "exported_at": datetime.now(UTC).isoformat(),
            "user": UserPrivate.model_validate(user).model_dump(mode="json"),
            "settings": self._row_dict(settings_row) if settings_row else None,
            "habits": [self._row_dict(h) for h in habits],
            "habit_schedules": [self._row_dict(s) for s in schedules],
            "habit_completions": [self._row_dict(c) for c in completions],
            "habit_events": [self._row_dict(e) for e in events],
        }

    @staticmethod
    def _row_dict(row) -> dict:
        return {
            key: value for key, value in row.__dict__.items() if not key.startswith("_")
        }

    def update_avatar(self, avatar_url, token):
        user = self.get_user_from_token(token)
        user.avatar_url = avatar_url
        user.updated_at = datetime.now(UTC)
        user.updated_by = user.id
        self.db.commit()
        return {"status": "success", "message": "Avatar updated successfully"}

    def update_timezone(self, timezone_name: str, token):
        user = self.get_user_from_token(token)
        try:
            ZoneInfo(timezone_name)
        except (ZoneInfoNotFoundError, ValueError):
            raise HTTPException(status_code=400, detail="Invalid timezone") from None
        user.timezone = timezone_name
        user.updated_at = datetime.now(UTC)
        user.updated_by = user.id
        self.db.commit()
        return {"status": "success", "message": "Timezone updated successfully"}

    def delete_account(self, user_id, token):
        user = self.get_user_from_token(token)
        if user.id == user_id:
            user.is_active = False
            user.deleted_at = datetime.now(UTC)
            user.deleted_by = user_id
            self.db.commit()
            return {"status": "success", "message": "Account deleted successfully"}
        else:
            raise HTTPException(
                status_code=403, detail="You are not authorized to delete this account"
            )

    def get_user_by_id(self, user_id: int):
        user = self.db.query(User).filter(User.id == user_id).first()
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user


def get_user_service(
    db: Session = Depends(get_db),
    validation_service=Depends(get_validation_service),
    password_service=Depends(get_password_service),
    token_service=Depends(get_token_service),
) -> UserService:
    return UserService(db, validation_service, password_service, token_service)
