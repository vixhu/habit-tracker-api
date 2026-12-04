import secrets
from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.email_otp import EmailOTP
from app.services.email_delivery_service import send_otp_email
from app.services.token_service import TokenService, get_token_service
from app.services.user_service import UserService, get_user_service
from config import settings
from database import get_db


class EmailVerificationService:
    def __init__(
        self, db: Session, token_service: TokenService, user_service: UserService
    ):
        self.db = db
        self.token_service = token_service
        self.user_service = user_service

    def generate_otp(self) -> str:
        return f"{secrets.randbelow(900_000) + 100_000:06d}"

    def create_email_otp(self, token: str) -> str:
        user = self.user_service.get_user_from_token(token)
        otp = self.generate_otp()
        now = datetime.now(UTC)

        new_email_otp = EmailOTP(
            user_id=user.id,
            otp_code=str(otp),
            expires_at=now + timedelta(minutes=settings.otp_expire_minutes),
            is_used=False,
            created_at=now,
            created_by=user.id,
            updated_at=now,
            updated_by=user.id,
        )
        self.db.add(new_email_otp)
        self.db.commit()
        return new_email_otp.otp_code

    def send_otp(self, token: str):
        otp_code = self.create_email_otp(token)
        user = self.user_service.get_user_from_token(token)
        send_otp_email(user.email, otp_code)
        response = {"status": "success", "message": "OTP sent successfully"}
        if settings.debug_return_otp:
            response["otp"] = otp_code
        return response

    def verify_otp(self, otp, token: str):
        user = self.user_service.get_user_from_token(token)
        email_otp = (
            self.db.query(EmailOTP)
            .filter(
                EmailOTP.user_id == user.id,
                EmailOTP.otp_code == otp,
                EmailOTP.expires_at > datetime.now(UTC),
                EmailOTP.is_used == False,
            )
            .first()
        )

        if email_otp is None:
            raise HTTPException(status_code=404, detail="Invalid or expired OTP")
        email_otp.is_used = True
        self.db.commit()
        self.invalidate_otps_for_user(user.id)
        return {"status": "success", "message": "OTP verified successfully"}

    def invalidate_otps_for_user(self, user_id: int) -> None:
        otps = (
            self.db.query(EmailOTP)
            .filter(
                EmailOTP.user_id == user_id,
                EmailOTP.is_used == False,
                EmailOTP.expires_at > datetime.now(UTC),
            )
            .all()
        )
        for otp in otps:
            otp.is_used = True
        self.db.commit()

    def invalidate_unused_otps(self, token: str):
        user = self.user_service.get_user_from_token(token)
        self.invalidate_otps_for_user(user.id)
        return {"status": "success", "message": "Unused OTPs invalidated successfully"}


def get_email_verification_service(
    db: Session = Depends(get_db),
    token_service: TokenService = Depends(get_token_service),
    user_service: UserService = Depends(get_user_service),
) -> EmailVerificationService:
    return EmailVerificationService(db, token_service, user_service)
