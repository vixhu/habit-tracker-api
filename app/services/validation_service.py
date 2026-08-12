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
        query = "SELECT id FROM users WHERE username = ?"
        result = await self.db.execute(query, [username])
        if result and len(result) > 0:
            raise HTTPException(status_code=400, detail="Username already taken")

def get_validation_service(db: Database = Depends(get_db)) -> ValidationService:
    return ValidationService(db)
