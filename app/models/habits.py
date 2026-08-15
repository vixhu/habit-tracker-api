from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float
from sqlalchemy.sql import func
from app.database import Base

class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    name = Column(String, nullable=False)
    description = Column(String)
    
    frequency_type = Column(String, nullable=False, default='daily')
    frequency_value = Column(Integer, nullable=False, default=1)
    frequency_days = Column(String)
    time_slot = Column(String, default='anytime')
    
    target_count = Column(Integer, nullable=False, default=1)
    quantity_target = Column(Float)
    quantity_unit = Column(String)
    journal_prompt = Column(String)
    sort_order = Column(Integer, default=0)
    routine_id = Column(Integer)

    start_date = Column(String, nullable=False, default=func.current_date())
    end_date = Column(String)

    reminder_enabled = Column(Boolean, nullable=False, default=False)
    reminder_time = Column(String)

    icon = Column(String)
    color = Column(String)

    is_active = Column(Boolean, nullable=False, default=True)
    is_archived = Column(Boolean, nullable=False, default=False)
    
    created_at = Column(DateTime, nullable=False, default=func.now())
    created_by = Column(Integer)
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())
    updated_by = Column(Integer)
