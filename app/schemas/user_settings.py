from pydantic import BaseModel
from pydantic import ConfigDict


class UserSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id : int
    user_id : int
    theme : str
    language : str
    time_format : str
    date_format : str
    notifications_enabled : int
    push_notifications : int
    email_notifications : int
    first_day_of_week : int



class UserSettingsRequest(BaseModel):
    theme : str
    language : str
    time_format : str
    date_format : str
    notifications_enabled : int
    push_notifications : int
    email_notifications : int
    first_day_of_week : int