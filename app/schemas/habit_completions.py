from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class HabitCompletionCreate(BaseModel):
    habit_id: int
    completion_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    status: str = Field(default="done")
    quantity_logged: Optional[float] = None
    journal_entry: Optional[str] = None


class HabitCompletionOut(BaseModel):
    id: int
    habit_id: int
    user_id: int
    completion_date: str
    status: str
    quantity_logged: Optional[float] = None
    journal_entry: Optional[str] = None
    completed_at: datetime
