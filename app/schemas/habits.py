from datetime import date
from pydantic import BaseModel
from pydantic import ConfigDict

class HabitCreate(BaseModel):
    title : str
    description : str 
    start_date : date
    end_date : date 
    frequency_type : str 
    frequency_value : int 
    target_value : int 
    target_unit : str 

class HabitResponse(BaseModel):

    id : int
    user_id : int
    title : str
    description : str | None = None
    start_date : date
    end_date : date | None = None 
    frequency_type : str 
    frequency_value : int 
    target_value : int 
    target_unit : str 
    is_active : int
    is_public : int
    is_archived : int
    is_completed : int
    
class HabitUpdate(BaseModel):
    id : int
    title : str
    description : str | None = None
    start_date : date
    end_date : date | None = None 
    frequency_type : str 
    frequency_value : int 
    target_value : int 
    target_unit : str 
    is_active : int
    is_public : int
    is_archived : int