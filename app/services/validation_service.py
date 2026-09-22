import re

from fastapi import Depends, HTTPException

from app.database import Database, get_db


USERNAME_REGEX = re.compile(r"^[a-z0-9_-]+$")
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


class ValidationService:
    def __init__(self, db):
        self.db = db

    def check_email_validity(self, email: str) -> str:
        cleaned = email.strip().lower() if email else ""
        if not cleaned or len(cleaned) > 254 or not EMAIL_REGEX.match(cleaned):
            raise HTTPException(status_code=400, detail="Invalid email format")
        return cleaned

    def validate_username_format(self, username: str) -> tuple[bool, str | None]:
        clean_username = username.strip().lower() if username else ""
        if not clean_username or len(clean_username) < 3:
            return False, "Username must be at least 3 characters long"
        if len(clean_username) > 30:
            return False, "Username must not exceed 30 characters"
        if not USERNAME_REGEX.match(clean_username):
            return False, "Username can only contain lowercase letters, numbers, underscores, and hyphens"
        return True, None

    async def check_username(self, username: str):
        is_valid, err_msg = self.validate_username_format(username)
        if not is_valid:
            return {"available": False, "message": err_msg}

        available = await self.is_username_available(username)
        if not available:
            return {"available": False, "message": "Username is already taken"}
        return {"available": True, "message": "Username is available"}

    async def check_email(self, email: str):
        cleaned = email.strip().lower() if email else ""
        if not cleaned or len(cleaned) > 254 or not EMAIL_REGEX.match(cleaned):
            return {"available": False, "message": "Invalid email format"}

        available = await self.is_email_available(cleaned)
        if not available:
            return {"available": False, "message": "Email is already registered"}
        return {"available": True, "message": "Email is available"}

    async def is_email_available(self, email: str) -> bool:
        email = email.strip().lower()
        result = await self.db.execute("SELECT id FROM users WHERE LOWER(email) = ?", [email])
        return not result

    async def is_username_available(self, username: str) -> bool:
        username = username.strip().lower()
        is_valid, _ = self.validate_username_format(username)
        if not is_valid:
            return False
        result = await self.db.execute("SELECT id FROM users WHERE LOWER(username) = ?", [username])
        return not result


def get_validation_service(db: Database = Depends(get_db)) -> ValidationService:
    return ValidationService(db)
