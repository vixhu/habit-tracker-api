from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

from fastapi import HTTPException

from app.d1 import fetch_all, fetch_one, placeholders
from app.services.streak_calculator import (
    InternalDayStatus,
    day_status_for_date,
    scheduled_dates,
    user_timezone,
)
from app.services.validation_service import ValidationService


def utc_day_window(day: date) -> tuple[datetime, datetime]:
    day_start = datetime.combine(day, time.min, tzinfo=timezone.utc)
    return day_start, day_start + timedelta(days=1)


async def get_user_habit(db, user_id: int, habit_id: int):
    habit = await fetch_one(
        db,
        "SELECT * FROM habits WHERE id = ? AND user_id = ?",
        (habit_id, user_id),
    )
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    return habit


def assert_habit_trackable(habit) -> None:
    if habit.is_archived or habit.is_completed or not habit.is_active:
        raise HTTPException(
            status_code=400, detail="Habit is not available for tracking"
        )


async def assert_habit_scheduled_on_date(db, habit, on_date: date):
    if on_date < habit.start_date or (
        habit.end_date is not None and on_date > habit.end_date
    ):
        raise HTTPException(
            status_code=400, detail="Habit is not scheduled for this date"
        )
    schedule = await fetch_one(
        db,
        """
        SELECT * FROM habit_schedules
        WHERE habit_id = ? AND day_of_week = ? AND is_active = 1
        """,
        (habit.id, on_date.weekday()),
    )
    if schedule is None:
        raise HTTPException(
            status_code=400, detail="Habit is not scheduled for this date"
        )
    return schedule


async def find_event_on_day(
    db, user_id: int, habit_id: int, event_type: str, on_date: date
):
    day_start, day_end = utc_day_window(on_date)
    return await fetch_one(
        db,
        """
        SELECT * FROM habit_events
        WHERE user_id = ?
          AND habit_id = ?
          AND event_type = ?
          AND event_date >= ?
          AND event_date < ?
        """,
        (user_id, habit_id, event_type, day_start, day_end),
    )


async def find_completion_on_day(db, user_id: int, habit_id: int, on_date: date):
    return await fetch_one(
        db,
        """
        SELECT * FROM habit_completions
        WHERE user_id = ? AND habit_id = ? AND completion_date = ?
        """,
        (user_id, habit_id, on_date),
    )


async def assert_no_completion_or_skip_on_day(db, user, habit, on_date: date) -> None:
    if await find_completion_on_day(db, user.id, habit.id, on_date) is not None:
        raise HTTPException(status_code=400, detail="Habit already completed")
    if await find_event_on_day(db, user.id, habit.id, "skipped", on_date) is not None:
        raise HTTPException(status_code=400, detail="Habit already skipped")


async def first_day_of_week(db, user_id: int) -> int:
    settings = await fetch_one(
        db, "SELECT first_day_of_week FROM user_settings WHERE user_id = ?", (user_id,)
    )
    if settings is None:
        return 0
    return int(settings.first_day_of_week)


async def active_habits(db, user_id: int):
    return await fetch_all(
        db,
        """
        SELECT * FROM habits
        WHERE user_id = ? AND is_active = 1 AND is_archived = 0 AND is_completed = 0
        """,
        (user_id,),
    )


async def batch_schedules(db, habit_ids: list[int]) -> dict[int, list]:
    if not habit_ids:
        return {}
    rows = await fetch_all(
        db,
        f"SELECT * FROM habit_schedules WHERE habit_id IN ({placeholders(len(habit_ids))})",
        tuple(habit_ids),
    )
    result: dict[int, list] = {}
    for row in rows:
        result.setdefault(row.habit_id, []).append(row)
    return result


async def batch_completions(
    db, user_id: int, habit_ids: list[int], from_date: date, to_date: date
):
    if not habit_ids:
        return {}
    rows = await fetch_all(
        db,
        f"""
        SELECT * FROM habit_completions
        WHERE user_id = ?
          AND habit_id IN ({placeholders(len(habit_ids))})
          AND completion_date >= ?
          AND completion_date <= ?
        """,
        (user_id, *habit_ids, from_date, to_date),
    )
    return {(row.habit_id, row.completion_date): row for row in rows}


async def batch_event_dates(
    db, user, habit_ids: list[int], from_date: date, to_date: date
):
    if not habit_ids:
        return set(), set()
    rows = await fetch_all(
        db,
        f"""
        SELECT * FROM habit_events
        WHERE user_id = ?
          AND habit_id IN ({placeholders(len(habit_ids))})
          AND event_type IN ('skipped', 'missed')
        """,
        (user.id, *habit_ids),
    )
    tz = user_timezone(user)
    skipped: set[tuple[int, date]] = set()
    missed: set[tuple[int, date]] = set()
    for row in rows:
        event_day = row.event_date
        if event_day.tzinfo is None:
            event_day = event_day.replace(tzinfo=timezone.utc)
        local_day = event_day.astimezone(tz).date()
        if local_day < from_date or local_day > to_date:
            continue
        key = (row.habit_id, local_day)
        if row.event_type == "skipped":
            skipped.add(key)
        else:
            missed.add(key)
    return skipped, missed


def schedule_weekdays(schedules_by_habit: dict[int, list], habit_id: int) -> set[int]:
    rows = schedules_by_habit.get(habit_id, [])
    return {row.day_of_week for row in rows if row.is_active}


def is_scheduled_on_date(habit, weekdays: set[int], day: date) -> bool:
    if day < habit.start_date:
        return False
    if habit.end_date is not None and day > habit.end_date:
        return False
    return day.weekday() in weekdays


def day_status_for_habit(
    habit,
    day: date,
    *,
    today: date,
    completions: dict,
    skipped: set,
    missed: set,
    schedule_weekdays: set[int],
) -> InternalDayStatus:
    if not is_scheduled_on_date(habit, schedule_weekdays, day):
        return InternalDayStatus.NOT_SCHEDULED
    completion_dates = {
        item for (hid, item) in completions if hid == habit.id and item == day
    }
    skipped_dates = {item for (hid, item) in skipped if hid == habit.id and item == day}
    missed_dates = {item for (hid, item) in missed if hid == habit.id and item == day}
    return day_status_for_date(
        day,
        is_scheduled=True,
        user_today_value=today,
        completion_dates=completion_dates,
        skipped_dates=skipped_dates,
        missed_dates=missed_dates,
    )


def build_status_map_for_habit(
    habit,
    weekdays: set[int],
    from_date: date,
    to_date: date,
    today: date,
    completions: dict,
    skipped: set,
    missed: set,
) -> dict[date, InternalDayStatus]:
    scheduled = scheduled_dates(habit, weekdays, from_date, to_date)
    return {
        day: day_status_for_habit(
            habit,
            day,
            today=today,
            completions=completions,
            skipped=skipped,
            missed=missed,
            schedule_weekdays=weekdays,
        )
        for day in scheduled
    }


def validate_date_range(
    validation_service: ValidationService, from_date: date, to_date: date
) -> None:
    validation_service.validate_schedule_date(from_date)
    validation_service.validate_schedule_date(to_date)
    if from_date > to_date:
        raise HTTPException(
            status_code=400, detail="from_date must be on or before to_date"
        )
