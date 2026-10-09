from database import Base


class Habit(Base):
    __tablename__ = "habits"

    id = Column(INTEGER, AUTOINCREMENT = True, NULLABLE = False)
    user_id = Column(INTEGER, NULLABLE = False)
    title = Column(VARCHAR(255), NULLABLE = False)
    description = Column(VARCHAR(255), NULLABLE = True, DEFAULT = None)
    start_date = Column(DATETIME, NULLABLE = False)
    end_date = Column(DATETIME, NULLABLE = True, DEFAULT = None)
    frequency_type = Column(VARCHAR(20), NULLABLE = False, DEFAULT = "daily")
    frequency_value = Column(INTEGER, NULLABLE = False, DEFAULT = 1)
    target_value = Column(INTEGER, NULLABLE = False, DEFAULT = 1)
    target_unit = Column(VARCHAR(20), NULLABLE = False, DEFAULT = "count")

    is_active = Column(BOOLEAN, NULLABLE = False, DEFAULT = True)
    is_archived = Column(BOOLEAN, NULLABLE = False, DEFAULT = False)
    is_completed = Column(BOOLEAN, NULLABLE = False, DEFAULT = False)
    

    created_at = Column(DATETIME, NULLABLE = False)
    created_by = Column(INTEGER, NULLABLE = False)
    updated_at = Column(DATETIME, NULLABLE = False)
    updated_by = Column(INTEGER, NULLABLE = False)

    