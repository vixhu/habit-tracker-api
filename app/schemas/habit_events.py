from datetime import datetime

from pydantic import BaseModel, Field


class MissReasonUpdate(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class HabitMissResponse(BaseModel):
    id: int
    habit_id: int
    missed_at: datetime
    reason: str | None = None
