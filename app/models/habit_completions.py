from sqlalchemy import Column, Date, DateTime, Enum, Integer, Numeric, String
from database import Base


class HabitCompletion(Base):
    __tablename__ = "habit_completions"

    id = Column(Integer, autoincrement=True, primary_key=True)
    user_id = Column(Integer, nullable=False)
    habit_id = Column(Integer, nullable=False)
    
    completion_date = Column(Date, nullable=False)
    completed_at = Column(DateTime, nullable=False)

    value = Column(Numeric(10,2), nullable=False, default=None)
    notes = Column(String(1000), nullable=True)

    source = Column(Enum("manual", "reminder"), nullable=False, default="manual")

    created_at = Column(DateTime, nullable=False)
    created_by = Column(Integer, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    updated_by = Column(Integer, nullable=False)
