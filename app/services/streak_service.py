from __future__ import annotations

from datetime import date, timedelta

from fastapi import Depends, HTTPException

from app.d1 import fetch_one
from app.schemas.streaks import (
    CompletionRateResponse,
    ConsistencyScoreResponse,
    LongestStreakResponse,
    StreakCountResponse,
    StreakHistoryResponse,
    WeeklySuccessRateResponse,
)
from app.services.habit_day_utils import (
    batch_completions,
    batch_event_dates,
    batch_schedules,
    build_status_map_for_habit,
    first_day_of_week,
    schedule_weekdays,
    validate_date_range,
)
from app.services.streak_calculator import (
    completion_rate,
    consistency_score,
    history_series,
    longest_streak_segment,
    scheduled_dates,
    streak_length_backward,
    user_today,
    week_bounds,
)
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service
from database import get_db

DEFAULT_RANGE_DAYS = 30

from app.services.streak_calculator import (  # noqa: E402,F401
    InternalDayStatus,
    day_status_for_date,
    is_streak_success,
    user_timezone,
)


class StreakService:
    def __init__(
        self, db, user_service: UserService, validation_service: ValidationService
    ):
        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service

    async def _get_user(self, token: str):
        return await self.user_service.get_user_from_token(token)

    async def _get_habit(self, habit_id: int, token: str):
        user = await self._get_user(token)
        habit = await fetch_one(
            self.db,
            "SELECT * FROM habits WHERE id = ? AND user_id = ?",
            (habit_id, user.id),
        )
        if habit is None:
            raise HTTPException(status_code=404, detail="Habit not found")
        return user, habit

    async def _first_day_of_week(self, user_id: int) -> int:
        return await first_day_of_week(self.db, user_id)

    async def _load_context(self, user, habit, from_date: date, to_date: date):
        validate_date_range(self.validation_service, from_date, to_date)
        schedules = await batch_schedules(self.db, [habit.id])
        weekdays = schedule_weekdays(schedules, habit.id)
        scheduled = scheduled_dates(habit, weekdays, from_date, to_date)
        completions = await batch_completions(
            self.db, user.id, [habit.id], from_date, to_date
        )
        skipped, missed = await batch_event_dates(
            self.db, user, [habit.id], from_date, to_date
        )
        today = user_today(user)
        status_by_date = build_status_map_for_habit(
            habit,
            weekdays,
            from_date,
            to_date,
            today,
            completions,
            skipped,
            missed,
        )
        return scheduled, status_by_date, today

    def _default_range(self, user, habit) -> tuple[date, date]:
        today = user_today(user)
        from_date = today - timedelta(days=DEFAULT_RANGE_DAYS - 1)
        habit_start = habit.start_date
        if from_date < habit_start:
            from_date = habit_start
        return from_date, today

    async def get_current_streak(
        self, habit_id: int, token: str, as_of_date: date | None = None
    ) -> StreakCountResponse:
        user, habit = await self._get_habit(habit_id, token)
        today = user_today(user)
        as_of = as_of_date or today
        self.validation_service.validate_schedule_date(as_of)
        life_end = habit.end_date or as_of
        scheduled, status_by_date, _ = await self._load_context(
            user, habit, habit.start_date, max(as_of, life_end)
        )
        streak_days = streak_length_backward(scheduled, status_by_date, as_of, today)
        return StreakCountResponse(
            habit_id=habit.id,
            as_of_date=as_of,
            streak_days=streak_days,
        )

    async def get_longest_streak(
        self, habit_id: int, token: str
    ) -> LongestStreakResponse:
        user, habit = await self._get_habit(habit_id, token)
        today = user_today(user)
        life_end = habit.end_date or today
        scheduled, status_by_date, _ = await self._load_context(
            user, habit, habit.start_date, life_end
        )
        longest, started, ended = longest_streak_segment(scheduled, status_by_date)
        return LongestStreakResponse(
            habit_id=habit.id,
            longest_streak_days=longest,
            started_on=started,
            ended_on=ended,
        )

    async def get_streak_at_date(
        self, habit_id: int, token: str, as_of_date: date
    ) -> StreakCountResponse:
        return await self.get_current_streak(habit_id, token, as_of_date)

    async def get_streak_history(
        self,
        habit_id: int,
        token: str,
        from_date: date | None,
        to_date: date | None,
    ) -> StreakHistoryResponse:
        user, habit = await self._get_habit(habit_id, token)
        if from_date is None or to_date is None:
            from_date, to_date = self._default_range(user, habit)
        scheduled, status_by_date, today = await self._load_context(
            user, habit, from_date, to_date
        )
        points = history_series(from_date, to_date, scheduled, status_by_date, today)
        return StreakHistoryResponse(
            habit_id=habit.id,
            from_date=from_date,
            to_date=to_date,
            points=points,
        )

    async def get_completion_rate(
        self,
        habit_id: int,
        token: str,
        from_date: date | None,
        to_date: date | None,
    ) -> CompletionRateResponse:
        user, habit = await self._get_habit(habit_id, token)
        if from_date is None or to_date is None:
            from_date, to_date = self._default_range(user, habit)
        scheduled, status_by_date, _ = await self._load_context(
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

    async def get_consistency_score(
        self,
        habit_id: int,
        token: str,
        from_date: date | None,
        to_date: date | None,
    ) -> ConsistencyScoreResponse:
        user, habit = await self._get_habit(habit_id, token)
        if from_date is None or to_date is None:
            from_date, to_date = self._default_range(user, habit)
        scheduled, status_by_date, today = await self._load_context(
            user, habit, from_date, to_date
        )
        scheduled_count, _, rate = completion_rate(scheduled, status_by_date)
        streak_at_end = streak_length_backward(
            scheduled, status_by_date, to_date, today
        )
        score = consistency_score(scheduled_count, rate, streak_at_end)
        return ConsistencyScoreResponse(
            habit_id=habit.id,
            from_date=from_date,
            to_date=to_date,
            score=score,
            completion_rate=rate,
            current_streak_at_end=streak_at_end,
        )

    async def get_weekly_success_rate(
        self, habit_id: int, token: str, week_start: date
    ) -> WeeklySuccessRateResponse:
        user, habit = await self._get_habit(habit_id, token)
        self.validation_service.validate_schedule_date(week_start)
        first_dow = await self._first_day_of_week(user.id)
        start, end = week_bounds(week_start, first_dow)
        scheduled, status_by_date, _ = await self._load_context(user, habit, start, end)
        scheduled_count, successful, rate = completion_rate(scheduled, status_by_date)
        return WeeklySuccessRateResponse(
            habit_id=habit.id,
            week_start=start,
            week_end=end,
            scheduled_days=scheduled_count,
            successful_days=successful,
            rate=rate,
        )


async def get_streak_service(
    db=Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> StreakService:
    return StreakService(db, user_service, validation_service)
