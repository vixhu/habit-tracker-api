import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException

from app.d1 import execute, fetch_one
from app.services.token_service import TokenService, get_token_service
from app.services.transactional_email import send_otp_email
from app.services.user_service import UserService, get_user_service
from config import settings
from database import get_db


class EmailService:
    def __init__(self, db, token_service: TokenService, user_service: UserService):
        self.db = db
        self.token_service = token_service
        self.user_service = user_service

    def generate_otp(self) -> str:
        return f"{secrets.randbelow(900_000) + 100_000:06d}"

    async def create_email_otp(self, token: str) -> str:
        user = await self.user_service.get_user_from_token(token)
        otp = self.generate_otp()
        now = datetime.now(timezone.utc)
        await execute(
            self.db,
            """
            INSERT INTO email_otps (
                user_id, otp_code, expires_at, is_used,
                created_at, created_by, updated_at, updated_by
            ) VALUES (?, ?, ?, 0, ?, ?, ?, ?)
            """,
            (
                user.id,
                otp,
                now + timedelta(minutes=settings.otp_expire_minutes),
                now,
                user.id,
                now,
                user.id,
            ),
        )
        return otp

    async def send_otp(self, token: str):
        otp_code = await self.create_email_otp(token)
        user = await self.user_service.get_user_from_token(token)
        await send_otp_email(user.email, otp_code)
        response = {"status": "success", "message": "OTP sent successfully"}
        if settings.debug_return_otp:
            response["otp"] = otp_code
        return response

    async def find_valid_otp(self, user_id: int, otp: str):
        return await fetch_one(
            self.db,
            """
            SELECT * FROM email_otps
            WHERE user_id = ? AND otp_code = ? AND expires_at > ? AND is_used = 0
            """,
            (user_id, str(otp), datetime.now(timezone.utc)),
        )

    async def verify_otp(self, otp, token: str):
        user = await self.user_service.get_user_from_token(token)
        email_otp = await self.find_valid_otp(user.id, otp)
        if email_otp is None:
            raise HTTPException(status_code=404, detail="Invalid or expired OTP")
        await self.invalidate_otps_for_user(user.id)
        return {"status": "success", "message": "OTP verified successfully"}

    async def invalidate_otps_for_user(self, user_id: int) -> None:
        now = datetime.now(timezone.utc)
        await execute(
            self.db,
            """
            UPDATE email_otps
            SET is_used = 1, updated_at = ?, updated_by = ?
            WHERE user_id = ? AND is_used = 0
            """,
            (now, user_id, user_id),
        )

    async def invalidate_unused_otps(self, token: str):
        user = await self.user_service.get_user_from_token(token)
        await self.invalidate_otps_for_user(user.id)
        return {"status": "success", "message": "Unused OTPs invalidated successfully"}


async def get_email_service(
    db=Depends(get_db),
    token_service: TokenService = Depends(get_token_service),
    user_service: UserService = Depends(get_user_service),
) -> EmailService:
    return EmailService(db, token_service, user_service)
