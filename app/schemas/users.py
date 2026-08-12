from typing import Optional
from pydantic import BaseModel, Field

class UserCreate(BaseModel):

    username: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^[A-Za-z0-9_-]+$"
    )
    fullname: Optional[str] = None
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=8, max_length=128)
    gender: Optional[str] = None
    dob: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None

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
