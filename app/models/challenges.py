from sqlalchemy import Boolean, Column, DateTime, Enum, Integer, String
from database import Base

class Challenge(Base):
    __tablename__ = "challenges"

    id = Column(Integer, primary_key = True, autoincrement = True)
    creator_id = Column(Integer, nullable = False)

    name = Column(String(100), nullable = False)
    description = Column(String(500), nullable = True)
    image_url = Column(String(50), nullable = False)
    
    challenge_type = Column(Enum("personal", "private", "public"), nullable=False)

    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)

    is_active = Column(Boolean, nullable = False, default=True)
    
    created_at = Column(DateTime(timezone=True), nullable=False)
    created_by = Column(Integer, nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False)
    updated_by = Column(Integer, nullable=True)
    
    
    