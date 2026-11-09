from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

InsightType = Literal["streak", "trend", "suggestion"]


class InsightResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    habit_id: int
    insight_type: InsightType
    title: str
    content: str
    insight_metadata: dict[str, Any]
    generated_at: datetime
    expires_at: datetime
    is_read: bool


class InsightListResponse(BaseModel):
    items: list[InsightResponse]
    total: int
