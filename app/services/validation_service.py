from fastapi import HTTPException, Depends
from app.database.db import Database
from app.dependencies import get_db

class ValidationService:
    def __init__(self, db: Database):
        self.db = db

    async def check_if_email_exists(self, email: str):
        query = "SELECT id FROM users WHERE email = ?"
        result = await self.db.execute(query, [email])
        if result and len(result) > 0:
            raise HTTPException(status_code=400, detail="Email already registered")

    async def check_if_username_exists(self, username: str):
        if not await self.is_username_available(username):
            raise HTTPException(status_code=400, detail="Username already taken")
            
    async def is_username_available(self, username: str) -> bool:
        query = "SELECT id FROM users WHERE username = ?"
        result = await self.db.execute(query, [username])
        return not (result and len(result) > 0)

def get_validation_service(db: Database = Depends(get_db)) -> ValidationService:
    return ValidationService(db)
