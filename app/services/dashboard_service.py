from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time, timedelta, timezone

from fastapi import Depends, HTTPException

from app.d1 import fetch_all, fetch_one, placeholders
from app.schemas.dashboard import (
    AtRiskHabitItem,
    AtRiskHabitsResponse,
    DailyHabitsStreakResponse,
    DailyHabitStreakItem,
    DashboardHabitItem,
    DashboardHighlights,
    RecentActivityItem,
    RecentActivityResponse,
    TodayCompletionsSummary,
    TodayDashboardResponse,
    UpcomingHabitItem,
    UpcomingHabitsResponse,
    WeeklyAggregateSummary,
    WeeklyDashboardResponse,
    WeeklyDaySummary,
    WeeklyHabitSummary,
)
from app.schemas.streaks import DayStatus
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
    habits: list
    schedules_by_habit: dict
    completions: dict
    skipped: set
    missed: set

    def schedule_weekdays_for(self, habit_id: int) -> set[int]:
        return schedule_weekdays(self.schedules_by_habit, habit_id)

    def is_scheduled_on_date(self, habit, day: date) -> bool:
        return is_scheduled_on_date(habit, self.schedule_weekdays_for(habit.id), day)

    def day_status(self, habit, day: date) -> InternalDayStatus:
        return day_status_for_habit(
            habit,
            day,
            today=self.today,
            completions=self.completions,
            skipped=self.skipped,
            missed=self.missed,
            schedule_weekdays=self.schedule_weekdays_for(habit.id),
        )

    def current_streak(self, habit, as_of: date) -> int:
        weekdays = self.schedule_weekdays_for(habit.id)
        life_end = habit.end_date or as_of
        end = max(as_of, life_end) if habit.end_date else as_of
        scheduled = scheduled_dates(habit, weekdays, habit.start_date, end)
        status_by_date = {day: self.day_status(habit, day) for day in scheduled}
        return streak_length_backward(scheduled, status_by_date, as_of, self.today)

    def target_times_on_date(self, habit_id: int, day: date) -> list[time | None]:
        rows = [
            row
            for row in self.schedules_by_habit.get(habit_id, [])
            if row.is_active and row.day_of_week == day.weekday()
        ]
        if not rows:
            return []
        return [row.target_time for row in rows]


