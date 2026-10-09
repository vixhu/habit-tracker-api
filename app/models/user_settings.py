from database import Base
from sqlalchemy import Column, INTEGER, DATETIME, BOOLEAN, VARCHAR, UNIQUE


class UserSetting(Base):
    __tablename__ = "user_settings"

    id = Column(INTEGER, PRIMARY_KEY = True, NULLABLE = False, AUTOINCREMENT = True)
    user_id = Colum(INTEGER, UNIQUE = True, NULLABLE = False)
    theme = Column(VARCHAR(20), NULLABLE = False, DEFAULT = "system")
    language = Column(VARCHAR(10), NULLABLE = False, DEFAULT = "en")
    time_format = Column(VARCHAR(10), NULLABLE = False, DEFAULT = "12h")
    date_format = Column(VARCHAR(30), NULLABLE = False, DEFAULT = "DD/MM/YYYY")
    
    notifications_enabled = Column(BOOLEAN, NULLABLE = False, DEFAULT = True)
    push_notifications = Column(BOOLEAN, NULLABLE = False, DEFAULT = True)
    email_notifications = Column(BOOLEAN, NULLABLE = False, DEFAULT = True)
    
    first_day_of_week = Column(INTEGER, NULLABLE = False, DEFAULT = 0)

    created_at = Column(DATETIME, NULLABLE = False)
    created_by = Column(INTEGER, NULLABLE = False)
    updated_at = Column(DATETIME, NULLABLE = False)
    updated_by = Column(INTEGER, NULLABLE = False)