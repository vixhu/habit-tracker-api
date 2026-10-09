from sqlalchemy import Column, JSON, DateTime, Integer,String, Boolean
from database import Base

class AIInsight(Base):
    __tablename__ = "ai_insights"

    id = Column(Integer, autoincrement = True, primary_key = True)
    user_id = Column(Integer, nullable = False)
    habit_id = Column(Integer, nullable = False)
    
    insight_type = Column(String(50), nullable = False)
    title = Column(String(255), nullable = False)
    content = Column(String(1000), nullable = False)

    metadata = Column(JSON, nullable = False)
    generated_at = Column(DateTime, nullable = False)
    expires_at = Column(DateTime, nullable = False)
    is_read = Column(Boolean, nullable = False, default = False)

    created_at = Column(DateTime, nullable = False)
    created_by = Column(Integer, nullable = False)
    


    
