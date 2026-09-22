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

    async def list_moods(self, token: str, from_date: str | None = None, to_date: str | None = None):
        user = await self.user_service.get_user_from_token(token)
        sql = "SELECT * FROM mood_logs WHERE user_id = ?"
        params: list = [user["id"]]
        if from_date:
            sql += " AND log_date >= ?"
            params.append(from_date)
        if to_date:
            sql += " AND log_date <= ?"
            params.append(to_date)
        sql += " ORDER BY log_date ASC"
        return await self.db.execute(sql, params)

    async def get_mood(self, token: str, log_date: str):
        user = await self.user_service.get_user_from_token(token)
        rows = await self.db.execute(
            "SELECT * FROM mood_logs WHERE user_id = ? AND log_date = ?",
            [user["id"], log_date],
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Mood log not found")
        return rows[0]


def get_mood_service(
    db: Database = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> MoodService:
    return MoodService(db, user_service)
