from fastapi import Depends, HTTPException
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import json

from app.database.db import Database
from app.dependencies import get_db
from app.schemas.habits import HabitCreate, HabitUpdate

class HabitService:
    def __init__(self, db: Database):
        self.db = db

    async def get_user_habits(self, user_id: int) -> List[Dict[str, Any]]:
        query = """
            SELECT * FROM habits
            WHERE user_id = ? AND is_active = ? AND is_archived = ?
            ORDER BY created_at DESC
        """
        # True is stored as 1, False as 0 in D1
        results = await self.db.execute(query, [user_id, True, False])
        
        # Convert boolean fields if needed since D1 returns string "true"/"false" or 1/0
        for r in results:
            for k in ["is_active", "is_archived", "reminder_enabled"]:
                if k in r:
                    r[k] = str(r[k]).lower() in ["true", "1"]
        return results

    async def get_habit(self, habit_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        query = "SELECT * FROM habits WHERE id = ? AND user_id = ?"
        results = await self.db.execute(query, [habit_id, user_id])
        if not results:
            return None
            
        r = results[0]
        for k in ["is_active", "is_archived", "reminder_enabled"]:
            if k in r:
                r[k] = str(r[k]).lower() in ["true", "1"]
        return r

    async def create_habit(self, user_id: int, habit_data: HabitCreate) -> Dict[str, Any]:
        query = """
            INSERT INTO habits (
                user_id, name, description, frequency_type, frequency_value, 
                target_count, start_date, end_date, reminder_enabled, 
                reminder_time, icon, color, is_active, is_archived, 
                created_by, updated_by
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            RETURNING *
        """
        params = [
            user_id,
            habit_data.name,
            habit_data.description,
            habit_data.frequency_type,
            habit_data.frequency_value,
            habit_data.target_count,
            habit_data.start_date,
            habit_data.end_date,
            habit_data.reminder_enabled,
            habit_data.reminder_time,
            habit_data.icon,
            habit_data.color,
            True,
            False,
            user_id,
            user_id
        ]
        results = await self.db.execute(query, params)
        if not results:
            raise HTTPException(status_code=500, detail="Failed to create habit")
            
        r = results[0]
        for k in ["is_active", "is_archived", "reminder_enabled"]:
            if k in r:
                r[k] = str(r[k]).lower() in ["true", "1"]
        return r

    async def update_habit(self, habit_id: int, user_id: int, habit_data: HabitUpdate) -> Dict[str, Any]:
        habit = await self.get_habit(habit_id, user_id)
        if not habit:
            raise HTTPException(status_code=404, detail="Habit not found")

        update_data = habit_data.model_dump(exclude_unset=True)
        if not update_data:
            return habit

        update_data["updated_by"] = user_id
        
        set_clause = ", ".join([f"{k} = ?" for k in update_data.keys()])
        query = f"UPDATE habits SET {set_clause} WHERE id = ? AND user_id = ? RETURNING *"
        
        params = list(update_data.values()) + [habit_id, user_id]
        results = await self.db.execute(query, params)
        
        r = results[0]
        for k in ["is_active", "is_archived", "reminder_enabled"]:
            if k in r:
                r[k] = str(r[k]).lower() in ["true", "1"]
        return r

    async def delete_habit(self, habit_id: int, user_id: int) -> bool:
        # Soft delete
        query = "UPDATE habits SET is_archived = ?, is_active = ?, updated_by = ? WHERE id = ? AND user_id = ?"
        params = [True, False, user_id, habit_id, user_id]
        await self.db.execute(query, params)
        return True

    # Completions
    async def toggle_habit_completion(self, habit_id: int, user_id: int, completion_date: str) -> bool:
        # Verify habit exists and belongs to user
        habit = await self.get_habit(habit_id, user_id)
        if not habit:
            raise HTTPException(status_code=404, detail="Habit not found")

        # Check if already completed
        check_query = "SELECT id FROM habit_completions WHERE habit_id = ? AND user_id = ? AND completion_date = ?"
        existing = await self.db.execute(check_query, [habit_id, user_id, completion_date])
        
        if existing:
            # Delete it (toggle off)
            del_query = "DELETE FROM habit_completions WHERE id = ?"
            await self.db.execute(del_query, [existing[0]["id"]])
            return False
        else:
            # Create it (toggle on)
            ins_query = """
                INSERT INTO habit_completions (habit_id, user_id, completion_date, created_by, updated_by)
                VALUES (?, ?, ?, ?, ?)
            """
            await self.db.execute(ins_query, [habit_id, user_id, completion_date, user_id, user_id])
            return True

    async def get_recent_completions(self, user_id: int, days: int = 14) -> List[Dict[str, Any]]:
        query = """
            SELECT * FROM habit_completions
            WHERE user_id = ? AND completion_date >= date('now', ?)
            ORDER BY completion_date DESC
        """
        results = await self.db.execute(query, [user_id, f'-{days} days'])
        return results

def get_habit_service(db: Database = Depends(get_db)) -> HabitService:
    return HabitService(db)
