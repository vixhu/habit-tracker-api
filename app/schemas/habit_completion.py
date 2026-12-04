from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class HabitCompletionCreate(BaseModel):
    habit_id: int
    completed_at: datetime
    value: int
    source: str


class HabitCompletionUpdate(BaseModel):
    id: int
    user_id: int
    habit_id: int
    completed_at: datetime
    value: int
    source: str


class HabitCompletionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    habit_id: int
    completion_date: date
    completed_at: datetime
    value: float
    notes: str | None = None
    source: str
