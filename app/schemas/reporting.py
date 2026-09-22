from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.habit_completions import HabitCompletionOut
from app.schemas.habits import HabitOut


class Progress(BaseModel):
    done_count: int
    target_count: int
    quantity_logged: Optional[float] = None
    quantity_target: Optional[float] = None


class TodayHabit(HabitOut):
    model_config = ConfigDict(extra="ignore")
    today_completion: Optional[HabitCompletionOut] = None
    due: bool
    progress: Progress
    routine_name: Optional[str] = None


class TodaySlot(BaseModel):
    time_slot: str
    habits: list[TodayHabit]


class TodayTotals(BaseModel):
    due: int
    done: int
    skipped: int
    partial: int


class TodayResponse(BaseModel):
    date: str
    slots: list[TodaySlot]
    totals: TodayTotals


class DashboardDay(BaseModel):
    date: str
    due: int
    done: int
    skipped: int
    mood: Optional[int] = None
    energy: Optional[int] = None


class DashboardHabit(BaseModel):
    id: int
    name: str
    rate: float
    streak: int
    color: Optional[str] = None
    icon: Optional[str] = None


class DashboardSummary(BaseModel):
    days: int
    completion_rate: float
    current_streak: int
    best_streak: int
    done_count: int
    due_count: int
    mood_avg: Optional[float] = None
    energy_avg: Optional[float] = None
    by_day: list[DashboardDay]
    habits: list[DashboardHabit]


class HeatmapDay(BaseModel):
    date: str
    status: str
    quantity_logged: Optional[float] = None


class QuantityPoint(BaseModel):
    date: str
    value: float


class HabitAnalytics(BaseModel):
    habit: HabitOut
    current_streak: int
    best_streak: int
    rate_7: float
    rate_30: float
    rate_90: float
    heatmap: list[HeatmapDay]
    quantity: list[QuantityPoint]
