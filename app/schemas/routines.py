from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class RoutineCreate(BaseModel):
    name: str
    habit_ids: str


class RoutineUpdate(BaseModel):
    name: Optional[str] = None
    habit_ids: Optional[str] = None


class RoutineOut(BaseModel):
    id: int
    user_id: int
    name: str
    habit_ids: str
    created_at: datetime
