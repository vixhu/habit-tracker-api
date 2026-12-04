from datetime import time

from pydantic import BaseModel, ConfigDict


class HabitScheduleCreate(BaseModel):
    habit_id: int
    day_of_week: int
    target_time: time


class HabitScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    habit_id: int
    day_of_week: int
    target_time: time | None = None


class HabitScheduleUpdate(BaseModel):
    id: int
    habit_id: int
    day_of_week: int
    target_time: time
    is_active: bool


class HabitScheduleEntry(BaseModel):
    day_of_week: int
    target_time: time | None = None
    is_active: bool = True


class HabitScheduleReplace(BaseModel):
    habit_id: int
    schedules: list[HabitScheduleEntry]
