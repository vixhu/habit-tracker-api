from database import Base
from sqlalchemy import Column, Integer, String, DateTime, Boolean

class User(Base):
    __tablename__ == "users"

    id = Column(Integer, primary_key = True, nullable = False, autoincrement = True)
    email = Column(String(255), unique = True, nullable = False)
    password = Column(String(255), nullable = True)
    first_name = Column(String(50), nullable = False)
    last_name = Column(String(50), nullable = False)
    avatar_url = Column(String(500), nullable = True)
    timezone = Column(String(255), nullable = False)
    last_login_at = Column(DateTime, nullable = False)
    is_admin = Column(Boolean, nullable = False, Default = False)
    is_email_verified = Column(Boolean, nullable = True, Default = False)
    is_active = Column(Boolean, nullable = False, Default = True)
    created_at = Column(DateTime, nullable = False)
    created_by = Column(Integer, nullable = False)
    updated_at = Column(DateTime, nullable = False)
    updated_by = Columnn(Integer, nullable = False)
    deleted_at = Column(DateTime, nullable = False, Default = None)
    deleted_by = Column(Integer, nullable = False, Default = None)

    
  
    
