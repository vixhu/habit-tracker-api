from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta, tzinfo

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.habit import Habit
from app.models.habit_completion import HabitCompletion
from app.models.habit_event import HabitEvent
from app.models.habit_schedule import HabitSchedule
from app.models.user import User
from app.models.user_setting import UserSetting
from app.services.streak_calculator import (
    InternalDayStatus,
    day_status_for_date,
    scheduled_dates,
    user_timezone,
)
from app.services.validation_service import ValidationService


def utc_day_window(day: date, timezone: tzinfo = UTC) -> tuple[datetime, datetime]:
    local_start = datetime.combine(day, time.min, tzinfo=timezone)
    local_end = local_start + timedelta(days=1)
    return local_start.astimezone(UTC), local_end.astimezone(UTC)


def get_user_habit(db: Session, user_id: int, habit_id: int) -> Habit:
    habit = (
        db.query(Habit).filter(Habit.id == habit_id, Habit.user_id == user_id).first()
    )
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    return habit


def assert_habit_trackable(habit: Habit) -> None:
    if habit.is_archived or habit.is_completed or not habit.is_active:
        raise HTTPException(
            status_code=400, detail="Habit is not available for tracking"
        )


def assert_habit_scheduled_on_date(
    db: Session,
    habit: Habit,
    on_date: date,
) -> HabitSchedule:
    if on_date < habit.start_date or (
        habit.end_date is not None and on_date > habit.end_date
    ):
        raise HTTPException(
            status_code=400, detail="Habit is not scheduled for this date"
        )

    schedule = (
        db.query(HabitSchedule)
        .filter(
            HabitSchedule.habit_id == habit.id,
            HabitSchedule.day_of_week == on_date.weekday(),
            HabitSchedule.is_active == True,
        )
        .first()
    )
    if schedule is None:
        raise HTTPException(
            status_code=400, detail="Habit is not scheduled for this date"
        )
    return schedule


def find_event_on_day(
    db: Session,
    user_id: int,
    habit_id: int,
    event_type: str,
    on_date: date,
    timezone: tzinfo = UTC,
) -> HabitEvent | None:
    day_start, day_end = utc_day_window(on_date, timezone)
    return (
        db.query(HabitEvent)
        .filter(
            HabitEvent.user_id == user_id,
            HabitEvent.habit_id == habit_id,
            HabitEvent.event_type == event_type,
            HabitEvent.event_date >= day_start,
            HabitEvent.event_date < day_end,
        )
        .first()
    )


def find_completion_on_day(
    db: Session,
    user_id: int,
    habit_id: int,
    on_date: date,
) -> HabitCompletion | None:
    return (
        db.query(HabitCompletion)
        .filter(
            HabitCompletion.user_id == user_id,
            HabitCompletion.habit_id == habit_id,
            HabitCompletion.completion_date == on_date,
        )
        .first()
    )


def assert_no_completion_or_skip_on_day(
    db: Session,
    user: User,
    habit: Habit,
    on_date: date,
) -> None:
    if find_completion_on_day(db, user.id, habit.id, on_date) is not None:
        raise HTTPException(status_code=400, detail="Habit already completed")
    if (
        find_event_on_day(
            db,
            user.id,
            habit.id,
            "skipped",
            on_date,
            user_timezone(user),
        )
        is not None
    ):
        raise HTTPException(status_code=400, detail="Habit already skipped")


def first_day_of_week(db: Session, user_id: int) -> int:
    settings = db.query(UserSetting).filter(UserSetting.user_id == user_id).first()
    if settings is None:
        return 0
    return settings.first_day_of_week


def active_habits(db: Session, user_id: int) -> list[Habit]:
    return (
        db.query(Habit)
        .filter(
            Habit.user_id == user_id,
            Habit.is_active == True,
            Habit.is_archived == False,
            Habit.is_completed == False,
        )
        .all()
    )


def batch_schedules(
    db: Session, habit_ids: list[int]
) -> dict[int, list[HabitSchedule]]:
    if not habit_ids:
        return {}
    rows = db.query(HabitSchedule).filter(HabitSchedule.habit_id.in_(habit_ids)).all()
    result: dict[int, list[HabitSchedule]] = {}
    for row in rows:
        result.setdefault(row.habit_id, []).append(row)
    return result


