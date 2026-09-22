from typing import Optional

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: str
    password: str


class VerifyEmailRequest(BaseModel):
    token: str
    otp_code: str


class ResendOtpRequest(BaseModel):
    email: Optional[str] = None
    token: Optional[str] = None


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)
    otp_code: Optional[str] = None


class MeOut(BaseModel):
    id: int
    email: str
    username: Optional[str] = None
    created_at: Optional[str] = None


class UserUpdate(BaseModel):
    fullname: Optional[str] = None
    gender: Optional[str] = None
    dob: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    is_email_verified: Optional[bool] = None


class UserOut(BaseModel):
    id: int
    username: str
    fullname: Optional[str] = None
    email: str
    gender: Optional[str] = None
    dob: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    is_email_verified: bool
    is_admin: bool
