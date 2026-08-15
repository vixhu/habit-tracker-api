from typing import Optional
from datetime import datetime
from pydantic import BaseModel

class MilestoneCreate(BaseModel):
    habit_id: Optional[int] = None
    milestone_type: str

class MilestoneOut(BaseModel):
    id: int
    user_id: int
    habit_id: Optional[int]
    milestone_type: str
    achieved_at: datetime
