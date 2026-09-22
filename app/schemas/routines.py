import json
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator


def coerce_habit_ids(value) -> list[int]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        if text.startswith("["):
            value = json.loads(text)
        else:
            value = [part.strip() for part in text.split(",") if part.strip()]
    if isinstance(value, int):
        value = [value]
    return [int(item) for item in value]


class RoutineCreate(BaseModel):
    name: str
    habit_ids: list[int]

    @field_validator("habit_ids", mode="before")
    @classmethod
    def normalize_habit_ids(cls, value):
        return coerce_habit_ids(value)


class RoutineUpdate(BaseModel):
    name: Optional[str] = None
    habit_ids: Optional[list[int]] = None

    @field_validator("habit_ids", mode="before")
    @classmethod
    def normalize_habit_ids(cls, value):
        if value is None:
            return None
        return coerce_habit_ids(value)


class RoutineOut(BaseModel):
    id: int
    user_id: int
    name: str
    habit_ids: list[int]
    created_at: datetime

    @field_validator("habit_ids", mode="before")
    @classmethod
    def normalize_habit_ids(cls, value):
        return coerce_habit_ids(value)
