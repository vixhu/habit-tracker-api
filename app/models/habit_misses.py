from sqlalchemy import Column, DateTime, Integer, String
from database import Base

class HabitMiss(Base):
    __tablename__ = "habit_misses"

    id = Column(Integer, autoincrement = True,  primary_key = True)
    user_id = Column(Integer, nullable = False)
    habit_id = Column(Integer, nullable = False)

    missed_at = Column(DateTime, nullable=False)
    reason = Column(String(1000), nullable=True)

    created_at = Column(DateTime, nullable=False)
    created_by = Column(Integer, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    updated_by = Column(Integer, nullable=False)


    
