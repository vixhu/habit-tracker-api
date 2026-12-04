from datetime import datetime, timezone

from fastapi import Depends

from app.d1 import execute, fetch_all
from app.schemas.habits import HabitCreate, HabitUpdate
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service
from database import get_db


def _now() -> datetime:
    return datetime.now(timezone.utc)


class HabitService:
    def __init__(
        self, db, user_service: UserService, validation_service: ValidationService
    ):
        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service

    async def create_habit(self, habit_data: HabitCreate, token):
        user = await self.user_service.get_user_from_token(token)
        now = _now()
        await execute(
            self.db,
            """
            INSERT INTO habits (
                user_id, title, description, start_date, end_date,
                frequency_type, frequency_value, target_value, target_unit,
                is_active, is_public, is_archived, is_completed,
                created_at, created_by, updated_at, updated_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0, 0, 0, ?, ?, ?, ?)
            """,
            (
                user.id,
                habit_data.title,
                habit_data.description,
                habit_data.start_date,
                habit_data.end_date,
                habit_data.frequency_type,
                habit_data.frequency_value,
                habit_data.target_value,
                habit_data.target_unit,
                now,
                user.id,
                now,
                user.id,
            ),
        )
        return {"status": "success", "message": "Habit created successfully"}

    async def get_habit_by_id(self, habit_id, token):
        await self.user_service.get_user_from_token(token)
        return await self.validation_service.check_if_user_habit_exists(habit_id, token)

    async def list_habits(self, token):
        user = await self.user_service.get_user_from_token(token)
        return await fetch_all(
            self.db, "SELECT * FROM habits WHERE user_id = ?", (user.id,)
        )

    async def update_habit(self, habit_data: HabitUpdate, token):
        user = await self.user_service.get_user_from_token(token)
        habit = await self.validation_service.check_if_user_habit_exists(
            habit_data.id, token
        )
        await execute(
            self.db,
            """
            UPDATE habits
            SET title = ?, description = ?, start_date = ?, end_date = ?,
                frequency_type = ?, frequency_value = ?, target_value = ?,
                target_unit = ?, is_active = ?, is_public = ?, is_archived = ?,
                updated_at = ?, updated_by = ?
            WHERE id = ?
            """,
            (
                habit_data.title,
                habit_data.description,
                habit_data.start_date,
                habit_data.end_date,
                habit_data.frequency_type,
                habit_data.frequency_value,
                habit_data.target_value,
                habit_data.target_unit,
                1 if habit_data.is_active else 0,
                1 if habit_data.is_public else 0,
                1 if habit_data.is_archived else 0,
                _now(),
                user.id,
                habit.id,
            ),
        )
        return {"status": "success", "message": "Habit updated successfully"}

    async def archive_habit(self, habit_id, token):
        user = await self.user_service.get_user_from_token(token)
        habit = await self.validation_service.check_if_user_habit_exists(
            habit_id, token
        )
        await execute(
            self.db,
            "UPDATE habits SET is_archived = 1, updated_at = ?, updated_by = ? WHERE id = ?",
            (_now(), user.id, habit.id),
        )
        return {"status": "success", "message": "Habit archived successfully"}

    async def restore_habit(self, habit_id, token):
        user = await self.user_service.get_user_from_token(token)
        habit = await self.validation_service.check_if_user_habit_exists(
            habit_id, token
        )
        await execute(
            self.db,
            "UPDATE habits SET is_archived = 0, updated_at = ?, updated_by = ? WHERE id = ?",
            (_now(), user.id, habit.id),
        )
        return {"status": "success", "message": "Habit restored successfully"}

    async def delete_habit(self, habit_id, token):
        await self.user_service.get_user_from_token(token)
        habit = await self.validation_service.check_if_user_habit_exists(
            habit_id, token
        )
        await execute(self.db, "DELETE FROM habits WHERE id = ?", (habit.id,))
        return {"status": "success", "message": "Habit deleted successfully"}

    async def get_archived_habits(self, token):
        user = await self.user_service.get_user_from_token(token)
        return await fetch_all(
            self.db,
            "SELECT * FROM habits WHERE user_id = ? AND is_archived = 1",
            (user.id,),
        )

    async def get_completed_habits(self, token):
        user = await self.user_service.get_user_from_token(token)
        return await fetch_all(
            self.db,
            "SELECT * FROM habits WHERE user_id = ? AND is_completed = 1",
            (user.id,),
        )


async def get_habit_service(
    db=Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> HabitService:
    return HabitService(db, user_service, validation_service)
