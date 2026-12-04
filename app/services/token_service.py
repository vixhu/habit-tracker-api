import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import ExpiredSignatureError, InvalidTokenError
from jwt import decode as jwt_decode
from jwt import encode as jwt_encode

from app.d1 import execute, execute_batch, fetch_all, fetch_one
from config import settings
from database import get_db

oauth2_scheme = HTTPBearer(auto_error=True)

DEFAULT_USER_ROLE = "user"


def normalize_bearer_token(token: str | HTTPAuthorizationCredentials) -> str:
    if isinstance(token, HTTPAuthorizationCredentials):
        return token.credentials
    return token


async def get_bearer_token(
    credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme),
) -> str:
    return credentials.credentials


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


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

    async def verify_refresh_token(self, refresh_token: str) -> int:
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
        session = await fetch_one(
            self.db,
            """
            SELECT id FROM user_sessions
            WHERE user_id = ?
              AND refresh_token_hash = ?
              AND is_revoked = 0
              AND expires_at > ?
            """,
            (user_id, token_hash, utc_now()),
        )
        if session is None:
            raise HTTPException(
                status_code=401, detail="Invalid or expired refresh token"
            )
        return user_id

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    async def store_refresh_session(self, user_id: int, refresh_token: str) -> None:
        now = utc_now()
        expires_at = now + timedelta(days=settings.refresh_token_expire_days)
        await execute(
            self.db,
            """
            INSERT INTO user_sessions (
                user_id, refresh_token_hash, expires_at, is_revoked,
                created_at, created_by, updated_at, updated_by
            ) VALUES (?, ?, ?, 0, ?, ?, ?, ?)
            """,
            (
                user_id,
                self._hash_token(refresh_token),
                expires_at,
                now,
                user_id,
                now,
                user_id,
            ),
        )

    def remove_access_token(
        self, access_token: str | HTTPAuthorizationCredentials
    ) -> None:
        """Stateless JWT access tokens cannot be revoked without a blocklist."""
        normalize_bearer_token(access_token)

    async def remove_all_refresh_tokens(self, refresh_token: str) -> None:
        user_id = await self.verify_refresh_token(refresh_token)
        now = utc_now()
        await execute(
            self.db,
            """
            UPDATE user_sessions
            SET is_revoked = 1, revoked_at = ?, updated_at = ?, updated_by = ?
            WHERE user_id = ? AND is_revoked = 0
            """,
            (now, now, user_id, user_id),
        )

    async def revoke_session_by_id(self, user_id: int, session_id: int) -> None:
        now = utc_now()
        session = await fetch_one(
            self.db,
            """
            SELECT id FROM user_sessions
            WHERE id = ? AND user_id = ? AND is_revoked = 0
            """,
            (session_id, user_id),
        )
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        await execute(
            self.db,
            """
            UPDATE user_sessions
            SET is_revoked = 1, revoked_at = ?, updated_at = ?, updated_by = ?
            WHERE id = ?
            """,
            (now, now, user_id, session_id),
        )

    async def list_active_sessions(self, user_id: int) -> list:
        return await fetch_all(
            self.db,
            """
            SELECT * FROM user_sessions
            WHERE user_id = ? AND is_revoked = 0 AND expires_at > ?
            ORDER BY created_at DESC
            """,
            (user_id, utc_now()),
        )

    async def revoke_refresh_token(self, refresh_token: str) -> None:
        token_hash = self._hash_token(refresh_token)
        now = utc_now()
        await execute(
            self.db,
            """
            UPDATE user_sessions
            SET is_revoked = 1,
                revoked_at = ?,
                updated_at = ?,
                updated_by = user_id
            WHERE refresh_token_hash = ? AND is_revoked = 0
            """,
            (now, now, token_hash),
        )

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

    async def invalidate_unused_reset_tokens(self, user_id: int):
        await execute(
            self.db,
            """
            UPDATE password_reset_tokens
            SET is_used = 1
            WHERE user_id = ? AND is_used = 0 AND expires_at > ?
            """,
            (user_id, utc_now()),
        )

    @staticmethod
    def decode_token(token: str, secret: str):
        try:
            payload = jwt_decode(token, secret, algorithms=[settings.algorithm])
            return payload["sub"]
        except InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid or expired Token")

    async def get_password_reset_token(self, reset_token: str):
        user_id = self.verify_temp_token(reset_token)
        token_hash = self._hash_token(reset_token)
        password_reset_token = await fetch_one(
            self.db,
            """
            SELECT * FROM password_reset_tokens
            WHERE reset_token = ?
              AND user_id = ?
              AND is_used = 0
              AND expires_at > ?
            """,
            (token_hash, int(user_id), utc_now()),
        )
        if password_reset_token is None:
            raise HTTPException(
                status_code=400, detail="Invalid or expired reset token"
            )
        return password_reset_token

    async def mark_reset_token_used(self, password_reset_token) -> None:
        await execute(
            self.db,
            "UPDATE password_reset_tokens SET is_used = 1 WHERE id = ?",
            (password_reset_token.id,),
        )

    async def create_reset_token(self, user_id: int):
        await self.invalidate_unused_reset_tokens(user_id)
        expires_at = utc_now() + timedelta(minutes=settings.reset_token_expire_minutes)
        token = self.create_jwt_token(
            data={"sub": str(user_id)},
            secret=settings.temp_secret,
            expires_delta=timedelta(minutes=settings.reset_token_expire_minutes),
        )
        await execute(
            self.db,
            """
            INSERT INTO password_reset_tokens (
                user_id, reset_token, expires_at, is_used, created_at, created_by
            ) VALUES (?, ?, ?, 0, ?, ?)
            """,
            (user_id, self._hash_token(token), expires_at, utc_now(), user_id),
        )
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

    async def issue_token_pair(
        self, user_id: int, user_role: str = DEFAULT_USER_ROLE
    ) -> dict:
        access_token = self.create_access_token(user_id, user_role)
        refresh_token = self.create_refresh_token(user_id, user_role)
        await self.store_refresh_session(user_id, refresh_token)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    async def rotate_refresh_token(
        self, refresh_token: str, user_id: int, user_role: str
    ):
        access_token = self.create_access_token(user_id, user_role)
        new_refresh = self.create_refresh_token(user_id, user_role)
        now = utc_now()
        expires_at = now + timedelta(days=settings.refresh_token_expire_days)
        await execute_batch(
            self.db,
            [
                (
                    """
                    UPDATE user_sessions
                    SET is_revoked = 1, revoked_at = ?, updated_at = ?, updated_by = ?
                    WHERE refresh_token_hash = ? AND is_revoked = 0
                    """,
                    (now, now, user_id, self._hash_token(refresh_token)),
                ),
                (
                    """
                    INSERT INTO user_sessions (
                        user_id, refresh_token_hash, expires_at, is_revoked,
                        created_at, created_by, updated_at, updated_by
                    ) VALUES (?, ?, ?, 0, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        self._hash_token(new_refresh),
                        expires_at,
                        now,
                        user_id,
                        now,
                        user_id,
                    ),
                ),
            ],
        )
        return {
            "access_token": access_token,
            "refresh_token": new_refresh,
            "token_type": "bearer",
        }

    @staticmethod
    def create_jwt_token(data: dict, secret: str, expires_delta: timedelta):
        to_encode = data.copy()
        issued_at = utc_now()
        expire = issued_at + expires_delta
        to_encode.update(
            {"exp": expire, "iat": issued_at, "jti": secrets.token_hex(16)}
        )
        return jwt_encode(to_encode, secret, algorithm=settings.algorithm)

    def create_temp_token(self, user_id: int, user_role: str):
        return self.create_jwt_token(
            data={"sub": str(user_id), "role": user_role},
            secret=settings.temp_secret,
            expires_delta=timedelta(minutes=settings.reset_token_expire_minutes),
        )


async def get_token_service(db=Depends(get_db)) -> TokenService:
    return TokenService(db)
