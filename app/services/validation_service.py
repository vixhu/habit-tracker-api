import re
from fastapi import HTTPException, Depends
from app.database.db import Database
from app.dependencies import get_db

USERNAME_REGEX = re.compile(r"^[a-z0-9_-]+$")
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

class ValidationService:
    def __init__(self, db: Database):
        self.db = db

    def is_valid_email_format(self, email: str) -> bool:
        if not email or len(email) > 254:
            return False
        return bool(EMAIL_REGEX.match(email.strip().lower()))

    def validate_username_format(self, username: str) -> tuple[bool, str | None]:
        clean_username = username.strip().lower() if username else ""
        if not clean_username or len(clean_username) < 3:
            return False, "Username must be at least 3 characters long"
        if len(clean_username) > 30:
            return False, "Username must not exceed 30 characters"
        if not USERNAME_REGEX.match(clean_username):
            return False, "Username can only contain lowercase letters, numbers, underscores, and hyphens"
        return True, None

    async def check_if_email_exists(self, email: str):
        email = email.strip().lower()
        if not self.is_valid_email_format(email):
            raise HTTPException(status_code=400, detail="Invalid email format")
        if not await self.is_email_available(email):
            raise HTTPException(status_code=400, detail="Email already registered")
            
    async def is_email_available(self, email: str) -> bool:
        email = email.strip().lower()
        if not self.is_valid_email_format(email):
            return False
        query = "SELECT id FROM users WHERE LOWER(email) = ?"
        result = await self.db.execute(query, [email])
        return not (result and len(result) > 0)

    async def check_if_username_exists(self, username: str):
        username = username.strip().lower()
        is_valid, err_msg = self.validate_username_format(username)
        if not is_valid:
            raise HTTPException(status_code=400, detail=err_msg)
        if not await self.is_username_available(username):
            raise HTTPException(status_code=400, detail="Username already taken")
            
    async def is_username_available(self, username: str) -> bool:
        username = username.strip().lower()
        is_valid, _ = self.validate_username_format(username)
        if not is_valid:
            return False
        query = "SELECT id FROM users WHERE LOWER(username) = ?"
        result = await self.db.execute(query, [username])
        return not (result and len(result) > 0)

def get_validation_service(db: Database = Depends(get_db)) -> ValidationService:
    return ValidationService(db)
