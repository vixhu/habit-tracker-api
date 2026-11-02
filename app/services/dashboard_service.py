from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.ai_insights import AIInsight
from app.models.habit_completions import HabitCompletion
from app.models.habit_events import HabitEvent
from app.models.habit_schedules import HabitSchedule
from app.models.habits import Habit
from app.schemas.dashboard import (
    AtRiskHabitItem,
    AtRiskHabitsResponse,
    DailyHabitsStreakResponse,
    DailyHabitStreakItem,
    DashboardHabitItem,
    DashboardHighlights,
    RecentActivityItem,
    RecentActivityResponse,
    TodaysCompletionsSummary,
    TodaysDashboardResponse,
    UpcomingHabitItem,
    UpcomingHabitsResponse,
    WeeklyAggregateSummary,
    WeeklyDashboardResponse,
    WeeklyDaySummary,
    WeeklyHabitSummary,
)
from app.schemas.streak import DayStatus
from app.services.habit_day_utils import (
    active_habits,
    batch_completions,
    batch_event_dates,
    batch_schedules,
    day_status_for_habit,
    first_day_of_week,
    is_scheduled_on_date,
    schedule_weekdays,
    validate_date_range,
)
from app.services.streak_calculator import (
    InternalDayStatus,
    completion_rate,
    is_streak_success,
    scheduled_dates,
    streak_length_backward,
    user_timezone,
    user_today,
    week_bounds,
)
from app.services.user_service import UserService, get_user_service
from app.services.validation_service import ValidationService, get_validation_service
from database import get_db


@dataclass
class BatchContext:
    user: object
    today: date
    habits: list[Habit]
    schedules_by_habit: dict[int, list[HabitSchedule]]
    completions: dict[tuple[int, date], HabitCompletion]
    skipped: set[tuple[int, date]]
    missed: set[tuple[int, date]]

    def schedule_weekdays_for(self, habit_id: int) -> set[int]:
        return schedule_weekdays(self.schedules_by_habit, habit_id)

    def is_scheduled_on_date(self, habit: Habit, d: date) -> bool:
        return is_scheduled_on_date(habit, self.schedule_weekdays_for(habit.id), d)

    def day_status(self, habit: Habit, d: date) -> InternalDayStatus:
        return day_status_for_habit(
            habit,
            d,
            today=self.today,
            completions=self.completions,
            skipped=self.skipped,
            missed=self.missed,
            schedule_weekdays=self.schedule_weekdays_for(habit.id),
        )

    def current_streak(self, habit: Habit, as_of: date) -> int:
        weekdays = self.schedule_weekdays_for(habit.id)
        life_end = habit.end_date or as_of
        end = max(as_of, life_end) if habit.end_date else as_of
        scheduled = scheduled_dates(habit, weekdays, habit.start_date, end)
        status_by_date: dict[date, InternalDayStatus] = {}
        for d in scheduled:
            status_by_date[d] = self.day_status(habit, d)
        return streak_length_backward(scheduled, status_by_date, as_of, self.today)

    def target_times_on_date(self, habit_id: int, d: date) -> list[time | None]:
        rows = [
            row
            for row in self.schedules_by_habit.get(habit_id, [])
            if row.is_active and row.day_of_week == d.weekday()
        ]
        if not rows:
            return []
        return [row.target_time for row in rows]


