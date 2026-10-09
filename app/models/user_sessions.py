from database import Base
from sqlalchemy import Column, INTEGER, DATETIME, BOOLEAN, VARCHAR

class UserSession(Base):
    __tablename__  = "user_sessions"
    
    id = Column(INTEGER, PRIMARY_KEY = True, AUTOINCREMENT = True)
    user_id = Column(INTEGER, NULLABLE = False)
    refresh_token_hash = Column(VARCHAR(255), NULLABLE = False)
    device_name = Column(VARCHAR(255), NULLABLE = True, DEFAULT = None)
    ip_address = Column(VARCHAR(255), NULLABLE = True, DEFAULT = None)
    user_agent = Column(VARCHAR(100), NULLABLE = True, DEFAULT = None)
    expires_at = Column(DATETIME, NULLABLE = False)
    is_revoked = Column(BOOLEAN, NULLABLE = False, DEFAULT = False)
    revoked_at = Column(DATETIME, NULLABLE = True, DEFAULT = None)

    created_at = Column(DATETIME, NULLABLE = False)
    created_by = Column(INTEGER, NULLABLE = False)
    updated_at = Column(DATETIME, NULLABLE = False)
    updated_by = Column(INTEGER, NULLABLE = False)
    
    
    
    
    