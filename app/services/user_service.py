from fastapi import HTTPException, Depends
from app.database.db import Database
from app.schemas.users import UserCreate
from app.dependencies import get_db

class UserService:
    def __init__(self, db: Database):
        self.db = db

    async def create_user(self, email: str, password: str) -> dict:
        query = """
            INSERT INTO users (email, hashed_password)
            VALUES (?, ?)
            RETURNING id, email, is_email_verified, is_admin
        """
        params = [
            email,
            password,
        ]
        
        result = await self.db.execute(query, params)
        if result and len(result) > 0:
            return result[0]
        else:
            raise HTTPException(status_code=500, detail="Failed to create user")

    async def mark_email_as_verified(self, user_id: int):
        query = "UPDATE users SET is_email_verified = ? WHERE id = ?"
        await self.db.execute(query, [True, user_id])

    async def get_user_by_email(self, email: str) -> dict:
        query = "SELECT * FROM users WHERE email = ?"
        results = await self.db.execute(query, [email.lower()])
        return results[0] if results else None


def get_user_service(db: Database = Depends(get_db)) -> UserService:
    return UserService(db)