class DashboardService:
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

    def _load_batch_context(
        self,
        user,
        habits: list[Habit],
        from_date: date,
        to_date: date,
    ) -> BatchContext:
        validate_date_range(self.validation_service, from_date, to_date)

        habit_ids = [h.id for h in habits]
        schedules = batch_schedules(self.db, habit_ids)
        completions = batch_completions(self.db, user.id, habit_ids, from_date, to_date)
        skipped, missed = batch_event_dates(
            self.db, user, habit_ids, from_date, to_date
        )
        return BatchContext(
            user=user,
            today=user_today(user),
            habits=habits,
            schedules_by_habit=schedules,
            completions=completions,
            skipped=skipped,
            missed=missed,
        )

    def _resolve_date(self, user, reference: date | None) -> date:
        if reference is None:
            return user_today(user)
        self.validation_service.validate_schedule_date(reference)
        return reference

    def _summary_for_date(self, ctx: BatchContext, d: date) -> TodaysCompletionsSummary:
        scheduled = 0
        completed = 0
        skipped = 0
        missed = 0
        pending = 0
        for habit in ctx.habits:
            if not ctx.is_scheduled_on_date(habit, d):
                continue
            scheduled += 1
            status = ctx.day_status(habit, d)
            if status == InternalDayStatus.SUCCESS:
                completed += 1
            elif status == InternalDayStatus.SKIPPED:
                skipped += 1
            elif status == InternalDayStatus.FAILURE:
                missed += 1
            elif status == InternalDayStatus.PENDING:
                pending += 1
        rate = (completed + skipped) / scheduled if scheduled else 0.0
        return TodaysCompletionsSummary(
            scheduled=scheduled,
            completed=completed,
            skipped=skipped,
            missed=missed,
            pending=pending,
            completion_rate_today=rate,
        )

    def _unread_insights_count(self, user_id: int) -> int:
        return (
            self.db.query(AIInsight)
            .filter(AIInsight.user_id == user_id, AIInsight.is_read == False)
            .count()
        )

    def _weekly_rate_through_date(
        self, ctx: BatchContext, week_start: date, week_end: date, through: date
    ) -> float:
        end = min(week_end, through)
        if end < week_start:
            return 0.0
        total_scheduled = 0
        total_success = 0
        current = week_start
        while current <= end:
            for habit in ctx.habits:
                if not ctx.is_scheduled_on_date(habit, current):
                    continue
                total_scheduled += 1
                if is_streak_success(ctx.day_status(habit, current)):
                    total_success += 1
            current += timedelta(days=1)
        return total_success / total_scheduled if total_scheduled else 0.0

    def _status_to_api(self, status: InternalDayStatus) -> DayStatus:
        return status.value  # type: ignore[return-value]

    def get_todays_dashboard(
        self, token: str, reference_date: date | None = None
    ) -> TodaysDashboardResponse:
        user = self._get_user(token)
        d = self._resolve_date(user, reference_date)
        habits = active_habits(self.db, user.id)
        streak_from = min((h.start_date for h in habits), default=d)
        ctx = self._load_batch_context(user, habits, streak_from, d)

        summary = self._summary_for_date(ctx, d)
        habit_items: list[DashboardHabitItem] = []
        best_streak = 0
        best_habit_id: int | None = None

        for habit in habits:
            if not ctx.is_scheduled_on_date(habit, d):
                continue
            streak = ctx.current_streak(habit, d)
            if streak > best_streak:
                best_streak = streak
                best_habit_id = habit.id
            status = ctx.day_status(habit, d)
            completion = ctx.completions.get((habit.id, d))
            times = ctx.target_times_on_date(habit.id, d)
            target_time = times[0] if times else None
            habit_items.append(
                DashboardHabitItem(
                    habit_id=habit.id,
                    title=habit.title,
                    target_time=target_time,
                    day_status=self._status_to_api(status),
                    current_streak=streak,
                    completion_id=completion.id if completion else None,
                    value=float(completion.value) if completion else None,
                )
            )

        first_dow = first_day_of_week(self.db, user.id)
        week_start, week_end = week_bounds(d, first_dow)
        week_ctx = self._load_batch_context(user, habits, week_start, week_end)
        weekly_rate = self._weekly_rate_through_date(week_ctx, week_start, week_end, d)

        highlights = DashboardHighlights(
            best_current_streak=best_streak,
            best_streak_habit_id=best_habit_id,
            weekly_success_rate=weekly_rate,
            unread_insights_count=self._unread_insights_count(user.id),
        )
        return TodaysDashboardResponse(
            date=d,
            summary=summary,
            habits=habit_items,
            highlights=highlights,
        )

    def get_daily_habits_streak(
        self, token: str, reference_date: date | None = None
    ) -> DailyHabitsStreakResponse:
        user = self._get_user(token)
        d = self._resolve_date(user, reference_date)
        habits = active_habits(self.db, user.id)
        streak_from = min((h.start_date for h in habits), default=d)
        ctx = self._load_batch_context(user, habits, streak_from, d)

        items: list[DailyHabitStreakItem] = []
        for habit in habits:
            scheduled_today = ctx.is_scheduled_on_date(habit, d)
            day_status: DayStatus | None = None
            if scheduled_today:
                day_status = self._status_to_api(ctx.day_status(habit, d))
            items.append(
                DailyHabitStreakItem(
                    habit_id=habit.id,
                    title=habit.title,
                    current_streak=ctx.current_streak(habit, d),
                    scheduled_today=scheduled_today,
                    day_status=day_status,
                )
            )
        return DailyHabitsStreakResponse(as_of_date=d, items=items)

    def get_todays_completions_summary(
        self, token: str, reference_date: date | None = None
    ) -> TodaysCompletionsSummary:
        user = self._get_user(token)
        d = self._resolve_date(user, reference_date)
        habits = active_habits(self.db, user.id)
        ctx = self._load_batch_context(user, habits, d, d)
        return self._summary_for_date(ctx, d)

    def get_weekly_dashboard(
        self, token: str, week_start: date | None = None
    ) -> WeeklyDashboardResponse:
        user = self._get_user(token)
        today = user_today(user)
        anchor = week_start or today
        self.validation_service.validate_schedule_date(anchor)
        first_dow = first_day_of_week(self.db, user.id)
        start, end = week_bounds(anchor, first_dow)

        habits = active_habits(self.db, user.id)
        ctx = self._load_batch_context(user, habits, start, end)

        days: list[WeeklyDaySummary] = []
        agg_scheduled = 0
        agg_success = 0
        current = start
        while current <= end:
            day_summary = self._summary_for_date(ctx, current)
            days.append(
                WeeklyDaySummary(
                    date=current,
                    scheduled=day_summary.scheduled,
                    successful=day_summary.completed + day_summary.skipped,
                    rate=day_summary.completion_rate_today,
                )
            )
            agg_scheduled += day_summary.scheduled
            agg_success += day_summary.completed + day_summary.skipped
            current += timedelta(days=1)

        aggregate = WeeklyAggregateSummary(
            scheduled=agg_scheduled,
            successful=agg_success,
            rate=agg_success / agg_scheduled if agg_scheduled else 0.0,
        )

        by_habit: list[WeeklyHabitSummary] = []
        for habit in habits:
            weekdays = ctx.schedule_weekdays_for(habit.id)
            scheduled = scheduled_dates(habit, weekdays, start, end)
            status_by_date = {day: ctx.day_status(habit, day) for day in scheduled}
            scheduled_count, successful, rate = completion_rate(
                scheduled, status_by_date
            )
            if scheduled_count == 0:
                continue
            by_habit.append(
                WeeklyHabitSummary(
                    habit_id=habit.id,
                    title=habit.title,
                    scheduled_days=scheduled_count,
                    successful_days=successful,
                    rate=rate,
                )
            )

        return WeeklyDashboardResponse(
            week_start=start,
            week_end=end,
            aggregate=aggregate,
            days=days,
            by_habit=by_habit,
        )

    def get_upcoming_habits(
        self,
        token: str,
        days: int = 7,
        include_today_pending: bool = True,
    ) -> UpcomingHabitsResponse:
        if days < 1:
            raise HTTPException(status_code=400, detail="days must be at least 1")

        user = self._get_user(token)
        today = user_today(user)
        to_date = today + timedelta(days=days - 1)
        habits = active_habits(self.db, user.id)
        ctx = self._load_batch_context(user, habits, today, to_date)

        items: list[UpcomingHabitItem] = []
        current = today
        while current <= to_date:
            for habit in habits:
                if not ctx.is_scheduled_on_date(habit, current):
                    continue
                status = ctx.day_status(habit, current)
                if current == today and not include_today_pending:
                    if status in (
                        InternalDayStatus.SUCCESS,
                        InternalDayStatus.SKIPPED,
                        InternalDayStatus.FAILURE,
                    ):
                        pass
                    elif status == InternalDayStatus.PENDING:
                        continue
                for target_time in ctx.target_times_on_date(habit.id, current) or [
                    None
                ]:
                    day_status: DayStatus | None = None
                    if current == today:
                        day_status = self._status_to_api(status)
                    items.append(
                        UpcomingHabitItem(
                            habit_id=habit.id,
                            title=habit.title,
                            scheduled_date=current,
                            target_time=target_time,
                            day_status=day_status,
                        )
                    )
            current += timedelta(days=1)

        items.sort(
            key=lambda item: (
                item.scheduled_date,
                item.target_time or time.min,
                item.habit_id,
            )
        )
        return UpcomingHabitsResponse(from_date=today, to_date=to_date, items=items)

    def get_at_risk_habits(
        self, token: str, reference_date: date | None = None
    ) -> AtRiskHabitsResponse:
        user = self._get_user(token)
        d = self._resolve_date(user, reference_date)
        yesterday = d - timedelta(days=1)
        habits = active_habits(self.db, user.id)
        streak_from = min((h.start_date for h in habits), default=d)
        ctx = self._load_batch_context(user, habits, streak_from, d)

        items: list[AtRiskHabitItem] = []
        seen: set[tuple[int, str]] = set()

        def add_item(habit: Habit, reason: str):
            key = (habit.id, reason)
            if key in seen:
                return
            seen.add(key)
            items.append(
                AtRiskHabitItem(habit_id=habit.id, title=habit.title, reason=reason)  # type: ignore[arg-type]
            )

        for habit in habits:
            if ctx.is_scheduled_on_date(habit, d):
                status = ctx.day_status(habit, d)
                streak = ctx.current_streak(habit, d)
                if status == InternalDayStatus.PENDING:
                    add_item(habit, "pending_today")
                    if streak > 0:
                        add_item(habit, "streak_at_risk")
            if ctx.is_scheduled_on_date(habit, yesterday):
                y_status = ctx.day_status(habit, yesterday)
                if y_status == InternalDayStatus.FAILURE:
                    streak_before = ctx.current_streak(habit, yesterday)
                    if streak_before > 0 or ctx.current_streak(habit, d) > 0:
                        add_item(habit, "missed_yesterday")

        return AtRiskHabitsResponse(date=d, items=items)

    def get_recent_activity(
        self, token: str, limit: int = 10
    ) -> RecentActivityResponse:
        if limit < 1:
            raise HTTPException(status_code=400, detail="limit must be at least 1")

        user = self._get_user(token)
        habits = active_habits(self.db, user.id)
        titles = {h.id: h.title for h in habits}
        habit_ids = list(titles.keys())

        activities: list[RecentActivityItem] = []
        if habit_ids:
            completions = (
                self.db.query(HabitCompletion)
                .filter(
                    HabitCompletion.user_id == user.id,
                    HabitCompletion.habit_id.in_(habit_ids),
                )
                .order_by(HabitCompletion.completed_at.desc())
                .limit(limit)
                .all()
            )
            for row in completions:
                activities.append(
                    RecentActivityItem(
                        activity_type="completed",
                        habit_id=row.habit_id,
                        habit_title=titles.get(row.habit_id, ""),
                        occurred_at=row.completed_at,
                        activity_date=row.completion_date,
                    )
                )

            events = (
                self.db.query(HabitEvent)
                .filter(
                    HabitEvent.user_id == user.id,
                    HabitEvent.habit_id.in_(habit_ids),
                    HabitEvent.event_type.in_(["skipped", "missed"]),
                )
                .order_by(HabitEvent.event_date.desc())
                .limit(limit)
                .all()
            )
            tz = user_timezone(user)
            for row in events:
                occurred = row.event_date
                if occurred.tzinfo is None:
                    occurred = occurred.replace(tzinfo=timezone.utc)
                local_day = occurred.astimezone(tz).date()
                activities.append(
                    RecentActivityItem(
                        activity_type=row.event_type,  # type: ignore[arg-type]
                        habit_id=row.habit_id,
                        habit_title=titles.get(row.habit_id, ""),
                        occurred_at=occurred,
                        activity_date=local_day,
                    )
                )

        activities.sort(key=lambda a: a.occurred_at, reverse=True)
        return RecentActivityResponse(items=activities[:limit])


def get_dashboard_service(
    db: Session = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> DashboardService:
    return DashboardService(db, user_service, validation_service)
