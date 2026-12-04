from __future__ import annotations

from datetime import date, timedelta

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.habits import Habit
from app.schemas.streak import (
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

# Re-export calculator symbols for existing imports from streak_service.
from app.services.streak_calculator import (  # noqa: E402,F401
    InternalDayStatus,
    day_status_for_date,
    is_streak_success,
    user_timezone,
)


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
        return self.user_service.get_user_from_token(token)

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
        return first_day_of_week(self.db, user_id)

    def _load_context(
        self,
        user,
        habit: Habit,
        from_date: date,
        to_date: date,
    ):
        validate_date_range(self.validation_service, from_date, to_date)

        schedules = batch_schedules(self.db, [habit.id])
        weekdays = schedule_weekdays(schedules, habit.id)
        scheduled = scheduled_dates(habit, weekdays, from_date, to_date)

        completions = batch_completions(
            self.db, user.id, [habit.id], from_date, to_date
        )
        skipped, missed = batch_event_dates(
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