class DashboardService:
    def __init__(
        self, db, user_service: UserService, validation_service: ValidationService
    ):
        self.db = db
        self.user_service = user_service
        self.validation_service = validation_service

    async def _get_user(self, token: str):
        return await self.user_service.get_user_from_token(token)

    async def _load_batch_context(
        self, user, habits: list, from_date: date, to_date: date
    ):
        validate_date_range(self.validation_service, from_date, to_date)
        habit_ids = [habit.id for habit in habits]
        schedules = await batch_schedules(self.db, habit_ids)
        completions = await batch_completions(
            self.db, user.id, habit_ids, from_date, to_date
        )
        skipped, missed = await batch_event_dates(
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

    def _summary_for_date(
        self, ctx: BatchContext, day: date
    ) -> TodayCompletionsSummary:
        scheduled = 0
        completed = 0
        skipped = 0
        missed = 0
        pending = 0
        for habit in ctx.habits:
            if not ctx.is_scheduled_on_date(habit, day):
                continue
            scheduled += 1
            status = ctx.day_status(habit, day)
            if status == InternalDayStatus.SUCCESS:
                completed += 1
            elif status == InternalDayStatus.SKIPPED:
                skipped += 1
            elif status == InternalDayStatus.FAILURE:
                missed += 1
            elif status == InternalDayStatus.PENDING:
                pending += 1
        rate = (completed + skipped) / scheduled if scheduled else 0.0
        return TodayCompletionsSummary(
            scheduled=scheduled,
            completed=completed,
            skipped=skipped,
            missed=missed,
            pending=pending,
            completion_rate_today=rate,
        )

    async def _unread_insights_count(self, user_id: int) -> int:
        row = await fetch_one(
            self.db,
            "SELECT COUNT(*) AS total FROM ai_insights WHERE user_id = ? AND is_read = 0",
            (user_id,),
        )
        return int(row["total"]) if row is not None else 0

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

    async def get_todays_dashboard(
        self, token: str, reference_date: date | None = None
    ) -> TodayDashboardResponse:
        user = await self._get_user(token)
        day = self._resolve_date(user, reference_date)
        habits = await active_habits(self.db, user.id)
        streak_from = min((habit.start_date for habit in habits), default=day)
        ctx = await self._load_batch_context(user, habits, streak_from, day)
        summary = self._summary_for_date(ctx, day)
        habit_items: list[DashboardHabitItem] = []
        best_streak = 0
        best_habit_id: int | None = None
        for habit in habits:
            if not ctx.is_scheduled_on_date(habit, day):
                continue
            streak = ctx.current_streak(habit, day)
            if streak > best_streak:
                best_streak = streak
                best_habit_id = habit.id
            status = ctx.day_status(habit, day)
            completion = ctx.completions.get((habit.id, day))
            times = ctx.target_times_on_date(habit.id, day)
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
        first_dow = await first_day_of_week(self.db, user.id)
        week_start, week_end = week_bounds(day, first_dow)
        week_ctx = await self._load_batch_context(user, habits, week_start, week_end)
        weekly_rate = self._weekly_rate_through_date(
            week_ctx, week_start, week_end, day
        )
        highlights = DashboardHighlights(
            best_current_streak=best_streak,
            best_streak_habit_id=best_habit_id,
            weekly_success_rate=weekly_rate,
            unread_insights_count=await self._unread_insights_count(user.id),
        )
        return TodayDashboardResponse(
            date=day,
            summary=summary,
            habits=habit_items,
            highlights=highlights,
        )

    async def get_daily_habit_streaks(
        self, token: str, reference_date: date | None = None
    ) -> DailyHabitsStreakResponse:
        user = await self._get_user(token)
        day = self._resolve_date(user, reference_date)
        habits = await active_habits(self.db, user.id)
        streak_from = min((habit.start_date for habit in habits), default=day)
        ctx = await self._load_batch_context(user, habits, streak_from, day)
        items: list[DailyHabitStreakItem] = []
        for habit in habits:
            scheduled_today = ctx.is_scheduled_on_date(habit, day)
            day_status = None
            if scheduled_today:
                day_status = self._status_to_api(ctx.day_status(habit, day))
            items.append(
                DailyHabitStreakItem(
                    habit_id=habit.id,
                    title=habit.title,
                    current_streak=ctx.current_streak(habit, day),
                    scheduled_today=scheduled_today,
                    day_status=day_status,
                )
            )
        return DailyHabitsStreakResponse(as_of_date=day, items=items)

    async def get_todays_completions_summary(
        self, token: str, reference_date: date | None = None
    ) -> TodayCompletionsSummary:
        user = await self._get_user(token)
        day = self._resolve_date(user, reference_date)
        habits = await active_habits(self.db, user.id)
        ctx = await self._load_batch_context(user, habits, day, day)
        return self._summary_for_date(ctx, day)

    async def get_weekly_dashboard(
        self, token: str, week_start: date | None = None
    ) -> WeeklyDashboardResponse:
        user = await self._get_user(token)
        today = user_today(user)
        anchor = week_start or today
        self.validation_service.validate_schedule_date(anchor)
        first_dow = await first_day_of_week(self.db, user.id)
        start, end = week_bounds(anchor, first_dow)
        habits = await active_habits(self.db, user.id)
        ctx = await self._load_batch_context(user, habits, start, end)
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
            status_by_date = {item: ctx.day_status(habit, item) for item in scheduled}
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

    async def get_upcoming_habits(
        self, token: str, days: int = 7, include_today_pending: bool = True
    ) -> UpcomingHabitsResponse:
        if days < 1:
            raise HTTPException(status_code=400, detail="days must be at least 1")
        user = await self._get_user(token)
        today = user_today(user)
        to_date = today + timedelta(days=days - 1)
        habits = await active_habits(self.db, user.id)
        ctx = await self._load_batch_context(user, habits, today, to_date)
        items: list[UpcomingHabitItem] = []
        current = today
        while current <= to_date:
            for habit in habits:
                if not ctx.is_scheduled_on_date(habit, current):
                    continue
                status = ctx.day_status(habit, current)
                if current == today and not include_today_pending:
                    if status == InternalDayStatus.PENDING:
                        continue
                for target_time in ctx.target_times_on_date(habit.id, current) or [
                    None
                ]:
                    day_status = (
                        self._status_to_api(status) if current == today else None
                    )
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

    async def get_at_risk_habits(
        self, token: str, reference_date: date | None = None
    ) -> AtRiskHabitsResponse:
        user = await self._get_user(token)
        day = self._resolve_date(user, reference_date)
        yesterday = day - timedelta(days=1)
        habits = await active_habits(self.db, user.id)
        streak_from = min((habit.start_date for habit in habits), default=day)
        ctx = await self._load_batch_context(user, habits, streak_from, day)
        items: list[AtRiskHabitItem] = []
        seen: set[tuple[int, str]] = set()

        def add_item(habit, reason: str):
            key = (habit.id, reason)
            if key in seen:
                return
            seen.add(key)
            items.append(
                AtRiskHabitItem(habit_id=habit.id, title=habit.title, reason=reason)
            )

        for habit in habits:
            if ctx.is_scheduled_on_date(habit, day):
                status = ctx.day_status(habit, day)
                streak = ctx.current_streak(habit, day)
                if status == InternalDayStatus.PENDING:
                    add_item(habit, "pending_today")
                    if streak > 0:
                        add_item(habit, "streak_at_risk")
            if ctx.is_scheduled_on_date(habit, yesterday):
                yesterday_status = ctx.day_status(habit, yesterday)
                if yesterday_status == InternalDayStatus.FAILURE:
                    streak_before = ctx.current_streak(habit, yesterday)
                    if streak_before > 0 or ctx.current_streak(habit, day) > 0:
                        add_item(habit, "missed_yesterday")
        return AtRiskHabitsResponse(date=day, items=items)

    async def get_recent_activity(
        self, token: str, limit: int = 10
    ) -> RecentActivityResponse:
        if limit < 1:
            raise HTTPException(status_code=400, detail="limit must be at least 1")
        user = await self._get_user(token)
        habits = await active_habits(self.db, user.id)
        titles = {habit.id: habit.title for habit in habits}
        habit_ids = list(titles.keys())
        activities: list[RecentActivityItem] = []
        if habit_ids:
            marks = placeholders(len(habit_ids))
            completions = await fetch_all(
                self.db,
                f"""
                SELECT * FROM habit_completions
                WHERE user_id = ? AND habit_id IN ({marks})
                ORDER BY completed_at DESC
                LIMIT ?
                """,
                (user.id, *habit_ids, limit),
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
            events = await fetch_all(
                self.db,
                f"""
                SELECT * FROM habit_events
                WHERE user_id = ?
                  AND habit_id IN ({marks})
                  AND event_type IN ('skipped', 'missed')
                ORDER BY event_date DESC
                LIMIT ?
                """,
                (user.id, *habit_ids, limit),
            )
            tz = user_timezone(user)
            for row in events:
                occurred = row.event_date
                if occurred.tzinfo is None:
                    occurred = occurred.replace(tzinfo=timezone.utc)
                local_day = occurred.astimezone(tz).date()
                activities.append(
                    RecentActivityItem(
                        activity_type=row.event_type,
                        habit_id=row.habit_id,
                        habit_title=titles.get(row.habit_id, ""),
                        occurred_at=occurred,
                        activity_date=local_day,
                    )
                )
        activities.sort(key=lambda item: item.occurred_at, reverse=True)
        return RecentActivityResponse(items=activities[:limit])


async def get_dashboard_service(
    db=Depends(get_db),
    user_service: UserService = Depends(get_user_service),
    validation_service: ValidationService = Depends(get_validation_service),
) -> DashboardService:
    return DashboardService(db, user_service, validation_service)
