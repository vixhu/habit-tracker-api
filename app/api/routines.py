
from fastapi import APIRouter, Depends
from typing import List
from app.dependencies import get_current_user
from app.database.db import Database
from app.dependencies import get_db
from app.schemas.routines import RoutineCreate, RoutineOut

router = APIRouter(prefix="/routines", tags=["Routines API"])

@router.get("/")
async def list_routines(user_id: int = Depends(get_current_user), db: Database = Depends(get_db)):
    results = await db.execute("SELECT * FROM routines WHERE user_id = ?", [user_id])
    return results

@router.post("/")
async def create_routine(routine_in: RoutineCreate, user_id: int = Depends(get_current_user), db: Database = Depends(get_db)):
    query = "INSERT INTO routines (user_id, name, habit_ids) VALUES (?, ?, ?) RETURNING *"
    results = await db.execute(query, [user_id, routine_in.name, routine_in.habit_ids])
    return results[0]

