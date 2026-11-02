from pydantic import BaseModel


class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    first_name: str = "User"
    last_name: str = ""
    timezone: str = "UTC"


class UserUpdate(BaseModel):
    id: int
    username: str
    first_name: str
    last_name: str
