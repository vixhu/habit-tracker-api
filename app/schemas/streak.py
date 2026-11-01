from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

DayStatus = Literal["success", "failure", "skipped", "not_scheduled", "pending"]


class StreakCountResponse(BaseModel):
    habit_id: int
    as_of_date: date
    streak_days: int


class LongestStreakResponse(BaseModel):
    habit_id: int
    longest_streak_days: int
    started_on: date | None = None
    ended_on: date | None = None


class StreakHistoryPoint(BaseModel):
    date: date
    streak_length: int
    day_status: DayStatus


class StreakHistoryResponse(BaseModel):
    habit_id: int
    from_date: date
    to_date: date
    points: list[StreakHistoryPoint]


class CompletionRateResponse(BaseModel):
    habit_id: int
    from_date: date
    to_date: date
    scheduled_days: int
    successful_days: int
    rate: float = Field(ge=0, le=1)


class ConsistencyScoreResponse(BaseModel):
    habit_id: int
    from_date: date
    to_date: date
    score: int = Field(ge=0, le=100)
    completion_rate: float = Field(ge=0, le=1)
    current_streak_at_end: int


class WeeklySuccessRateResponse(BaseModel):
    habit_id: int
    week_start: date
    week_end: date
    scheduled_days: int
    successful_days: int
    rate: float = Field(ge=0, le=1)
