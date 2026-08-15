from typing import Optional
from pydantic import BaseModel, Field

class UserCreate(BaseModel):
    email: str 
    password: str = Field(min_length=6, max_length=128)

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

class LoginRequest(BaseModel):
    email: str
    password: str
