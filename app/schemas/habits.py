from datetime import date
from pydantic import BaseModel

class HabitCreate(BaseModel):
    title : str
    description : str 
    start_date : date
    end_date : date 
    frequency_type : str 
    frequency_value : int 
    target_value : int 
    target_unit : str 
