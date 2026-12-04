from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from enum import Enum
from zoneinfo import ZoneInfo

from app.schemas.streaks import StreakHistoryPoint


class InternalDayStatus(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    SKIPPED = "skipped"
    NOT_SCHEDULED = "not_scheduled"
    PENDING = "pending"


def user_timezone(user):
    name = getattr(user, "timezone", None) or "UTC"
    if str(name).upper() == "UTC":
        return timezone.utc
    try:
        return ZoneInfo(name)
    except Exception:
        return timezone.utc


def user_today(user) -> date:
    return datetime.now(timezone.utc).astimezone(user_timezone(user)).date()


def scheduled_dates(
    habit,
    schedule_weekdays: set[int],
    from_date: date,
    to_date: date,
) -> list[date]:
    if to_date < from_date:
        return []
    habit_start = habit.start_date
    habit_end = habit.end_date or to_date
    window_start = max(from_date, habit_start)
    window_end = min(to_date, habit_end)
    if window_end < window_start:
        return []

    days: list[date] = []
    current = window_start
    while current <= window_end:
        if current.weekday() in schedule_weekdays:
            days.append(current)
        current += timedelta(days=1)
    return days


def day_status_for_date(
    d: date,
    *,
    is_scheduled: bool,
    user_today_value: date,
    completion_dates: set[date],
    skipped_dates: set[date],
    missed_dates: set[date],
) -> InternalDayStatus:
    if not is_scheduled:
        return InternalDayStatus.NOT_SCHEDULED
    if d in completion_dates:
        return InternalDayStatus.SUCCESS
    if d in skipped_dates:
        return InternalDayStatus.SKIPPED
    if d in missed_dates:
        return InternalDayStatus.FAILURE
    if d > user_today_value:
        return InternalDayStatus.NOT_SCHEDULED
    if d == user_today_value:
        return InternalDayStatus.PENDING
    return InternalDayStatus.FAILURE


def is_streak_success(status: InternalDayStatus) -> bool:
    return status in (InternalDayStatus.SUCCESS, InternalDayStatus.SKIPPED)


def streak_length_backward(
    scheduled_sorted: list[date],
    status_by_date: dict[date, InternalDayStatus],
    as_of_date: date,
    user_today_value: date,
) -> int:
    scheduled_set = set(scheduled_sorted)
    effective_end = as_of_date
    if as_of_date in scheduled_set:
        end_status = status_by_date.get(as_of_date, InternalDayStatus.FAILURE)
        if end_status == InternalDayStatus.PENDING:
            effective_end = as_of_date - timedelta(days=1)

    if effective_end < scheduled_sorted[0] if scheduled_sorted else True:
        return 0

    streak = 0
    current = effective_end
    while current >= (scheduled_sorted[0] if scheduled_sorted else current):
        if current not in scheduled_set:
            current -= timedelta(days=1)
            continue
        status = status_by_date.get(current, InternalDayStatus.FAILURE)
        if status == InternalDayStatus.PENDING and current == user_today_value:
            current -= timedelta(days=1)
            continue
        if is_streak_success(status):
            streak += 1
            current -= timedelta(days=1)
            continue
        break
    return streak


def longest_streak_segment(
    scheduled_sorted: list[date],
    status_by_date: dict[date, InternalDayStatus],
) -> tuple[int, date | None, date | None]:
    best = 0
    best_start: date | None = None
    best_end: date | None = None
    current = 0
    segment_start: date | None = None

    for d in scheduled_sorted:
        status = status_by_date.get(d, InternalDayStatus.FAILURE)
        if is_streak_success(status):
            if current == 0:
                segment_start = d
            current += 1
            if current > best:
                best = current
                best_start = segment_start
                best_end = d
        else:
            current = 0
            segment_start = None

    return best, best_start, best_end


def history_series(
    from_date: date,
    to_date: date,
    scheduled_sorted: list[date],
    status_by_date: dict[date, InternalDayStatus],
    user_today_value: date,
) -> list[StreakHistoryPoint]:
    scheduled_set = set(scheduled_sorted)
    points: list[StreakHistoryPoint] = []
    current = from_date
    while current <= to_date:
        if current in scheduled_set:
            status = status_by_date.get(current, InternalDayStatus.FAILURE)
            streak_len = streak_length_backward(
                scheduled_sorted,
                status_by_date,
                current,
                user_today_value,
            )
            points.append(
                StreakHistoryPoint(
                    date=current,
                    streak_length=streak_len,
                    day_status=status.value,
                )
            )
        else:
            points.append(
                StreakHistoryPoint(
                    date=current,
                    streak_length=0,
                    day_status=InternalDayStatus.NOT_SCHEDULED.value,
                )
            )
        current += timedelta(days=1)
    return points


def completion_rate(
    scheduled_sorted: list[date],
    status_by_date: dict[date, InternalDayStatus],
) -> tuple[int, int, float]:
    scheduled_count = len(scheduled_sorted)
    if scheduled_count == 0:
        return 0, 0, 0.0
    successful = sum(
        1
        for d in scheduled_sorted
        if is_streak_success(status_by_date.get(d, InternalDayStatus.FAILURE))
    )
    return scheduled_count, successful, successful / scheduled_count


def consistency_score(
    scheduled_count: int,
    rate: float,
    streak_at_end: int,
) -> int:
    if scheduled_count == 0:
        return 0
    raw = 100 * (0.7 * rate + 0.3 * (streak_at_end / max(1, scheduled_count)))
    return min(100, round(raw))


def week_bounds(week_start: date, first_day_of_week: int) -> tuple[date, date]:
    offset = (week_start.weekday() - first_day_of_week) % 7
    start = week_start - timedelta(days=offset)
    end = start + timedelta(days=6)
    return start, end
