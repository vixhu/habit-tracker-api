from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.sql import func
from app.database import Base

class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    
    name = Column(String, nullable=False)
    description = Column(String)
    
    # Habit configuration
    frequency_type = Column(String, nullable=False, default='daily')
    frequency_value = Column(Integer, nullable=False, default=1)

    # Goal
    target_count = Column(Integer, nullable=False, default=1)

    # Scheduling
    start_date = Column(String, nullable=False, default=func.current_date())
    end_date = Column(String)

    # Reminder
    reminder_enabled = Column(Boolean, nullable=False, default=False)
    reminder_time = Column(String)

    # Appearance
    icon = Column(String)
    color = Column(String)

    # Status
    is_active = Column(Boolean, nullable=False, default=True)
    is_archived = Column(Boolean, nullable=False, default=False)
    
    # Audit
    created_at = Column(DateTime, nullable=False, default=func.now())
    created_by = Column(Integer)
    
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())
    updated_by = Column(Integer)
