
from fastapi import APIRouter, Depends
from app.dependencies import get_current_user
from app.database.db import Database
from app.dependencies import get_db
from app.schemas.mood_logs import MoodLogCreate

router = APIRouter(prefix="/mood", tags=["Mood API"])

@router.post("/")
async def log_mood(mood_in: MoodLogCreate, user_id: int = Depends(get_current_user), db: Database = Depends(get_db)):
    existing = await db.execute("SELECT id FROM mood_logs WHERE user_id = ? AND log_date = ?", [user_id, mood_in.log_date])
    if existing:
        res = await db.execute("UPDATE mood_logs SET mood = ?, energy = ? WHERE id = ? RETURNING *", [mood_in.mood, mood_in.energy, existing[0]["id"]])
        return res[0]
    else:
        res = await db.execute("INSERT INTO mood_logs (user_id, log_date, mood, energy) VALUES (?, ?, ?, ?) RETURNING *", [user_id, mood_in.log_date, mood_in.mood, mood_in.energy])
        return res[0]

