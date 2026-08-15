from sqlalchemy import Column, Integer, String
from app.database import Base

class MoodLog(Base):
    __tablename__ = "mood_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    log_date = Column(String, nullable=False)
    mood = Column(Integer, nullable=False)
    energy = Column(Integer, nullable=False)
