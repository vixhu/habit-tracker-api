from fastapi import Depends, HTTPException

from app.config import settings
from app.schemas.users import (
    ForgotPasswordRequest,
    ResendOtpRequest,
    ResetPasswordRequest,
    UserCreate,
    VerifyEmailRequest,
)
from app.services.email_service import EmailService, get_email_service
from app.services.otp_service import OTPService, get_otp_service
from app.services.password_service import PasswordService, get_password_service
from app.services.token_service import TokenService, get_token_service
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service


class AuthService:
    def __init__(
        self,
        user_service: UserService,
        password_service: PasswordService,
        token_service: TokenService,
        validation_service: ValidationService,
        otp_service: OTPService,
        email_service: EmailService,
    ):
        self.user_service = user_service
        self.password_service = password_service
        self.token_service = token_service
        self.validation_service = validation_service
        self.otp_service = otp_service
        self.email_service = email_service

    async def register_user(self, user_create: UserCreate):
        user_create.email = self.validation_service.check_email_validity(user_create.email)
        await self.user_service.check_if_email_exists(user_create.email)
        user_create.password = self.password_service.hash_password(user_create.password)

        new_user = await self.user_service.create_user(user_create)
        otp_code = await self.otp_service.create_and_store_otp(new_user["id"])
        temp_token = self.token_service.create_temp_token(new_user["id"])
        await self.email_service.send_otp(new_user["email"], otp_code, temp_token)

        return {
            "message": "User created successfully. Please verify your email.",
            "user": new_user,
            "token": temp_token,
        }

    async def verify_email(self, request: VerifyEmailRequest):
        user_id = self.token_service.verify_temp_token(request.token)
        try:
            user_id = int(user_id)
        except Exception:
            pass

        is_valid = await self.otp_service.verify_otp(user_id, request.otp_code)
        if not is_valid:
            raise HTTPException(status_code=400, detail="Invalid or expired OTP")

        await self.user_service.mark_email_as_verified(user_id)
        return {"message": "Email verified successfully"}

    async def login(self, email: str, password: str):
        user = await self.user_service.find_user_by_email(email)
        if (
            not user
            or not user.get("hashed_password")
            or not self.password_service.verify_password(password, user["hashed_password"])
        ):
            raise HTTPException(status_code=401, detail="Invalid email or password")

        if str(user.get("is_email_verified")).lower() not in ["true", "1"]:
            raise HTTPException(status_code=401, detail="Please verify your email first")

        access_token = self.token_service.create_access_token(user["id"])
        refresh_token = self.token_service.create_refresh_token(user["id"])
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
            "user": {
                "id": user["id"],
                "email": user["email"],
            },
        }

    async def resend_otp(self, request: ResendOtpRequest):
        user = None
        if request.token:
            user_id = self._user_id_from_temp(request.token)
            user = await self.user_service.get_user_by_id(user_id)
        elif request.email:
            user = await self.user_service.find_user_by_email(request.email)
        else:
            raise HTTPException(status_code=400, detail="Email or token is required")

        if user:
            otp_code = await self.otp_service.create_and_store_otp(user["id"])
            temp_token = self.token_service.create_temp_token(user["id"])
            await self.email_service.send_otp(user["email"], otp_code, temp_token)
            return {
                "message": "If an account exists, a new code is on its way.",
                "token": temp_token if request.token else None,
            }
        return {"message": "If an account exists, a new code is on its way."}

    async def refresh(self, refresh_token: str):
        user_id = self.token_service.verify_refresh_token(refresh_token)
        user_id = self._as_int(user_id)
        user = await self.user_service.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid Token")
        return {
            "access_token": self.token_service.create_access_token(user["id"]),
            "refresh_token": self.token_service.create_refresh_token(user["id"]),
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        }

    async def logout(self):
        return {"message": "Logged out"}

    async def forgot_password(self, request: ForgotPasswordRequest):
        user = await self.user_service.find_user_by_email(request.email)
        if user:
            otp_code = await self.otp_service.create_and_store_otp(user["id"], "PASSWORD")
            temp_token = self.token_service.create_temp_token(user["id"])
            await self.email_service.send_password_reset(user["email"], otp_code, temp_token)
        return {"message": "If an account exists, a reset code is on its way."}

    async def reset_password(self, request: ResetPasswordRequest):
        user_id = self._user_id_from_temp(request.token)
        if not request.otp_code:
            raise HTTPException(status_code=400, detail="OTP code is required")
        is_valid = await self.otp_service.verify_otp(user_id, request.otp_code, "PASSWORD")
        if not is_valid:
            raise HTTPException(status_code=400, detail="Invalid or expired OTP")
        hashed = self.password_service.hash_password(request.new_password)
        await self.user_service.update_password(user_id, hashed)
        return {"message": "Password updated"}

    async def me(self, token: str):
        user = await self.user_service.get_user_from_token(token)
        created = user.get("created_at")
        return {
            "id": user["id"],
            "email": user["email"],
            "username": user.get("username"),
            "created_at": str(created) if created is not None else None,
        }

    def _user_id_from_temp(self, token: str) -> int:
        return self._as_int(self.token_service.verify_temp_token(token))

    @staticmethod
    def _as_int(user_id):
        try:
            return int(user_id)
        except Exception:
            return user_id


def get_auth_service(
    user_service: UserService = Depends(get_user_service),
    password_service: PasswordService = Depends(get_password_service),
    token_service: TokenService = Depends(get_token_service),
    validation_service: ValidationService = Depends(get_validation_service),
    otp_service: OTPService = Depends(get_otp_service),
    email_service: EmailService = Depends(get_email_service),
) -> AuthService:
    return AuthService(
        user_service,
        password_service,
        token_service,
        validation_service,
        otp_service,
        email_service,
    )
