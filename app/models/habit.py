from sqlalchemy import Boolean, Column, Date, DateTime, Enum, Integer, String

from database import Base


class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(String(255), nullable=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    frequency_type = Column(
        Enum("daily", "weekly", "monthly"), nullable=False, default="daily"
    )
    frequency_value = Column(Integer, nullable=False, default=1)
    target_value = Column(Integer, nullable=False, default=1)
    target_unit = Column(
        Enum("count", "minutes", "hours"), nullable=False, default="count"
    )

    is_active = Column(Boolean, nullable=False, default=True)
    is_public = Column(Boolean, nullable=False, default=False)
    is_archived = Column(Boolean, nullable=False, default=False)
    is_completed = Column(Boolean, nullable=False, default=False)

    created_at = Column(DateTime, nullable=False)
    created_by = Column(Integer, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    updated_by = Column(Integer, nullable=False)
