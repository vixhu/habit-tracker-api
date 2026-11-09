from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_name: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    expires_at: datetime
    created_at: datetime
    is_revoked: bool


class SessionListResponse(BaseModel):
    sessions: list[SessionResponse]
