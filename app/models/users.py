from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    username = Column(String, nullable=False, unique=True)
    fullname = Column(String)
    email = Column(String, nullable=False, unique=True)
    hashed_password = Column(String, nullable=False)
    
    gender = Column(String)
    dob = Column(String)
    avatar_url = Column(String)
    bio = Column(String)
    
    is_email_verified = Column(Boolean, nullable=False, default=False)
    is_admin = Column(Boolean, nullable=False, default=False)
    
    created_at = Column(DateTime, nullable=False, default=func.now())
    created_by = Column(Integer)
    
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())
    updated_by = Column(Integer)
