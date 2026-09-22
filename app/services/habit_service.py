from fastapi import Depends, HTTPException

from app.database import Database, get_db
from app.schemas.habit_completions import HabitCompletionCreate
from app.schemas.habits import HabitCreate, HabitUpdate
from app.services.user_service import UserService, get_user_service
from app.utils.pagination import page_meta, page_window


BOOL_FIELDS = ("is_active", "is_archived", "reminder_enabled")


def normalize_habit(row):
    if not row:
        return row
    for key in BOOL_FIELDS:
        if key in row:
            row[key] = str(row[key]).lower() in ["true", "1"]
    return row


class HabitService:
    def __init__(self, db, user_service: UserService):
        self.db = db
        self.user_service = user_service

    async def get_all_habits(self, token: str, page: int | None = None, limit: int | None = None):
        user = await self.user_service.get_user_from_token(token)
        window = page_window(page, limit)
        where = "WHERE user_id = ? AND is_active = ? AND is_archived = ?"
        params = [user["id"], True, False]

        if window is None:
            results = await self.db.execute(
                f"SELECT * FROM habits {where} ORDER BY sort_order ASC, created_at DESC",
                params,
            )
            return [normalize_habit(row) for row in results]

        page, limit, offset = window
        count_rows = await self.db.execute(f"SELECT COUNT(*) AS total FROM habits {where}", params)
        total = count_rows[0]["total"] if count_rows else 0
        results = await self.db.execute(
            f"SELECT * FROM habits {where} ORDER BY sort_order ASC, created_at DESC LIMIT ? OFFSET ?",
            params + [limit, offset],
        )
        return {
            "data": [normalize_habit(row) for row in results],
            **page_meta(page, limit, total),
        }

    async def get_habit_by_id(self, habit_id: int, token: str):
        user = await self.user_service.get_user_from_token(token)
        habit = await self._get_habit_row(habit_id, user["id"])
        if not habit:
            raise HTTPException(status_code=404, detail="Habit not found")
        return normalize_habit(habit)

    async def create_habit(self, habit_data: HabitCreate, token: str):
        user = await self.user_service.get_user_from_token(token)
        results = await self.db.execute(
            """
            INSERT INTO habits (
                user_id, name, description, frequency_type, frequency_value, frequency_days, time_slot,
                target_count, quantity_target, quantity_unit, journal_prompt, sort_order, routine_id,
                start_date, end_date, reminder_enabled, reminder_time, icon, color, is_active, is_archived,
                created_by, updated_by
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            RETURNING id
            """,
            [
                user["id"],
                habit_data.name,
                habit_data.description,
                habit_data.frequency_type,
                habit_data.frequency_value,
                habit_data.frequency_days,
                habit_data.time_slot,
                habit_data.target_count,
                habit_data.quantity_target,
                habit_data.quantity_unit,
                habit_data.journal_prompt,
                habit_data.sort_order,
                habit_data.routine_id,
                habit_data.start_date,
                habit_data.end_date,
                habit_data.reminder_enabled,
                habit_data.reminder_time,
                habit_data.icon,
                habit_data.color,
                True,
                False,
                user["id"],
                user["id"],
            ],
        )
        if not results:
            raise HTTPException(status_code=500, detail="Failed to create habit")

        return {
            "message": "Habit created successfully",
            "id": results[0]["id"],
        }

    async def update_habit(self, habit_id: int, habit_data: HabitUpdate, token: str):
        user = await self.user_service.get_user_from_token(token)
        habit = await self._get_habit_row(habit_id, user["id"])
        if not habit:
            raise HTTPException(status_code=404, detail="Habit not found")

        update_data = habit_data.model_dump(exclude_unset=True)
        if not update_data:
            return {"message": "Habit updated successfully"}

        update_data["updated_by"] = user["id"]
        set_clause = ", ".join(f"{column} = ?" for column in update_data)
        await self.db.execute(
            f"UPDATE habits SET {set_clause} WHERE id = ? AND user_id = ?",
            list(update_data.values()) + [habit_id, user["id"]],
        )
        return {"message": "Habit updated successfully"}

    async def delete_habit(self, habit_id: int, token: str):
        user = await self.user_service.get_user_from_token(token)
        habit = await self._get_habit_row(habit_id, user["id"])
        if not habit:
            raise HTTPException(status_code=404, detail="Habit not found")

        await self.db.execute(
            "UPDATE habits SET is_archived = ?, is_active = ?, updated_by = ? WHERE id = ? AND user_id = ?",
            [True, False, user["id"], habit_id, user["id"]],
        )
        return {"message": "Habit deleted successfully"}

    async def log_habit_action(self, habit_id: int, log_data: HabitCompletionCreate, token: str):
        user = await self.user_service.get_user_from_token(token)
        habit = await self._get_habit_row(habit_id, user["id"])
        if not habit:
            raise HTTPException(status_code=404, detail="Habit not found")

        existing = await self.db.execute(
            "SELECT id FROM habit_completions WHERE habit_id = ? AND user_id = ? AND completion_date = ?",
            [habit_id, user["id"], log_data.completion_date],
        )
        if existing:
            results = await self.db.execute(
                """
                UPDATE habit_completions
                SET status = ?, quantity_logged = ?, journal_entry = ?, updated_by = ?
                WHERE id = ?
                RETURNING id
                """,
                [
                    log_data.status,
                    log_data.quantity_logged,
                    log_data.journal_entry,
                    user["id"],
                    existing[0]["id"],
                ],
            )
        else:
            results = await self.db.execute(
                """
                INSERT INTO habit_completions (
                    habit_id, user_id, completion_date, status, quantity_logged, journal_entry, created_by, updated_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id
                """,
                [
                    habit_id,
                    user["id"],
                    log_data.completion_date,
                    log_data.status,
                    log_data.quantity_logged,
                    log_data.journal_entry,
                    user["id"],
                    user["id"],
                ],
            )

        if not results:
            raise HTTPException(status_code=500, detail="Failed to log habit")

        return {
            "message": "Habit logged successfully",
            "id": results[0]["id"],
        }

    async def get_recent_completions(self, user_id: int, days: int = 14):
        return await self.db.execute(
            "SELECT * FROM habit_completions WHERE user_id = ? AND completion_date >= date('now', ?) ORDER BY completion_date DESC",
            [user_id, f"-{days} days"],
        )

    async def _get_habit_row(self, habit_id: int, user_id: int):
        results = await self.db.execute(
            "SELECT * FROM habits WHERE id = ? AND user_id = ?",
            [habit_id, user_id],
        )
        return results[0] if results else None


def get_habit_service(
    db: Database = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> HabitService:
    return HabitService(db, user_service)
