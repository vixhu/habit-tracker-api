from datetime import date

from pydantic import BaseModel, ConfigDict


class HabitCreate(BaseModel):
    title: str
    description: str
    start_date: date
    end_date: date
    frequency_type: str
    frequency_value: int
    target_value: int
    target_unit: str


class HabitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    description: str | None = None
    start_date: date
    end_date: date | None = None
    frequency_type: str
    frequency_value: int
    target_value: int
    target_unit: str
    is_active: bool
    is_public: bool
    is_archived: bool
    is_completed: bool


class HabitUpdate(BaseModel):
    id: int
    title: str
    description: str | None = None
    start_date: date
    end_date: date | None = None
    frequency_type: str
    frequency_value: int
    target_value: int
    target_unit: str
    is_active: bool
    is_public: bool
    is_archived: bool
