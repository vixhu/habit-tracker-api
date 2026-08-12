from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class HabitCompletionCreate(BaseModel):

    habit_id: int
    user_id: Optional[int] = None
    completion_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")

class HabitCompletionOut(BaseModel):

    id: int
    habit_id: int
    user_id: int
    completion_date: str
    completed_at: datetime
