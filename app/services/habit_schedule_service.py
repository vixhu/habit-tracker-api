from datetime import datetime, timezone

from fastapi import Depends, HTTPException

from app.d1 import execute, execute_batch, fetch_all
from app.schemas.habit_schedules import (
    HabitScheduleCreate,
    HabitScheduleReplace,
    HabitScheduleUpdate,
)
from app.services.habit_service import HabitService, get_habit_service
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service
from database import get_db


def _now() -> datetime:
    return datetime.now(timezone.utc)


class HabitScheduleService:
    def __init__(
        self,
        db,
        user_service: UserService,
        habit_service: HabitService,
        validation_service: ValidationService,
    ):
        self.db = db
        self.user_service = user_service
        self.habit_service = habit_service
        self.validation_service = validation_service

    async def create_habit_schedule(self, habit_schedule: HabitScheduleCreate, token):
        user = await self.user_service.get_user_from_token(token)
        self.validation_service.validate_schedule_days(habit_schedule.day_of_week)
        self.validation_service.validate_schedule_time(habit_schedule.target_time)
        habit = await self.validation_service.check_if_user_habit_exists(
            habit_schedule.habit_id, token
        )
        now = _now()
        await execute(
            self.db,
            """
            INSERT INTO habit_schedules (
                habit_id, day_of_week, target_time, is_active,
                created_at, created_by, updated_at, updated_by
            ) VALUES (?, ?, ?, 1, ?, ?, ?, ?)
            """,
            (
                habit.id,
                habit_schedule.day_of_week,
                habit_schedule.target_time,
                now,
                user.id,
                now,
                user.id,
            ),
        )
        return {"status": "success", "message": "Habit schedule created successfully"}

    async def list_habit_schedules(self, token):
        user = await self.user_service.get_user_from_token(token)
        return await fetch_all(
            self.db,
            """
            SELECT habit_schedules.*
            FROM habit_schedules
            JOIN habits ON habits.id = habit_schedules.habit_id
            WHERE habits.user_id = ?
            """,
            (user.id,),
        )

    async def get_habit_schedule_by_id(self, schedule_id, token):
        await self.user_service.get_user_from_token(token)
        return await self.validation_service.check_if_user_habit_schedule_exists(
            schedule_id, token
        )

    async def update_schedule(self, habit_schedule: HabitScheduleUpdate, token):
        user = await self.user_service.get_user_from_token(token)
        self.validation_service.validate_schedule(habit_schedule)
        await self.validation_service.check_if_user_habit_exists(
            habit_schedule.habit_id, token
        )
        current = await self.validation_service.check_if_user_habit_schedule_exists(
            habit_schedule.id, token
        )
        await execute(
            self.db,
            """
            UPDATE habit_schedules
            SET day_of_week = ?, target_time = ?, is_active = ?,
                updated_at = ?, updated_by = ?
            WHERE id = ?
            """,
            (
                habit_schedule.day_of_week,
                habit_schedule.target_time,
                1 if habit_schedule.is_active else 0,
                _now(),
                user.id,
                current.id,
            ),
        )
        return {"status": "success", "message": "Habit schedule updated successfully"}

    async def replace_habit_schedules(
        self, habit_schedule: HabitScheduleReplace, token
    ):
        user = await self.user_service.get_user_from_token(token)
        habit = await self.validation_service.check_if_user_habit_exists(
            habit_schedule.habit_id, token
        )
        seen_slots = set()
        for schedule in habit_schedule.schedules:
            self.validation_service.validate_schedule_entry(schedule)
            slot = (schedule.day_of_week, schedule.target_time)
            if slot in seen_slots:
                raise HTTPException(status_code=400, detail="Duplicate habit schedule")
            seen_slots.add(slot)

        now = _now()
        statements: list[tuple[str, tuple]] = [
            ("DELETE FROM habit_schedules WHERE habit_id = ?", (habit.id,))
        ]
        for schedule in habit_schedule.schedules:
            statements.append(
                (
                    """
                    INSERT INTO habit_schedules (
                        habit_id, day_of_week, target_time, is_active,
                        created_at, created_by, updated_at, updated_by
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        habit.id,
                        schedule.day_of_week,
                        schedule.target_time,
                        1 if schedule.is_active else 0,
                        now,
                        user.id,
                        now,
                        user.id,
                    ),
                )
            )
        if len(statements) == 1:
            await execute(self.db, statements[0][0], statements[0][1])
        else:
            await execute_batch(self.db, statements)
        return {"status": "success", "message": "Habit schedule replaced successfully"}

    async def delete_schedule(self, schedule_id, token):
        await self.user_service.get_user_from_token(token)
        current = await self.validation_service.check_if_user_habit_schedule_exists(
            schedule_id, token
        )
        await execute(
            self.db, "DELETE FROM habit_schedules WHERE id = ?", (current.id,)
        )
        return {"status": "success", "message": "Habit schedule deleted successfully"}

    async def list_schedules_for_date(self, when: datetime, token):
        user = await self.user_service.get_user_from_token(token)
        schedule_date = self.validation_service.validate_schedule_date(when)
        habit_schedules = await fetch_all(
            self.db,
            """
            SELECT habit_schedules.*
            FROM habit_schedules
            JOIN habits ON habits.id = habit_schedules.habit_id
            WHERE habits.user_id = ?
              AND habits.is_active = 1
              AND habits.is_archived = 0
              AND habits.start_date <= ?
              AND (habits.end_date IS NULL OR habits.end_date >= ?)
              AND habit_schedules.day_of_week = ?
              AND habit_schedules.is_active = 1
            """,
            (
                user.id,
                schedule_date,
                schedule_date,
                schedule_date.weekday(),
            ),
        )
        if not habit_schedules:
            raise HTTPException(status_code=404, detail="No habit schedules found")
        return habit_schedules


async def get_habit_schedule_service(
    db=Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    habit_service: HabitService = Depends(get_habit_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> HabitScheduleService:
    return HabitScheduleService(db, user_service, habit_service, validation_service)
