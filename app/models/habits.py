from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.database import Base

class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    
    name = Column(String, nullable=False)
    description = Column(String)
    
    created_at = Column(DateTime, nullable=False, default=func.now())
    created_by = Column(Integer)
    
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())
    updated_by = Column(Integer)
