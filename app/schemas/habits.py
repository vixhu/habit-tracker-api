from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

FrequencyType = Literal["daily", "weekly", "monthly"]


class HabitCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    start_date: date
    end_date: date | None = None
    frequency_type: FrequencyType
    frequency_value: int = Field(ge=1)
    target_value: int = Field(ge=1)
    target_unit: str = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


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
    title: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    start_date: date
    end_date: date | None = None
    frequency_type: FrequencyType
    frequency_value: int = Field(ge=1)
    target_value: int = Field(ge=1)
    target_unit: str = Field(min_length=1, max_length=50)
    is_active: bool
    is_public: bool
    is_archived: bool

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self
