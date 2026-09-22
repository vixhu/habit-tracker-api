from datetime import date, timedelta

from fastapi import Depends, HTTPException

from app.database import Database, get_db
from app.schemas.habit_completions import HabitCompletionCreate
from app.schemas.habits import HabitCreate, HabitUpdate
from app.services.schedule import (
    counts_as_done,
    index_completions,
    is_due_on,
    progress_for,
)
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

    async def get_all_habits(
        self,
        token: str,
        page: int | None = None,
        limit: int | None = None,
        include_archived: bool = False,
    ):
        user = await self.user_service.get_user_from_token(token)
        window = page_window(page, limit)
        if include_archived:
            where = "WHERE user_id = ?"
            params = [user["id"]]
        else:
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
                habit_data.start_date or date.today().isoformat(),
                habit_data.end_date,
                int(bool(habit_data.reminder_enabled)),
                habit_data.reminder_time,
                habit_data.icon,
                habit_data.color,
                1,
                0,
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
        if "start_date" in update_data and not update_data["start_date"]:
            update_data.pop("start_date")
        if "reminder_enabled" in update_data:
            update_data["reminder_enabled"] = int(bool(update_data["reminder_enabled"]))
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
            "DELETE FROM habit_completions WHERE habit_id = ? AND user_id = ?",
            [habit_id, user["id"]],
        )
        await self.db.execute(
            "DELETE FROM habits WHERE id = ? AND user_id = ?",
            [habit_id, user["id"]],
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

        completion_id = results[0]["id"]
        # UNIQUE (habit_id, completion_date) plus the user_id filter makes
        # check-ins idempotent for (user_id, habit_id, completion_date).
        saved = await self.db.execute(
            "SELECT * FROM habit_completions WHERE id = ?",
            [completion_id],
        )
        return {
            "message": "Habit logged successfully",
            "id": completion_id,
            "completion": saved[0] if saved else None,
        }

    async def get_completions(
        self,
        habit_id: int,
        token: str,
        from_date: str | None = None,
        to_date: str | None = None,
    ):
        user = await self.user_service.get_user_from_token(token)
        habit = await self._get_habit_row(habit_id, user["id"])
        if not habit:
            raise HTTPException(status_code=404, detail="Habit not found")

        sql = "SELECT * FROM habit_completions WHERE habit_id = ? AND user_id = ?"
        params: list = [habit_id, user["id"]]
        if from_date:
            sql += " AND completion_date >= ?"
            params.append(from_date)
        if to_date:
            sql += " AND completion_date <= ?"
            params.append(to_date)
        sql += " ORDER BY completion_date ASC"
        return await self.db.execute(sql, params)

    async def delete_completion(self, habit_id: int, completion_id: int, token: str):
        user = await self.user_service.get_user_from_token(token)
        rows = await self.db.execute(
            "SELECT id FROM habit_completions WHERE id = ? AND habit_id = ? AND user_id = ?",
            [completion_id, habit_id, user["id"]],
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Completion not found")
        await self.db.execute(
            "DELETE FROM habit_completions WHERE id = ? AND user_id = ?",
            [completion_id, user["id"]],
        )
        return {"message": "Completion removed"}

    async def get_today(self, token: str, day):
        user = await self.user_service.get_user_from_token(token)
        habits = await self.db.execute(
            """
            SELECT * FROM habits
            WHERE user_id = ? AND is_active = ? AND is_archived = ?
            ORDER BY sort_order ASC, id ASC
            """,
            [user["id"], True, False],
        )
        completions = await self.db.execute(
            """
            SELECT * FROM habit_completions
            WHERE user_id = ? AND completion_date >= ? AND completion_date <= ?
            """,
            [user["id"], (day - timedelta(days=7)).isoformat(), day.isoformat()],
        )
        routines = await self.db.execute(
            "SELECT id, name FROM routines WHERE user_id = ?",
            [user["id"]],
        )
        routine_names = {row["id"]: row["name"] for row in routines}
        by_habit: dict[int, list] = {}
        for row in completions:
            by_habit.setdefault(row["habit_id"], []).append(row)

        slots = {name: [] for name in ("morning", "afternoon", "evening", "anytime")}
        totals = {"due": 0, "done": 0, "skipped": 0, "partial": 0}
        for raw in habits:
            habit = normalize_habit(dict(raw))
            if not habit.get("time_slot"):
                habit["time_slot"] = "anytime"
            indexed = index_completions(by_habit.get(habit["id"], []))
            if not is_due_on(habit, day, indexed):
                continue
            completion = indexed.get(day)
            status = str(completion.get("status") or "").lower() if completion else ""
            if counts_as_done(habit, completion):
                totals["done"] += 1
            elif status == "skipped":
                totals["skipped"] += 1
            elif status == "partial":
                totals["partial"] += 1
            totals["due"] += 1
            slot = habit.get("time_slot") or "anytime"
            if slot not in slots:
                slot = "anytime"
            habit["today_completion"] = dict(completion) if completion else None
            habit["due"] = True
            habit["progress"] = progress_for(habit, completion)
            habit["routine_name"] = routine_names.get(habit.get("routine_id"))
            slots[slot].append(habit)

        return {
            "date": day.isoformat(),
            "slots": [
                {"time_slot": name, "habits": items}
                for name, items in slots.items()
                if items
            ],
            "totals": totals,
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
