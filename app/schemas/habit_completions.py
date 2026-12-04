from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class HabitCompletionCreate(BaseModel):
    habit_id: int = Field(gt=0)
    completed_at: datetime
    value: int = Field(ge=0)
    source: str = Field(min_length=1, max_length=50)


class HabitCompletionUpdate(BaseModel):
    id: int
    user_id: int
    habit_id: int
    completed_at: datetime
    value: int = Field(ge=0)
    source: str = Field(min_length=1, max_length=50)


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
