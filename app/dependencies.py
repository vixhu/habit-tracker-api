from fastapi import Request, Depends
from fastapi.security import OAuth2PasswordBearer
from app.database.db import Database

def get_db(request: Request) -> Database:
    return Database()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme)) -> int:
    from app.services.token_service import TokenService
    return TokenService.verify_access_token(token)
