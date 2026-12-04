from datetime import time

from pydantic import BaseModel, ConfigDict, Field


class HabitScheduleCreate(BaseModel):
    habit_id: int = Field(gt=0)
    day_of_week: int = Field(ge=0, le=6)
    target_time: time


class HabitScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    habit_id: int
    day_of_week: int = Field(ge=0, le=6)
    target_time: time | None = None


class HabitScheduleUpdate(BaseModel):
    id: int
    habit_id: int
    day_of_week: int = Field(ge=0, le=6)
    target_time: time
    is_active: bool


class HabitScheduleEntry(BaseModel):
    day_of_week: int = Field(ge=0, le=6)
    target_time: time | None = None
    is_active: bool = True


class HabitScheduleReplace(BaseModel):
    habit_id: int = Field(gt=0)
    schedules: list[HabitScheduleEntry] = Field(min_length=1, max_length=7)
