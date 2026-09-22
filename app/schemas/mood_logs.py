from pydantic import BaseModel, Field


class MoodLogCreate(BaseModel):
    log_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    mood: int = Field(ge=1, le=5)
    energy: int = Field(ge=1, le=5)


class MoodLogOut(BaseModel):
    id: int
    user_id: int
    log_date: str
    mood: int
    energy: int
