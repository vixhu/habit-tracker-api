from datetime import UTC, datetime

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.session import SessionListResponse, SessionResponse
from app.schemas.user import UserCreate, UserPrivate
from app.services.email_delivery_service import send_password_reset_email
from app.services.email_verification_service import (
    EmailVerificationService,
    get_email_verification_service,
)
from app.services.password_service import PasswordService, get_password_service
from app.services.token_service import (
    TokenService,
    get_token_service,
    normalize_bearer_token,
)
from app.services.user_service import UserService, get_user_service
from app.services.user_settings_service import create_default_user_settings
from app.services.validation_service import ValidationService, get_validation_service
from config import settings
from database import get_db

_LOGIN_FAILURE = "Invalid username or password"


class AuthService:
    def __init__(
        self,
        db: Session,
        user_service: UserService,
        validation_service: ValidationService,
        token_service: TokenService,
        password_service: PasswordService,
        email_verification_service: EmailVerificationService,
    ):

        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service
        self.token_service = token_service
        self.password_service = password_service
        self.email_verification_service = email_verification_service

    def register_user(self, user_create: UserCreate):
        self.validation_service.check_if_username_exists(user_create.username)
        self.validation_service.check_if_email_exists(user_create.email)

        password_hash = self.password_service.hash_password(user_create.password)
        now = datetime.now(UTC)

        new_user = User(
            username=user_create.username,
            email=user_create.email,
            password=password_hash,
            first_name=user_create.first_name,
            last_name=user_create.last_name,
            timezone=user_create.timezone,
            last_login_at=now,
            created_at=now,
            created_by=0,
            updated_at=now,
            updated_by=0,
        )
        self.db.add(new_user)
        self.db.flush()
        new_user.created_by = new_user.id
        new_user.updated_by = new_user.id
        create_default_user_settings(self.db, new_user.id)
        self.db.commit()
        return {"status": "success", "message": "User registered successfully"}

    def login_user(self, username: str, password: str):
        user = self.db.query(User).filter(User.username == username).first()
        if user is None and "@" in username:
            user = self.db.query(User).filter(User.email == username).first()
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
        user.last_login_at = datetime.now(UTC)
        self.db.commit()
        role = "admin" if user.is_admin else "user"
        return self.token_service.issue_token_pair(user.id, role)

    def refresh_token(self, refresh_token: str):
        user_id = self.token_service.verify_refresh_token(refresh_token)
        user = self.user_service.get_user_by_id(user_id)
        self.token_service.revoke_refresh_token(refresh_token)
        role = "admin" if user.is_admin else "user"
        return self.token_service.issue_token_pair(user.id, role)

    def logout_user(self, access_token: str):
        self.token_service.remove_access_token(access_token)
        return {"status": "success", "message": "User logged out successfully"}

    def logout_all_devices(self, refresh_token: str):
        self.token_service.remove_all_refresh_tokens(refresh_token)
        return {
            "status": "success",
            "message": "User logged out of all devices successfully",
        }

    def forget_password(self, email: str):
        user = self.db.query(User).filter(User.email == email).first()
        if user is not None and user.is_active:
            reset_token = self.token_service.create_reset_token(user.id)
            send_password_reset_email(user.email, reset_token)
        return {
            "status": "success",
            "message": (
                "If an account exists for that email, password reset instructions "
                "have been sent."
            ),
        }

    def verify_reset_token(self, reset_token: str):
        self.token_service.get_password_reset_token(reset_token)
        return {"status": "success", "message": "Reset token is valid"}

    def reset_password(self, reset_token: str, new_password: str):
        password_reset_token = self.token_service.get_password_reset_token(reset_token)
        user = self.user_service.get_user_by_id(password_reset_token.user_id)
        user.password = self.password_service.hash_password(new_password)
        user.updated_at = datetime.now(UTC)
        user.updated_by = user.id
        self.token_service.mark_reset_token_used(password_reset_token)
        self.db.commit()
        return {"status": "success", "message": "Password reset successfully"}

    def change_password(self, token: str, current_password: str, new_password: str):
        raw = normalize_bearer_token(token)
        user_id = self.token_service.verify_access_token(raw)
        user = self.user_service.get_user_by_id(int(user_id))
        if user.password is None or not self.password_service.verify_password(
            current_password, user.password
        ):
            raise HTTPException(status_code=401, detail="Invalid password")
        if current_password == new_password:
            raise HTTPException(
                status_code=400, detail="New password must be different"
            )

        user.password = self.password_service.hash_password(new_password)
        user.updated_at = datetime.now(UTC)
        user.updated_by = user.id
        self.db.commit()
        return {"status": "success", "message": "Password changed successfully"}

    def send_verification_email(self, token: str):
        user = self.user_service.get_user_from_token(token)
        if user.is_email_verified:
            raise HTTPException(status_code=400, detail="Email already verified")

        result = self.email_verification_service.send_otp(token)
        response = {"status": "success", "message": "OTP sent successfully"}
        if "otp" in result:
            response["otp"] = result["otp"]
        return response

    def verify_email(self, verification_code: str, token: str):
        user = self.user_service.get_user_from_token(token)
        self.email_verification_service.verify_otp(verification_code, token)
        user.is_email_verified = True
        user.updated_at = datetime.now(UTC)
        user.updated_by = user.id
        self.db.commit()
        return {"status": "success", "message": "Email verified successfully"}

    def get_current_user(self, token: str) -> UserPrivate:
        return self.user_service.get_me(token)

    def list_sessions(self, token: str) -> SessionListResponse:
        user = self.user_service.get_user_from_token(token)
        rows = self.token_service.list_active_sessions(user.id)
        return SessionListResponse(
            sessions=[SessionResponse.model_validate(row) for row in rows]
        )

    def revoke_session(self, session_id: int, token: str) -> dict:
        user = self.user_service.get_user_from_token(token)
        self.token_service.revoke_session_by_id(user.id, session_id)
        return {"status": "success", "message": "Session revoked successfully"}

    def check_username_available(self, username: str) -> dict:
        return {"available": not self.validation_service.username_taken(username)}

    def check_email_available(self, email: str) -> dict:
        return {"available": not self.validation_service.email_taken(email)}

    def resend_verification_email(self, token: str):
        user = self.user_service.get_user_from_token(token)
        if user.is_email_verified:
            raise HTTPException(status_code=400, detail="Email already verified")
        self.email_verification_service.invalidate_unused_otps(token)
        result = self.email_verification_service.send_otp(token)
        response = {"status": "success", "message": "OTP sent successfully"}
        if "otp" in result:
            response["otp"] = result["otp"]
        return response


def get_auth_service(
    db: Session = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
    token_service: TokenService = Depends(get_token_service),
    password_service: PasswordService = Depends(get_password_service),
    email_verification_service: EmailVerificationService = Depends(
        get_email_verification_service
    ),
) -> AuthService:

    return AuthService(
        db,
        user_service,
        validation_service,
        token_service,
        password_service,
        email_verification_service,
    )
