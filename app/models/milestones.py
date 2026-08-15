from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.database import Base

class Milestone(Base):
    __tablename__ = "milestones"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    habit_id = Column(Integer)
    milestone_type = Column(String, nullable=False)
    achieved_at = Column(DateTime, default=func.now())
