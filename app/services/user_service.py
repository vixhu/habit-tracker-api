from fastapi import Depends, HTTPException

from app.database import Database, get_db
from app.schemas.users import UserCreate
from app.services.token_service import TokenService, get_token_service


class UserService:
    def __init__(self, db, token_service: TokenService):
        self.db = db
        self.token_service = token_service

    async def find_user_by_email(self, email: str):
        results = await self.db.execute(
            "SELECT * FROM users WHERE email = ?",
            [email.strip().lower()],
        )
        return results[0] if results else None

    async def get_user_by_email(self, email: str):
        user = await self.find_user_by_email(email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user

    async def get_user_by_id(self, user_id: int):
        results = await self.db.execute("SELECT * FROM users WHERE id = ?", [user_id])
        return results[0] if results else None

    async def check_if_email_exists(self, email: str):
        user = await self.find_user_by_email(email)
        if user:
            raise HTTPException(status_code=400, detail="Email already registered")

    async def create_user(self, user_create: UserCreate):
        result = await self.db.execute(
            """
            INSERT INTO users (email, hashed_password)
            VALUES (?, ?)
            RETURNING id, email, is_email_verified, is_admin
            """,
            [user_create.email, user_create.password],
        )
        if not result:
            raise HTTPException(status_code=500, detail="Failed to create user")
        return result[0]

    async def mark_email_as_verified(self, user_id: int):
        await self.db.execute(
            "UPDATE users SET is_email_verified = ? WHERE id = ?",
            [True, user_id],
        )

    async def update_password(self, user_id: int, hashed_password: str):
        await self.db.execute(
            "UPDATE users SET hashed_password = ? WHERE id = ?",
            [hashed_password, user_id],
        )

    async def get_user_from_token(self, token):
        user_id = self.token_service.verify_access_token(token)
        try:
            user_id = int(user_id)
        except Exception:
            pass

        user = await self.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user


def get_user_service(
    db: Database = Depends(get_db),
    token_service: TokenService = Depends(get_token_service),
) -> UserService:
    return UserService(db, token_service)
