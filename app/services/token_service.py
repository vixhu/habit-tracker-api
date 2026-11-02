from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from jwt import (
    ExpiredSignatureError,
    InvalidTokenError,
)
from jwt import (
    decode as jwt_decode,
)
from jwt import (
    encode as jwt_encode,
)
from sqlalchemy.orm import Session

from app.models.password_reset_tokens import PasswordResetToken
from config import settings
from database import get_db

oauth2_scheme = HTTPBearer(auto_error=True)


class TokenService:
    def __init__(self, db):
        self.db = db

    @staticmethod
    def verify_access_token(token: str):
        try:
            payload = jwt_decode(
                token, settings.access_secret, algorithms=[settings.algorithm]
            )
            return payload["sub"]
        except ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid Token")

    @staticmethod
    def verify_temp_token(token: str):
        try:
            payload = jwt_decode(
                token, settings.temp_secret, algorithms=[settings.algorithm]
            )
            return payload["sub"]
        except ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid Token")

    def invalidate_unused_reset_tokens(self, user_id: int):
        reset_tokens = (
            self.db.query(PasswordResetToken)
            .filter(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.is_used == False,
                PasswordResetToken.expires_at > datetime.now(timezone.utc),
            )
            .all()
        )

        for token in reset_tokens:
            token.is_used = True

        self.db.commit()

    @staticmethod
    def decode_token(token: str, secret: str):
        try:
            payload = jwt_decode(token, secret, algorithms=[settings.algorithm])
            return payload["sub"]
        except InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid or expired Token")

    def get_password_reset_token(self, reset_token: str):
        user_id = self.verify_temp_token(reset_token)
        password_reset_token = (
            self.db.query(PasswordResetToken)
            .filter(
                PasswordResetToken.reset_token == reset_token,
                PasswordResetToken.user_id == int(user_id),
                PasswordResetToken.is_used == False,
                PasswordResetToken.expires_at > datetime.now(timezone.utc),
            )
            .first()
        )
        if password_reset_token is None:
            raise HTTPException(
                status_code=400, detail="Invalid or expired reset token"
            )
        return password_reset_token

    def mark_reset_token_used(self, password_reset_token: PasswordResetToken):
        password_reset_token.is_used = True

    def create_reset_token(self, user_id: int):
        self.invalidate_unused_reset_tokens(user_id)
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.reset_token_expire_minutes
        )
        token = self.create_jwt_token(
            data={"sub": str(user_id)},
            secret=settings.temp_secret,
            expires_delta=timedelta(minutes=settings.reset_token_expire_minutes),
        )
        new_password_reset_token = PasswordResetToken(
            user_id=user_id,
            reset_token=token,
            expires_at=expires_at,
            is_used=False,
            created_at=datetime.now(timezone.utc),
            created_by=user_id,
        )
        self.db.add(new_password_reset_token)
        self.db.commit()
        return token

    def create_refresh_token(self, user_id: int, user_role: str):
        token_data = {"sub": str(user_id), "role": user_role}
        return self.create_jwt_token(
            token_data,
            settings.refresh_secret,
            timedelta(days=settings.refresh_token_expire_days),
        )

    def create_access_token(self, user_id: int, user_role: str):
        return self.create_jwt_token(
            data={"sub": str(user_id), "role": user_role},
            secret=settings.access_secret,
            expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        )

    @staticmethod
    def create_jwt_token(data: dict, secret: str, expires_delta: timedelta):
        to_encode = data.copy()
        issued_at = datetime.now(timezone.utc)
        expire = issued_at + expires_delta
        to_encode.update({"exp": expire, "iat": issued_at})
        return jwt_encode(to_encode, secret, algorithm=settings.algorithm)

    def create_temp_token(self, user_id: int, user_role: str):
        return self.create_jwt_token(
            data={"sub": str(user_id), "role": user_role},
            secret=settings.temp_secret,
            expires_delta=timedelta(minutes=settings.reset_token_expire_minutes),
        )


def get_token_service(db: Session = Depends(get_db)) -> TokenService:
    return TokenService(db)
