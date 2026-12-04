from datetime import datetime, timezone

from fastapi import Depends, HTTPException

from app.d1 import DatabaseError, execute, execute_batch, fetch_one
from app.schemas.sessions import SessionListResponse, SessionResponse
from app.schemas.users import PrivateUserResponse, UserCreate
from app.services.email_service import EmailService, get_email_service
from app.services.password_service import PasswordService, get_password_service
from app.services.token_service import (
    TokenService,
    get_token_service,
    normalize_bearer_token,
)
from app.services.transactional_email import send_password_reset_email
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service
from config import settings
from database import get_db

_LOGIN_FAILURE = "Invalid username or password"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class AuthService:
    def __init__(
        self,
        db,
        user_service: UserService,
        validation_service: ValidationService,
        token_service: TokenService,
        password_service: PasswordService,
        email_service: EmailService,
    ):
        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service
        self.token_service = token_service
        self.password_service = password_service
        self.email_service = email_service

    async def register_user(self, user_create: UserCreate):
        await self.validation_service.check_if_username_exists(user_create.username)
        await self.validation_service.check_if_email_exists(user_create.email)
        password_hash = self.password_service.hash_password(user_create.password)
        now = _now()
        try:
            await execute_batch(
                self.db,
                [
                    (
                        """
                        INSERT INTO users (
                            username, email, password, first_name, last_name, timezone,
                            last_login_at, is_admin, is_email_verified, is_active,
                            created_at, created_by, updated_at, updated_by
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0, 1, ?, 0, ?, 0)
                        """,
                        (
                            user_create.username,
                            user_create.email,
                            password_hash,
                            user_create.first_name,
                            user_create.last_name,
                            user_create.timezone,
                            now,
                            now,
                            now,
                        ),
                    ),
                    (
                        """
                        UPDATE users
                        SET created_by = last_insert_rowid(),
                            updated_by = last_insert_rowid()
                        WHERE id = last_insert_rowid()
                        """,
                        (),
                    ),
                    (
                        """
                        INSERT INTO user_settings (
                            user_id, theme, language, time_format, date_format,
                            notifications_enabled, push_notifications, email_notifications,
                            first_day_of_week, created_at, created_by, updated_at, updated_by
                        ) VALUES (
                            last_insert_rowid(), 'system', 'en', '12h', 'DD/MM/YYYY',
                            1, 1, 1, 0, ?, last_insert_rowid(), ?, last_insert_rowid()
                        )
                        """,
                        (now, now),
                    ),
                ],
            )
        except DatabaseError as exc:
            if "UNIQUE" in str(exc).upper():
                raise HTTPException(
                    status_code=400, detail="Username or email already exists"
                ) from exc
            raise
        return {"status": "success", "message": "User registered successfully"}

    async def login_user(self, username: str, password: str):
        user = await fetch_one(
            self.db, "SELECT * FROM users WHERE username = ?", (username,)
        )
        if user is None and "@" in username:
            user = await fetch_one(
                self.db, "SELECT * FROM users WHERE email = ?", (username,)
            )
        if user is None or not user.is_active:
            raise HTTPException(status_code=401, detail=_LOGIN_FAILURE)
        stored = user.password or ""
        if not self.password_service.verify_password(password, stored):
            raise HTTPException(status_code=401, detail=_LOGIN_FAILURE)
        if settings.require_email_verification and not user.is_email_verified:
            raise HTTPException(
                status_code=403,
                detail="Email verification is required before sign-in",
            )
        await execute(
            self.db,
            "UPDATE users SET last_login_at = ? WHERE id = ?",
            (_now(), user.id),
        )
        role = "admin" if user.is_admin else "user"
        return await self.token_service.issue_token_pair(user.id, role)

    async def refresh_token(self, refresh_token: str):
        user_id = await self.token_service.verify_refresh_token(refresh_token)
        user = await self.user_service.get_user_by_id(user_id)
        role = "admin" if user.is_admin else "user"
        return await self.token_service.rotate_refresh_token(
            refresh_token, user.id, role
        )

    async def logout_user(self, access_token: str):
        self.token_service.remove_access_token(access_token)
        return {"status": "success", "message": "User logged out successfully"}

    async def logout_all_devices(self, refresh_token: str):
        await self.token_service.remove_all_refresh_tokens(refresh_token)
        return {
            "status": "success",
            "message": "User logged out of all devices successfully",
        }

    async def request_password_reset(self, email: str):
        user = await fetch_one(self.db, "SELECT * FROM users WHERE email = ?", (email,))
        if user is not None and user.is_active:
            reset_token = await self.token_service.create_reset_token(user.id)
            await send_password_reset_email(user.email, reset_token)
        return {
            "status": "success",
            "message": (
                "If an account exists for that email, password reset instructions "
                "have been sent."
            ),
        }

    async def verify_reset_token(self, reset_token: str):
        await self.token_service.get_password_reset_token(reset_token)
        return {"status": "success", "message": "Reset token is valid"}

    async def reset_password(self, reset_token: str, new_password: str):
        password_reset_token = await self.token_service.get_password_reset_token(
            reset_token
        )
        user = await self.user_service.get_user_by_id(password_reset_token.user_id)
        now = _now()
        await execute_batch(
            self.db,
            [
                (
                    """
                    UPDATE users
                    SET password = ?, updated_at = ?, updated_by = ?
                    WHERE id = ?
                    """,
                    (
                        self.password_service.hash_password(new_password),
                        now,
                        user.id,
                        user.id,
                    ),
                ),
                (
                    "UPDATE password_reset_tokens SET is_used = 1 WHERE id = ?",
                    (password_reset_token.id,),
                ),
            ],
        )
        return {"status": "success", "message": "Password reset successfully"}

    async def change_password(
        self, token: str, current_password: str, new_password: str
    ):
        raw = normalize_bearer_token(token)
        user_id = self.token_service.verify_access_token(raw)
        user = await self.user_service.get_user_by_id(int(user_id))
        if user.password is None or not self.password_service.verify_password(
            current_password, user.password
        ):
            raise HTTPException(status_code=401, detail="Invalid password")
        if current_password == new_password:
            raise HTTPException(
                status_code=400, detail="New password must be different"
            )
        now = _now()
        await execute(
            self.db,
            """
            UPDATE users SET password = ?, updated_at = ?, updated_by = ? WHERE id = ?
            """,
            (self.password_service.hash_password(new_password), now, user.id, user.id),
        )
        return {"status": "success", "message": "Password changed successfully"}

    async def send_verification_email(self, token: str):
        user = await self.user_service.get_user_from_token(token)
        if user.is_email_verified:
            raise HTTPException(status_code=400, detail="Email already verified")
        result = await self.email_service.send_otp(token)
        response = {"status": "success", "message": "OTP sent successfully"}
        if "otp" in result:
            response["otp"] = result["otp"]
        return response

    async def verify_email(self, verification_code: str, token: str):
        user = await self.user_service.get_user_from_token(token)
        email_otp = await self.email_service.find_valid_otp(user.id, verification_code)
        if email_otp is None:
            raise HTTPException(status_code=404, detail="Invalid or expired OTP")
        now = _now()
        await execute_batch(
            self.db,
            [
                (
                    """
                    UPDATE email_otps
                    SET is_used = 1, updated_at = ?, updated_by = ?
                    WHERE user_id = ? AND is_used = 0
                    """,
                    (now, user.id, user.id),
                ),
                (
                    """
                    UPDATE users
                    SET is_email_verified = 1, updated_at = ?, updated_by = ?
                    WHERE id = ?
                    """,
                    (now, user.id, user.id),
                ),
            ],
        )
        return {"status": "success", "message": "Email verified successfully"}

    async def get_current_user(self, token: str) -> PrivateUserResponse:
        return await self.user_service.get_me(token)

    async def list_sessions(self, token: str) -> SessionListResponse:
        user = await self.user_service.get_user_from_token(token)
        rows = await self.token_service.list_active_sessions(user.id)
        return SessionListResponse(
            sessions=[SessionResponse.model_validate(row) for row in rows]
        )

    async def revoke_session(self, session_id: int, token: str) -> dict:
        user = await self.user_service.get_user_from_token(token)
        await self.token_service.revoke_session_by_id(user.id, session_id)
        return {"status": "success", "message": "Session revoked successfully"}

    async def check_username_available(self, username: str) -> dict:
        return {"available": not await self.validation_service.username_taken(username)}

    async def check_email_available(self, email: str) -> dict:
        return {"available": not await self.validation_service.email_taken(email)}

    async def resend_verification_email(self, token: str):
        user = await self.user_service.get_user_from_token(token)
        if user.is_email_verified:
            raise HTTPException(status_code=400, detail="Email already verified")
        await self.email_service.invalidate_unused_otps(token)
        result = await self.email_service.send_otp(token)
        response = {"status": "success", "message": "OTP sent successfully"}
        if "otp" in result:
            response["otp"] = result["otp"]
        return response


async def get_auth_service(
    db=Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
    token_service: TokenService = Depends(get_token_service),
    password_service: PasswordService = Depends(get_password_service),
    email_service: EmailService = Depends(get_email_service),
) -> AuthService:
    return AuthService(
        db,
        user_service,
        validation_service,
        token_service,
        password_service,
        email_service,
    )
