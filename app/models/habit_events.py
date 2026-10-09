from sqlalchemy import JSON, Column, DateTime, Enum, Integer, String
from database import Base

class HabitEvent(Base):
    __tablename__ = "habit_events"

    id = Column(Integer, autoincrement = True, primary_key = True)
    user_id = Column(Integer, nullable = False)
    habit_id = Column(Integer, nullable = False)

    event_name = Column(String(20), nullable = False)
    event_date = Column(DateTime, nullable = False)

    event_type = Column(Enum("completed", "missed", "skipped"), nullable=False)
    event_data = Column(JSON, nullable = False)

    created_at = Column(DateTime, nullable = False)
    created_by = Column(Integer, nullable = False)