from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.streak import DayStatus

AtRiskReason = Literal["pending_today", "missed_yesterday", "streak_at_risk"]
ActivityType = Literal["completed", "skipped", "missed"]


class DashboardHabitItem(BaseModel):
    habit_id: int
    title: str
    target_time: time | None = None
    day_status: DayStatus
    current_streak: int
    completion_id: int | None = None
    value: float | None = None


class TodaysCompletionsSummary(BaseModel):
    scheduled: int
    completed: int
    skipped: int
    missed: int
    pending: int
    completion_rate_today: float = Field(ge=0, le=1)


class DashboardHighlights(BaseModel):
    best_current_streak: int
    best_streak_habit_id: int | None = None
    weekly_success_rate: float = Field(ge=0, le=1)
    unread_insights_count: int


class TodaysDashboardResponse(BaseModel):
    date: date
    summary: TodaysCompletionsSummary
    habits: list[DashboardHabitItem]
    highlights: DashboardHighlights


class DailyHabitStreakItem(BaseModel):
    habit_id: int
    title: str
    current_streak: int
    scheduled_today: bool
    day_status: DayStatus | None = None


class DailyHabitsStreakResponse(BaseModel):
    as_of_date: date
    items: list[DailyHabitStreakItem]


class WeeklyDaySummary(BaseModel):
    date: date
    scheduled: int
    successful: int
    rate: float = Field(ge=0, le=1)


class WeeklyAggregateSummary(BaseModel):
    scheduled: int
    successful: int
    rate: float = Field(ge=0, le=1)


class WeeklyHabitSummary(BaseModel):
    habit_id: int
    title: str
    scheduled_days: int
    successful_days: int
    rate: float = Field(ge=0, le=1)


class WeeklyDashboardResponse(BaseModel):
    week_start: date
    week_end: date
    aggregate: WeeklyAggregateSummary
    days: list[WeeklyDaySummary]
    by_habit: list[WeeklyHabitSummary]


class UpcomingHabitItem(BaseModel):
    habit_id: int
    title: str
    scheduled_date: date
    target_time: time | None = None
    day_status: DayStatus | None = None


class UpcomingHabitsResponse(BaseModel):
    from_date: date
    to_date: date
    items: list[UpcomingHabitItem]


class AtRiskHabitItem(BaseModel):
    habit_id: int
    title: str
    reason: AtRiskReason


class AtRiskHabitsResponse(BaseModel):
    date: date
    items: list[AtRiskHabitItem]


class RecentActivityItem(BaseModel):
    activity_type: ActivityType
    habit_id: int
    habit_title: str
    occurred_at: datetime
    activity_date: date


class RecentActivityResponse(BaseModel):
    items: list[RecentActivityItem]
