from fastapi import HTTPException, Depends
from app.database.d1 import D1Database
from app.schemas.users import UserCreate
from app.dependencies import get_db

class UserService:
    def __init__(self, db: D1Database):
        self.db = db

    async def create_user(self, user_data: UserCreate) -> dict:
        query = """
            INSERT INTO users (username, email, hashed_password)
            VALUES (?, ?, ?)
            RETURNING id, username, email, is_email_verified, is_admin
        """
        params = [
            user_data.username,
            user_data.email,
            user_data.password,
        ]
        
        result = await self.db.execute(query, params)
        if result.get("result") and len(result["result"][0].get("results", [])) > 0:
            return result["result"][0]["results"][0]
        else:
            raise HTTPException(status_code=500, detail="Failed to create user")


def get_user_service(db: D1Database = Depends(get_db)) -> UserService:
    return UserService(db)
