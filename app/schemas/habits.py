from dateparser import date
from pydantic import BaseModel


class HabitCreate(BaseModel):
    name : str
    description : str
    start_date : date
    end_date : date
    frequency : str
    reminders : list[str]
    tags : list[str]
    color : str
    is_public : bool
    