def batch_completions(
    db: Session,
    user_id: int,
    habit_ids: list[int],
    from_date: date,
    to_date: date,
) -> dict[tuple[int, date], HabitCompletion]:
    if not habit_ids:
        return {}
    rows = (
        db.query(HabitCompletion)
        .filter(
            HabitCompletion.user_id == user_id,
            HabitCompletion.habit_id.in_(habit_ids),
            HabitCompletion.completion_date >= from_date,
            HabitCompletion.completion_date <= to_date,
        )
        .all()
    )
    return {(row.habit_id, row.completion_date): row for row in rows}


def batch_event_dates(
    db: Session,
    user: User,
    habit_ids: list[int],
    from_date: date,
    to_date: date,
) -> tuple[set[tuple[int, date]], set[tuple[int, date]]]:
    if not habit_ids:
        return set(), set()
    rows = (
        db.query(HabitEvent)
        .filter(
            HabitEvent.user_id == user.id,
            HabitEvent.habit_id.in_(habit_ids),
            HabitEvent.event_type.in_(["skipped", "missed"]),
        )
        .all()
    )
    tz = user_timezone(user)
    skipped: set[tuple[int, date]] = set()
    missed: set[tuple[int, date]] = set()
    for row in rows:
        event_day = row.event_date
        if event_day.tzinfo is None:
            event_day = event_day.replace(tzinfo=UTC)
        local_day = event_day.astimezone(tz).date()
        if local_day < from_date or local_day > to_date:
            continue
        key = (row.habit_id, local_day)
        if row.event_type == "skipped":
            skipped.add(key)
        else:
            missed.add(key)
    return skipped, missed


def schedule_weekdays(
    schedules_by_habit: dict[int, list[HabitSchedule]], habit_id: int
) -> set[int]:
    rows = schedules_by_habit.get(habit_id, [])
    return {row.day_of_week for row in rows if row.is_active}


def is_scheduled_on_date(
    habit: Habit,
    schedule_weekdays: set[int],
    d: date,
) -> bool:
    if d < habit.start_date:
        return False
    if habit.end_date is not None and d > habit.end_date:
        return False
    return d.weekday() in schedule_weekdays


def day_status_for_habit(
    habit: Habit,
    d: date,
    *,
    today: date,
    completions: dict[tuple[int, date], HabitCompletion],
    skipped: set[tuple[int, date]],
    missed: set[tuple[int, date]],
    schedule_weekdays: set[int],
) -> InternalDayStatus:
    if not is_scheduled_on_date(habit, schedule_weekdays, d):
        return InternalDayStatus.NOT_SCHEDULED
    completion_dates = {
        day for (hid, day) in completions if hid == habit.id and day == d
    }
    skipped_dates = {day for (hid, day) in skipped if hid == habit.id and day == d}
    missed_dates = {day for (hid, day) in missed if hid == habit.id and day == d}
    return day_status_for_date(
        d,
        is_scheduled=True,
        user_today_value=today,
        completion_dates=completion_dates,
        skipped_dates=skipped_dates,
        missed_dates=missed_dates,
    )


def build_status_map_for_habit(
    habit: Habit,
    schedule_weekdays: set[int],
    from_date: date,
    to_date: date,
    today: date,
    completions: dict[tuple[int, date], HabitCompletion],
    skipped: set[tuple[int, date]],
    missed: set[tuple[int, date]],
) -> dict[date, InternalDayStatus]:
    scheduled = scheduled_dates(habit, schedule_weekdays, from_date, to_date)
    return {
        d: day_status_for_habit(
            habit,
            d,
            today=today,
            completions=completions,
            skipped=skipped,
            missed=missed,
            schedule_weekdays=schedule_weekdays,
        )
        for d in scheduled
    }


def validate_date_range(
    validation_service: ValidationService,
    from_date: date,
    to_date: date,
) -> None:
    validation_service.validate_schedule_date(from_date)
    validation_service.validate_schedule_date(to_date)
    if from_date > to_date:
        raise HTTPException(
            status_code=400, detail="from_date must be on or before to_date"
        )
