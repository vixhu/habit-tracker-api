import jwt
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from app.config import settings

class TokenService:
    @staticmethod
    def create_temp_token(user_id: int) -> str:
        payload = {
            "sub": str(user_id),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.RESET_TOKEN_EXPIRE_MINUTES),
            "iat": datetime.now(timezone.utc)
        }
        return jwt.encode(payload, settings.TEMP_SECRET, algorithm=settings.ALGORITHM)

    @staticmethod
    def verify_temp_token(token: str) -> int:
        try:
            payload = jwt.decode(token, settings.TEMP_SECRET, algorithms=[settings.ALGORITHM])
            return int(payload["sub"])
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=400, detail="Token has expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=400, detail="Invalid token")

    @staticmethod
    def create_access_token(user_id: int) -> str:
        payload = {
            "sub": str(user_id),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
            "iat": datetime.now(timezone.utc)
        }
        return jwt.encode(payload, settings.ACCESS_SECRET, algorithm=settings.ALGORITHM)

    @staticmethod
    def verify_access_token(token: str) -> int:
        try:
            payload = jwt.decode(token, settings.ACCESS_SECRET, algorithms=[settings.ALGORITHM])
            return int(payload["sub"])
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")

def get_token_service() -> TokenService:
    return TokenService()
