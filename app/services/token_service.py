from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import ExpiredSignatureError, InvalidTokenError, decode as jwt_decode, encode as jwt_encode

from app.config import settings


oauth2_scheme = HTTPBearer(auto_error=True)


def get_bearer_token(credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme)) -> str:
    return credentials.credentials


class TokenService:
    @staticmethod
    def verify_access_token(token: str):
        try:
            payload = jwt_decode(token, settings.access_secret, algorithms=[settings.algorithm])
            return payload["sub"]
        except ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid Token")

    @staticmethod
    def verify_temp_token(token: str):
        try:
            payload = jwt_decode(token, settings.temp_secret, algorithms=[settings.algorithm])
            return payload["sub"]
        except ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid Token")

    def create_access_token(self, user_id: int):
        return self.create_jwt_token(
            data={"sub": str(user_id)},
            secret=settings.access_secret,
            expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        )

    def create_temp_token(self, user_id: int):
        return self.create_jwt_token(
            data={"sub": str(user_id)},
            secret=settings.temp_secret,
            expires_delta=timedelta(minutes=settings.reset_token_expire_minutes),
        )

    def create_refresh_token(self, user_id: int):
        return self.create_jwt_token(
            data={"sub": str(user_id), "type": "refresh"},
            secret=settings.refresh_secret,
            expires_delta=timedelta(days=settings.refresh_token_expire_days),
        )

    @staticmethod
    def verify_refresh_token(token: str):
        try:
            payload = jwt_decode(token, settings.refresh_secret, algorithms=[settings.algorithm])
        except ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid Token")
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid Token")
        return payload["sub"]

    @staticmethod
    def create_jwt_token(data: dict, secret: str, expires_delta: timedelta):
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + expires_delta
        to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
        return jwt_encode(to_encode, secret, algorithm=settings.algorithm)


def get_token_service() -> TokenService:
    return TokenService()
