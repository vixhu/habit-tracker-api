from sqlalchemy import Boolean, Column, DateTime, Enum, Integer, String

from database import Base


class UserSetting(Base):
    __tablename__ = "user_settings"

    id = Column(Integer, primary_key=True, nullable=False, autoincrement=True)
    user_id = Column(Integer, unique=True, nullable=False)
    theme = Column(Enum("system", "light", "dark"), nullable=False, default="system")
    language = Column(String(10), nullable=False, default="en")
    time_format = Column(Enum("12h", "24h"), nullable=False, default="12h")
    date_format = Column(String(30), nullable=False, default="DD/MM/YYYY")

    notifications_enabled = Column(Boolean, nullable=False, default=True)
    push_notifications = Column(Boolean, nullable=False, default=True)
    email_notifications = Column(Boolean, nullable=False, default=True)

    first_day_of_week = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime, nullable=False)
    created_by = Column(Integer, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    updated_by = Column(Integer, nullable=False)
