from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException

from app.d1 import execute, fetch_all
from app.schemas.habit_completions import HabitCompletionCreate, HabitCompletionUpdate
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service
from database import get_db


class HabitCompletionService:
    def __init__(
        self, db, user_service: UserService, validation_service: ValidationService
    ):
        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service

    @staticmethod
    def _user_timezone(user):
        try:
            return ZoneInfo(user.timezone)
        except Exception:
            return timezone.utc

    def _completion_date_for_user(self, user, completed_at: datetime) -> date:
        if completed_at.tzinfo is None:
            completed_at = completed_at.replace(tzinfo=timezone.utc)
        return completed_at.astimezone(self._user_timezone(user)).date()

    async def complete_habit(self, habit_completion_data: HabitCompletionCreate, token):
        user = await self.user_service.get_user_from_token(token)
        self.validation_service.validate_completion(habit_completion_data)
        habit = await self.validation_service.check_if_user_habit_exists(
            habit_completion_data.habit_id, token
        )
        completed_at = habit_completion_data.completed_at
        if completed_at.tzinfo is None:
            completed_at = completed_at.replace(tzinfo=timezone.utc)
        else:
            completed_at = completed_at.astimezone(timezone.utc)
        now = datetime.now(timezone.utc)
        completion_date = self._completion_date_for_user(user, completed_at)
        await execute(
            self.db,
            """
            INSERT INTO habit_completions (
                user_id, habit_id, completion_date, completed_at, value, notes, source,
                created_at, created_by, updated_at, updated_by
            ) VALUES (?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?)
            """,
            (
                user.id,
                habit.id,
                completion_date,
                completed_at,
                habit_completion_data.value,
                habit_completion_data.source,
                now,
                user.id,
                now,
                user.id,
            ),
        )
        return {"status": "success", "message": "Habit completed successfully"}

    async def undo_habit_completion(self, habit_completion_id, token):
        await self.user_service.get_user_from_token(token)
        habit_completion = (
            await self.validation_service.check_if_user_habit_completion_exists(
                habit_completion_id, token
            )
        )
        await execute(
            self.db,
            "DELETE FROM habit_completions WHERE id = ?",
            (habit_completion.id,),
        )
        return {"status": "success", "message": "Habit completion undone successfully"}

    async def update_habit_completion(
        self, habit_completion_data: HabitCompletionUpdate, token
    ):
        user = await self.user_service.get_user_from_token(token)
        self.validation_service.validate_completion(habit_completion_data)
        await self.validation_service.check_if_user_habit_exists(
            habit_completion_data.habit_id, token
        )
        habit_completion = (
            await self.validation_service.check_if_user_habit_completion_exists(
                habit_completion_data.id, token
            )
        )
        completed_at = habit_completion_data.completed_at
        if completed_at.tzinfo is None:
            completed_at = completed_at.replace(tzinfo=timezone.utc)
        else:
            completed_at = completed_at.astimezone(timezone.utc)
        completion_date = self._completion_date_for_user(user, completed_at)
        await execute(
            self.db,
            """
            UPDATE habit_completions
            SET value = ?, source = ?, completed_at = ?, completion_date = ?,
                updated_at = ?, updated_by = ?
            WHERE id = ?
            """,
            (
                habit_completion_data.value,
                habit_completion_data.source,
                completed_at,
                completion_date,
                datetime.now(timezone.utc),
                user.id,
                habit_completion.id,
            ),
        )
        return {"status": "success", "message": "Habit completion updated successfully"}

    async def list_completions_by_date(self, on_date: date, token):
        user = await self.user_service.get_user_from_token(token)
        return await fetch_all(
            self.db,
            """
            SELECT * FROM habit_completions
            WHERE user_id = ? AND completion_date = ?
            """,
            (user.id, on_date),
        )

    async def list_habit_completions(self, habit_id, token):
        user = await self.user_service.get_user_from_token(token)
        habit_completions = await fetch_all(
            self.db,
            """
            SELECT * FROM habit_completions
            WHERE user_id = ? AND habit_id = ?
            """,
            (user.id, habit_id),
        )
        if not habit_completions:
            raise HTTPException(status_code=404, detail="No habit completions found")
        return habit_completions

    async def get_daily_completions(self, on_date: date, token):
        self.validation_service.validate_schedule_date(on_date)
        return await self.list_completions_by_date(on_date, token)

    async def get_completions_by_date_range(
        self, from_date: date, to_date: date, token
    ):
        user = await self.user_service.get_user_from_token(token)
        self.validation_service.validate_schedule_date(from_date)
        self.validation_service.validate_schedule_date(to_date)
        habit_completions = await fetch_all(
            self.db,
            """
            SELECT * FROM habit_completions
            WHERE user_id = ?
              AND completion_date >= ?
              AND completion_date <= ?
            """,
            (user.id, from_date, to_date),
        )
        if not habit_completions:
            raise HTTPException(
                status_code=404,
                detail="No habit completions found for the given date range",
            )
        return habit_completions


async def get_habit_completion_service(
    db=Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> HabitCompletionService:
    return HabitCompletionService(db, user_service, validation_service)
