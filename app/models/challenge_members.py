from sqlalchemy import Column, DateTime, Enum, Integer
from database import Base

class ChallengeMember(Base):
    __tablename__ = "challenge_members"

    id = Column(Integer, primary_key = True, autoincrement = True)
    user_id = Column(Integer, nullable = False)
    challenge_id = Column(Integer, nullable = False)
    status = Column(Enum("invited", "joined", "left"), nullable=False)
    joined_at = Column(DateTime(timezone=True), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False)
    created_by = Column(Integer, nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False)
    updated_by = Column(Integer, nullable=True)
    