import hashlib
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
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
from app.models.user_sessions import UserSession
from config import settings
from database import get_db

oauth2_scheme = HTTPBearer(auto_error=True)

DEFAULT_USER_ROLE = "user"


def normalize_bearer_token(token: str | HTTPAuthorizationCredentials) -> str:
    if isinstance(token, HTTPAuthorizationCredentials):
        return token.credentials
    return token


def get_bearer_token(
    credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme),
) -> str:
    return credentials.credentials


class TokenService:
    def __init__(self, db):
        self.db = db

    @staticmethod
    def verify_access_token(token: str | HTTPAuthorizationCredentials):
        raw = normalize_bearer_token(token)
        try:
            payload = jwt_decode(
                raw, settings.access_secret, algorithms=[settings.algorithm]
            )
            return payload["sub"]
        except ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid Token")

    def verify_refresh_token(self, refresh_token: str) -> int:
        try:
            payload = jwt_decode(
                refresh_token,
                settings.refresh_secret,
                algorithms=[settings.algorithm],
            )
            user_id = int(payload["sub"])
        except (ExpiredSignatureError, InvalidTokenError, KeyError, ValueError):
            raise HTTPException(
                status_code=401, detail="Invalid or expired refresh token"
            )

        token_hash = self._hash_token(refresh_token)
        session = (
            self.db.query(UserSession)
            .filter(
                UserSession.user_id == user_id,
                UserSession.refresh_token_hash == token_hash,
                UserSession.is_revoked == False,
                UserSession.expires_at > datetime.now(timezone.utc),
            )
            .first()
        )
        if session is None:
            raise HTTPException(
                status_code=401, detail="Invalid or expired refresh token"
            )
        return user_id

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def store_refresh_session(self, user_id: int, refresh_token: str) -> None:
        now = datetime.now(timezone.utc)
        session = UserSession(
            user_id=user_id,
            refresh_token_hash=self._hash_token(refresh_token),
            expires_at=now + timedelta(days=settings.refresh_token_expire_days),
            is_revoked=False,
            created_at=now,
            created_by=user_id,
            updated_at=now,
            updated_by=user_id,
        )
        self.db.add(session)
        self.db.commit()

    def remove_access_token(
        self, access_token: str | HTTPAuthorizationCredentials
    ) -> None:
        """Stateless JWT access tokens cannot be revoked without a blocklist; no-op."""
        normalize_bearer_token(access_token)

    def remove_all_refresh_tokens(self, refresh_token: str) -> None:
        user_id = self.verify_refresh_token(refresh_token)
        now = datetime.now(timezone.utc)
        sessions = (
            self.db.query(UserSession)
            .filter(UserSession.user_id == user_id, UserSession.is_revoked == False)
            .all()
        )
        for session in sessions:
            session.is_revoked = True
            session.revoked_at = now
            session.updated_at = now
            session.updated_by = user_id
        self.db.commit()

    def revoke_session_by_id(self, user_id: int, session_id: int) -> None:
        now = datetime.now(timezone.utc)
        session = (
            self.db.query(UserSession)
            .filter(
                UserSession.id == session_id,
                UserSession.user_id == user_id,
                UserSession.is_revoked == False,
            )
            .first()
        )
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        session.is_revoked = True
        session.revoked_at = now
        session.updated_at = now
        session.updated_by = user_id
        self.db.commit()

    def list_active_sessions(self, user_id: int) -> list[UserSession]:
        now = datetime.now(timezone.utc)
        return (
            self.db.query(UserSession)
            .filter(
                UserSession.user_id == user_id,
                UserSession.is_revoked == False,
                UserSession.expires_at > now,
            )
            .order_by(UserSession.created_at.desc())
            .all()
        )

    def revoke_refresh_token(self, refresh_token: str) -> None:
        token_hash = self._hash_token(refresh_token)
        now = datetime.now(timezone.utc)
        session = (
            self.db.query(UserSession)
            .filter(
                UserSession.refresh_token_hash == token_hash,
                UserSession.is_revoked == False,
            )
            .first()
        )
        if session is not None:
            session.is_revoked = True
            session.revoked_at = now
            session.updated_at = now
            session.updated_by = session.user_id
            self.db.commit()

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
        token_hash = self._hash_token(reset_token)
        password_reset_token = (
            self.db.query(PasswordResetToken)
            .filter(
                PasswordResetToken.reset_token == token_hash,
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
            reset_token=self._hash_token(token),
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

    def create_access_token(self, user_id: int, user_role: str = DEFAULT_USER_ROLE):
        return self.create_jwt_token(
            data={"sub": str(user_id), "role": user_role},
            secret=settings.access_secret,
            expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        )

    def issue_token_pair(
        self, user_id: int, user_role: str = DEFAULT_USER_ROLE
    ) -> dict:
        access_token = self.create_access_token(user_id, user_role)
        refresh_token = self.create_refresh_token(user_id, user_role)
        self.store_refresh_session(user_id, refresh_token)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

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
