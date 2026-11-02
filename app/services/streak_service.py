from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from enum import Enum
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.habit_completions import HabitCompletion
from app.models.habit_events import HabitEvent
from app.models.habit_schedules import HabitSchedule
from app.models.habits import Habit
from app.models.user_settings import UserSetting
from app.schemas.streak import (
    CompletionRateResponse,
    ConsistencyScoreResponse,
    LongestStreakResponse,
    StreakCountResponse,
    StreakHistoryPoint,
    StreakHistoryResponse,
    WeeklySuccessRateResponse,
)
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service
from database import get_db

DEFAULT_RANGE_DAYS = 30


class InternalDayStatus(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    SKIPPED = "skipped"
    NOT_SCHEDULED = "not_scheduled"
    PENDING = "pending"


def user_timezone(user) -> ZoneInfo:
    try:
        return ZoneInfo(user.timezone)
    except Exception:
        return ZoneInfo("UTC")


def user_today(user) -> date:
    return datetime.now(timezone.utc).astimezone(user_timezone(user)).date()


def scheduled_dates(
    habit: Habit,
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


class StreakService:
    def __init__(
        self,
        db: Session,
        user_service: UserService,
        validation_service: ValidationService,
    ):
        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service

    def _get_user(self, token: str):
        user_id = self.user_service.token_service.verify_access_token(token)
        return self.user_service.get_user_by_id(int(user_id))

    def _get_habit(self, habit_id: int, token: str) -> tuple:
        user = self._get_user(token)
        habit = (
            self.db.query(Habit)
            .filter(Habit.id == habit_id, Habit.user_id == user.id)
            .first()
        )
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        return user, habit

    def _first_day_of_week(self, user_id: int) -> int:
        settings = (
            self.db.query(UserSetting).filter(UserSetting.user_id == user_id).first()
        )
        if settings is None:
            return 0
        return settings.first_day_of_week

    def _schedule_weekdays(self, habit_id: int) -> set[int]:
        rows = (
            self.db.query(HabitSchedule)
            .filter(
                HabitSchedule.habit_id == habit_id,
                HabitSchedule.is_active == True,
            )
            .all()
        )
        return {row.day_of_week for row in rows}

    def _load_context(
        self,
        user,
        habit: Habit,
        from_date: date,
        to_date: date,
    ):
        self.validation_service.validate_schedule_date(from_date)
        self.validation_service.validate_schedule_date(to_date)
        if from_date > to_date:
            raise HTTPException(status_code=400, detail="from_date must be on or before to_date")

        schedule_weekdays = self._schedule_weekdays(habit.id)
        scheduled = scheduled_dates(habit, schedule_weekdays, from_date, to_date)

        completions = (
            self.db.query(HabitCompletion)
            .filter(
                HabitCompletion.user_id == user.id,
                HabitCompletion.habit_id == habit.id,
                HabitCompletion.completion_date >= from_date,
                HabitCompletion.completion_date <= to_date,
            )
            .all()
        )
        completion_dates = {row.completion_date for row in completions}

        events = (
            self.db.query(HabitEvent)
            .filter(
                HabitEvent.user_id == user.id,
                HabitEvent.habit_id == habit.id,
                HabitEvent.event_type.in_(["skipped", "missed"]),
            )
            .all()
        )
        tz = user_timezone(user)
        skipped_dates: set[date] = set()
        missed_dates: set[date] = set()
        for event in events:
            event_day = event.event_date
            if event_day.tzinfo is None:
                event_day = event_day.replace(tzinfo=timezone.utc)
            local_day = event_day.astimezone(tz).date()
            if local_day < from_date or local_day > to_date:
                continue
            if event.event_type == "skipped":
                skipped_dates.add(local_day)
            elif event.event_type == "missed":
                missed_dates.add(local_day)

        today = user_today(user)
        status_by_date: dict[date, InternalDayStatus] = {}
        for d in scheduled:
            status_by_date[d] = day_status_for_date(
                d,
                is_scheduled=True,
                user_today_value=today,
                completion_dates=completion_dates,
                skipped_dates=skipped_dates,
                missed_dates=missed_dates,
            )

        return scheduled, status_by_date, today

    def _default_range(self, user, habit: Habit) -> tuple[date, date]:
        today = user_today(user)
        from_date = today - timedelta(days=DEFAULT_RANGE_DAYS - 1)
        habit_start = habit.start_date
        if from_date < habit_start:
            from_date = habit_start
        return from_date, today

    def get_current_streak(
        self,
        habit_id: int,
        token: str,
        as_of_date: date | None = None,
    ) -> StreakCountResponse:
        user, habit = self._get_habit(habit_id, token)
        today = user_today(user)
        as_of = as_of_date or today
        self.validation_service.validate_schedule_date(as_of)

        life_end = habit.end_date or as_of
        life_from = habit.start_date
        scheduled, status_by_date, _ = self._load_context(
            user, habit, life_from, max(as_of, life_end)
        )
        streak_days = streak_length_backward(scheduled, status_by_date, as_of, today)
        return StreakCountResponse(
            habit_id=habit.id,
            as_of_date=as_of,
            streak_days=streak_days,
        )

    def get_longest_streak(self, habit_id: int, token: str) -> LongestStreakResponse:
        user, habit = self._get_habit(habit_id, token)
        today = user_today(user)
        life_end = habit.end_date or today
        scheduled, status_by_date, _ = self._load_context(
            user, habit, habit.start_date, life_end
        )
        longest, started, ended = longest_streak_segment(scheduled, status_by_date)
        return LongestStreakResponse(
            habit_id=habit.id,
            longest_streak_days=longest,
            started_on=started,
            ended_on=ended,
        )

    def get_streak_at_date(
        self,
        habit_id: int,
        token: str,
        as_of_date: date,
    ) -> StreakCountResponse:
        return self.get_current_streak(habit_id, token, as_of_date)

    def get_streak_history(
        self,
        habit_id: int,
        token: str,
        from_date: date | None,
        to_date: date | None,
    ) -> StreakHistoryResponse:
        user, habit = self._get_habit(habit_id, token)
        if from_date is None or to_date is None:
            from_date, to_date = self._default_range(user, habit)

        scheduled, status_by_date, today = self._load_context(
            user, habit, from_date, to_date
        )
        points = history_series(from_date, to_date, scheduled, status_by_date, today)
        return StreakHistoryResponse(
            habit_id=habit.id,
            from_date=from_date,
            to_date=to_date,
            points=points,
        )

    def get_completion_rate(
        self,
        habit_id: int,
        token: str,
        from_date: date | None,
        to_date: date | None,
    ) -> CompletionRateResponse:
        user, habit = self._get_habit(habit_id, token)
        if from_date is None or to_date is None:
            from_date, to_date = self._default_range(user, habit)

        scheduled, status_by_date, _ = self._load_context(
            user, habit, from_date, to_date
        )
        scheduled_count, successful, rate = completion_rate(scheduled, status_by_date)
        return CompletionRateResponse(
            habit_id=habit.id,
            from_date=from_date,
            to_date=to_date,
            scheduled_days=scheduled_count,
            successful_days=successful,
            rate=rate,
        )

    def get_consistency_score(
        self,
        habit_id: int,
        token: str,
        from_date: date | None,
        to_date: date | None,
    ) -> ConsistencyScoreResponse:
        user, habit = self._get_habit(habit_id, token)
        if from_date is None or to_date is None:
            from_date, to_date = self._default_range(user, habit)

        scheduled, status_by_date, today = self._load_context(
            user, habit, from_date, to_date
        )
        scheduled_count, successful, rate = completion_rate(scheduled, status_by_date)
        streak_at_end = streak_length_backward(scheduled, status_by_date, to_date, today)
        score = consistency_score(scheduled_count, rate, streak_at_end)
        return ConsistencyScoreResponse(
            habit_id=habit.id,
            from_date=from_date,
            to_date=to_date,
            score=score,
            completion_rate=rate,
            current_streak_at_end=streak_at_end,
        )

    def get_weekly_success_rate(
        self,
        habit_id: int,
        token: str,
        week_start: date,
    ) -> WeeklySuccessRateResponse:
        user, habit = self._get_habit(habit_id, token)
        self.validation_service.validate_schedule_date(week_start)
        first_dow = self._first_day_of_week(user.id)
        start, end = week_bounds(week_start, first_dow)

        scheduled, status_by_date, _ = self._load_context(user, habit, start, end)
        scheduled_count, successful, rate = completion_rate(scheduled, status_by_date)
        return WeeklySuccessRateResponse(
            habit_id=habit.id,
            week_start=start,
            week_end=end,
            scheduled_days=scheduled_count,
            successful_days=successful,
            rate=rate,
        )


def get_streak_service(
    db: Session = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> StreakService:
    return StreakService(db, user_service, validation_service)
