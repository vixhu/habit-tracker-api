from fastapi import HTTPException, Depends
from app.database.d1 import D1Database
from app.dependencies import get_db

class ValidationService:
    def __init__(self, db: D1Database):
        self.db = db

    async def check_if_email_exists(self, email: str):
        query = "SELECT id FROM users WHERE email = ?"
        result = await self.db.execute(query, [email])
        if result.get("result") and len(result["result"][0].get("results", [])) > 0:
            raise HTTPException(status_code=400, detail="Email already registered")

    async def check_if_username_exists(self, username: str):
        query = "SELECT id FROM users WHERE username = ?"
        result = await self.db.execute(query, [username])
        if result.get("result") and len(result["result"][0].get("results", [])) > 0:
            raise HTTPException(status_code=400, detail="Username already taken")

def get_validation_service(db: D1Database = Depends(get_db)) -> ValidationService:
    return ValidationService(db)
