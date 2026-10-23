from datetime import date
from datetime import datetime
from pydantic import BaseModel

class HabitCompletionCreate(BaseModel):
    habit_id : int
    completed_at : datetime
    value : int
    source : str
    
class HabitCompletionUpdate(BaseModel):
    id : int
    user_id : int
    habit_id : int
    completed_at : datetime
    value : int
    source : str

class HabitCompletionResponse(BaseModel):
    id : int
    user_id : int
    habit_id : int
    completion_date : date
    completed_at : datetime
    value : float
    notes : str | None = None
    source : str