import json

from fastapi import Depends, HTTPException

from app.database import Database, get_db
from app.schemas.routines import RoutineCreate, RoutineUpdate, coerce_habit_ids
from app.services.user_service import UserService, get_user_service
from app.utils.pagination import page_meta, page_window


def present_routine(row):
    data = dict(row)
    data["habit_ids"] = coerce_habit_ids(data.get("habit_ids"))
    return data


class RoutineService:
    def __init__(self, db, user_service: UserService):
        self.db = db
        self.user_service = user_service

    async def get_all_routines(self, token: str, page: int | None = None, limit: int | None = None):
        user = await self.user_service.get_user_from_token(token)
        window = page_window(page, limit)
        where = "WHERE user_id = ?"
        params = [user["id"]]

        if window is None:
            rows = await self.db.execute(
                f"SELECT * FROM routines {where} ORDER BY id DESC",
                params,
            )
            return [present_routine(row) for row in rows]

        page, limit, offset = window
        count_rows = await self.db.execute(f"SELECT COUNT(*) AS total FROM routines {where}", params)
        total = count_rows[0]["total"] if count_rows else 0
        results = await self.db.execute(
            f"SELECT * FROM routines {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            params + [limit, offset],
        )
        return {"data": [present_routine(row) for row in results], **page_meta(page, limit, total)}

    async def create_routine(self, routine_data: RoutineCreate, token: str):
        user = await self.user_service.get_user_from_token(token)
        habit_ids = routine_data.habit_ids
        results = await self.db.execute(
            """
            INSERT INTO routines (user_id, name, habit_ids)
            VALUES (?, ?, ?)
            RETURNING id
            """,
            [user["id"], routine_data.name, json.dumps(habit_ids)],
        )
        if not results:
            raise HTTPException(status_code=500, detail="Failed to create routine")

        routine_id = results[0]["id"]
        await self._sync_members(user["id"], routine_id, habit_ids)
        return {
            "message": "Routine created successfully",
            "id": routine_id,
        }

    async def update_routine(self, routine_id: int, routine_data: RoutineUpdate, token: str):
        user = await self.user_service.get_user_from_token(token)
        existing = await self._get_routine(routine_id, user["id"])
        if not existing:
            raise HTTPException(status_code=404, detail="Routine not found")

        updates = routine_data.model_dump(exclude_unset=True)
        habit_ids = updates.pop("habit_ids", None)
        if habit_ids is not None:
            updates["habit_ids"] = json.dumps(habit_ids)
        if updates:
            set_clause = ", ".join(f"{column} = ?" for column in updates)
            await self.db.execute(
                f"UPDATE routines SET {set_clause} WHERE id = ? AND user_id = ?",
                list(updates.values()) + [routine_id, user["id"]],
            )
        if habit_ids is not None:
            await self._sync_members(user["id"], routine_id, habit_ids)
        return {"message": "Routine updated successfully"}

    async def delete_routine(self, routine_id: int, token: str):
        user = await self.user_service.get_user_from_token(token)
        existing = await self._get_routine(routine_id, user["id"])
        if not existing:
            raise HTTPException(status_code=404, detail="Routine not found")
        await self.db.execute(
            "UPDATE habits SET routine_id = NULL WHERE user_id = ? AND routine_id = ?",
            [user["id"], routine_id],
        )
        await self.db.execute(
            "DELETE FROM routines WHERE id = ? AND user_id = ?",
            [routine_id, user["id"]],
        )
        return {"message": "Routine deleted successfully"}

    async def _get_routine(self, routine_id: int, user_id: int):
        rows = await self.db.execute(
            "SELECT * FROM routines WHERE id = ? AND user_id = ?",
            [routine_id, user_id],
        )
        return rows[0] if rows else None

    async def _sync_members(self, user_id: int, routine_id: int, habit_ids: list[int]):
        await self.db.execute(
            "UPDATE habits SET routine_id = NULL WHERE user_id = ? AND routine_id = ?",
            [user_id, routine_id],
        )
        for habit_id in habit_ids:
            await self.db.execute(
                "UPDATE habits SET routine_id = ? WHERE user_id = ? AND id = ?",
                [routine_id, user_id, habit_id],
            )


def get_routine_service(
    db: Database = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> RoutineService:
    return RoutineService(db, user_service)
