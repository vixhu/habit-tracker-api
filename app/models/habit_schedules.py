from sqlalchemy import Column, DateTime, Integer, SmallInteger, Time
from database import Base


class HabitSchedule(Base):
    __tablename__ = "habit_schedules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    habit_id = Column(Integer, nullable=False)
    day_of_week = Column(SmallInteger[7], nullable=False)
    target_time = Column(Time, nullable=True)

    created_at = Column(DateTime, nullable=False)
    created_by = Column(Integer, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    updated_by = Column(Integer, nullable=False)
