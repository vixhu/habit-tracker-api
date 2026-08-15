from sqlalchemy import Column, Integer, String, DateTime, Float
from sqlalchemy.sql import func
from app.database import Base

class HabitCompletion(Base):
    __tablename__ = "habit_completions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    habit_id = Column(Integer, nullable=False)
    user_id = Column(Integer, nullable=False)
    
    completion_date = Column(String, nullable=False)
    status = Column(String, default='done')
    quantity_logged = Column(Float)
    journal_entry = Column(String)
    
    completed_at = Column(DateTime, nullable=False, default=func.now())
    created_by = Column(Integer)
    updated_by = Column(Integer)
