from fastapi import Depends, HTTPException

from app.database import Database, get_db
from app.schemas.mood_logs import MoodLogCreate
from app.services.user_service import UserService, get_user_service


class MoodService:
    def __init__(self, db, user_service: UserService):
        self.db = db
        self.user_service = user_service

    async def log_mood(self, mood_data: MoodLogCreate, token: str):
        user = await self.user_service.get_user_from_token(token)
        existing = await self.db.execute(
            "SELECT id FROM mood_logs WHERE user_id = ? AND log_date = ?",
            [user["id"], mood_data.log_date],
        )
        if existing:
            results = await self.db.execute(
                "UPDATE mood_logs SET mood = ?, energy = ? WHERE id = ? RETURNING id",
                [mood_data.mood, mood_data.energy, existing[0]["id"]],
            )
        else:
            results = await self.db.execute(
                """
                INSERT INTO mood_logs (user_id, log_date, mood, energy)
                VALUES (?, ?, ?, ?)
                RETURNING id
                """,
                [user["id"], mood_data.log_date, mood_data.mood, mood_data.energy],
            )

        if not results:
            raise HTTPException(status_code=500, detail="Failed to log mood")

        return {
            "message": "Mood logged successfully",
            "id": results[0]["id"],
        }


def get_mood_service(
    db: Database = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> MoodService:
    return MoodService(db, user_service)
