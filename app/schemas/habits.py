from typing import Optional

from pydantic import BaseModel, Field


class HabitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    frequency_type: str
    frequency_value: int = Field(default=1, ge=1)
    frequency_days: Optional[str] = None
    time_slot: Optional[str] = "anytime"
    target_count: int = Field(default=1, ge=1)
    quantity_target: Optional[float] = None
    quantity_unit: Optional[str] = None
    journal_prompt: Optional[str] = None
    sort_order: Optional[int] = 0
    routine_id: Optional[int] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    reminder_enabled: bool = False
    reminder_time: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None


class HabitUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    frequency_type: Optional[str] = None
    frequency_value: Optional[int] = Field(default=None, ge=1)
    frequency_days: Optional[str] = None
    time_slot: Optional[str] = None
    target_count: Optional[int] = Field(default=None, ge=1)
    quantity_target: Optional[float] = None
    quantity_unit: Optional[str] = None
    journal_prompt: Optional[str] = None
    sort_order: Optional[int] = None
    routine_id: Optional[int] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    reminder_enabled: Optional[bool] = None
    reminder_time: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    is_active: Optional[bool] = None
    is_archived: Optional[bool] = None


class HabitOut(BaseModel):
    id: int
    user_id: int
    name: str
    description: Optional[str] = None
    frequency_type: str
    frequency_value: int
    frequency_days: Optional[str] = None
    time_slot: str
    target_count: int
    quantity_target: Optional[float] = None
    quantity_unit: Optional[str] = None
    journal_prompt: Optional[str] = None
    sort_order: int
    routine_id: Optional[int] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    reminder_enabled: bool
    reminder_time: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    is_active: bool
    is_archived: bool
