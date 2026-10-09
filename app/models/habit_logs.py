from sqlalchemy import Column, Date, DateTime, Integer
from database import Base


class HabitCompletion(Base):
    __tablename__ = "habit_completion"

    id = Column(Integer, primary_key=True, autoincrement=True)
    habit_id = Column(Integer, nullable=False)
    occurred_on = Column(Date, nullable=False)
    value = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime, nullable=False)
    created_by = Column(Integer, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    updated_by = Column(Integer, nullable=False)
