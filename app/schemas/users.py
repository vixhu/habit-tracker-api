from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    first_name: str = Field(default="User", max_length=50)
    last_name: str = Field(default="", max_length=50)
    timezone: str = Field(default="UTC", max_length=255)


class UserUpdate(BaseModel):
    id: int
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    first_name: str = Field(max_length=50)
    last_name: str = Field(max_length=50)


class PrivateUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    first_name: str
    last_name: str
    avatar_url: str | None = None
    timezone: str
    last_login_at: datetime
    is_email_verified: bool | None = False
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PublicUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    first_name: str
    last_name: str
    avatar_url: str | None = None
    timezone: str


class PublicHabitSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None = None
    start_date: date
    frequency_type: str
    target_value: int
    target_unit: str
    is_public: bool


class PublicProfileResponse(BaseModel):
    user: PublicUserResponse
    habits: list[PublicHabitSummary]


class UserDataExportResponse(BaseModel):
    exported_at: datetime
    user: PrivateUserResponse
    settings: dict[str, Any] | None
    habits: list[dict[str, Any]]
    habit_schedules: list[dict[str, Any]]
    habit_completions: list[dict[str, Any]]
    habit_events: list[dict[str, Any]]


class EmailUpdateRequest(BaseModel):
    email: EmailStr


class AvatarUpdateRequest(BaseModel):
    avatar_url: str = Field(min_length=1, max_length=2048)


class TimezoneUpdateRequest(BaseModel):
    timezone: str = Field(min_length=1, max_length=255)


class MessageResponse(BaseModel):
    status: str = "success"
    message: str
    otp: str | None = None
    requires_verification: bool | None = None
