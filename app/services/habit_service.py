from fastapi import Depends, HTTPException
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import json

from app.database.db import Database
from app.dependencies import get_db
from app.schemas.habits import HabitCreate, HabitUpdate
from app.schemas.habit_completions import HabitCompletionCreate

class HabitService:
    def __init__(self, db: Database):
        self.db = db

    async def get_user_habits(self, user_id: int) -> List[Dict[str, Any]]:
        query = "SELECT * FROM habits WHERE user_id = ? AND is_active = ? AND is_archived = ? ORDER BY sort_order ASC, created_at DESC"
        results = await self.db.execute(query, [user_id, True, False])
        for r in results:
            for k in ["is_active", "is_archived", "reminder_enabled"]:
                if k in r:
                    r[k] = str(r[k]).lower() in ["true", "1"]
        return results

    async def get_habit(self, habit_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        query = "SELECT * FROM habits WHERE id = ? AND user_id = ?"
        results = await self.db.execute(query, [habit_id, user_id])
        if not results: return None
        r = results[0]
        for k in ["is_active", "is_archived", "reminder_enabled"]:
            if k in r: r[k] = str(r[k]).lower() in ["true", "1"]
        return r

    async def create_habit(self, user_id: int, habit_data: HabitCreate) -> Dict[str, Any]:
        query = """
            INSERT INTO habits (
                user_id, name, description, frequency_type, frequency_value, frequency_days, time_slot,
                target_count, quantity_target, quantity_unit, journal_prompt, sort_order, routine_id,
                start_date, end_date, reminder_enabled, reminder_time, icon, color, is_active, is_archived, 
                created_by, updated_by
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            RETURNING *
        """
        params = [
            user_id, habit_data.name, habit_data.description, habit_data.frequency_type, habit_data.frequency_value, habit_data.frequency_days, habit_data.time_slot,
            habit_data.target_count, habit_data.quantity_target, habit_data.quantity_unit, habit_data.journal_prompt, habit_data.sort_order, habit_data.routine_id,
            habit_data.start_date, habit_data.end_date, habit_data.reminder_enabled, habit_data.reminder_time, habit_data.icon, habit_data.color, True, False, user_id, user_id
        ]
        results = await self.db.execute(query, params)
        if not results: raise HTTPException(status_code=500, detail="Failed to create habit")
        r = results[0]
        for k in ["is_active", "is_archived", "reminder_enabled"]:
            if k in r: r[k] = str(r[k]).lower() in ["true", "1"]
        return r

    async def update_habit(self, habit_id: int, user_id: int, habit_data: HabitUpdate) -> Dict[str, Any]:
        habit = await self.get_habit(habit_id, user_id)
        if not habit: raise HTTPException(status_code=404, detail="Habit not found")
        update_data = habit_data.model_dump(exclude_unset=True)
        if not update_data: return habit
        update_data["updated_by"] = user_id
        set_clause = ", ".join([f"{k} = ?" for k in update_data.keys()])
        query = f"UPDATE habits SET {set_clause} WHERE id = ? AND user_id = ? RETURNING *"
        params = list(update_data.values()) + [habit_id, user_id]
        results = await self.db.execute(query, params)
        r = results[0]
        for k in ["is_active", "is_archived", "reminder_enabled"]:
            if k in r: r[k] = str(r[k]).lower() in ["true", "1"]
        return r

    async def delete_habit(self, habit_id: int, user_id: int) -> bool:
        query = "UPDATE habits SET is_archived = ?, is_active = ?, updated_by = ? WHERE id = ? AND user_id = ?"
        await self.db.execute(query, [True, False, user_id, habit_id, user_id])
        return True

    async def log_habit_action(self, habit_id: int, user_id: int, log_data: HabitCompletionCreate) -> Dict[str, Any]:
        habit = await self.get_habit(habit_id, user_id)
        if not habit: raise HTTPException(status_code=404, detail="Habit not found")
        
        check_query = "SELECT * FROM habit_completions WHERE habit_id = ? AND user_id = ? AND completion_date = ?"
        existing = await self.db.execute(check_query, [habit_id, user_id, log_data.completion_date])
        
        if existing:
            update_q = "UPDATE habit_completions SET status = ?, quantity_logged = ?, journal_entry = ?, updated_by = ? WHERE id = ? RETURNING *"
            res = await self.db.execute(update_q, [log_data.status, log_data.quantity_logged, log_data.journal_entry, user_id, existing[0]["id"]])
            return res[0]
        else:
            ins_q = """
                INSERT INTO habit_completions (habit_id, user_id, completion_date, status, quantity_logged, journal_entry, created_by, updated_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?) RETURNING *
            """
            res = await self.db.execute(ins_q, [habit_id, user_id, log_data.completion_date, log_data.status, log_data.quantity_logged, log_data.journal_entry, user_id, user_id])
            return res[0]

    async def get_recent_completions(self, user_id: int, days: int = 14) -> List[Dict[str, Any]]:
        query = "SELECT * FROM habit_completions WHERE user_id = ? AND completion_date >= date('now', ?) ORDER BY completion_date DESC"
        results = await self.db.execute(query, [user_id, f"-{days} days"])
        return results

def get_habit_service(db: Database = Depends(get_db)) -> HabitService:
    return HabitService(db)
