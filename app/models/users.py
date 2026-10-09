from database import Base
from sqlalchemy import Column, INTEGER, DATETIME, BOOLEAN, VARCHAR, UNIQUE


class User(Base):
    __tablename__ = "users"

    id = Column(INTEGER, PRIMARY_KEY = True, NULLABLE = False, AUTOINCREMENT = True)
    email = Column(VARCHAR(255), UNIQUE = True, NULLABLE = False)
    password = Column(VARCHAR(255), NULLABLE = True)
    first_name = Column(VARCHAR(50), NULLABLE = False)
    last_name = Column(VARCHAR(50), NULLABLE = False)
    avatar_url = Column(VARCHAR(500), NULLABLE = True)
    timezone = Column(VARCHAR(255), NULLABLE = False)
    last_login_at = Column(DATETIME, NULLABLE = False)
    is_admin = Column(BOOLEAN, NULLABLE = False, DEFAULT = False)
    is_email_verified = Column(BOOLEAN, NULLABLE = True, DEFAULT = False)
    is_active = Column(BOOLEAN, NULLABLE = False, DEFAULT = True)

    created_at = Column(DATETIME, NULLABLE = False)
    created_by = Column(INTEGER, NULLABLE = False)
    updated_at = Column(DATETIME, NULLABLE = False)
    updated_by = Column(INTEGER, NULLABLE = False)
    deleted_at = Column(DATETIME, NULLABLE = True, DEFAULT = None)
    deleted_by = Column(INTEGER, NULLABLE = True, DEFAULT = None)

    
  
    
