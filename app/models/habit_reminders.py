from sqlalchemy import Boolean, Column, DateTime, Enum, Integer, SmallInteger, String

from database import Base


class HabitReminder(Base):
    __tablename__ == "habit_reminders"

    id = Column(Integer, autoincrement=True, primary_key=True)
    user_id = Column(Integer, nullable=False)
    habit_id = Column(Integer, nullable=False)

    reminder_time = Column(DateTime, nullable=False)
    days_of_the_week = Column(SmallInteger[7], nullable=False)

    notification_type = Column(
        Enum(
            "push",
            "email",
            name="ck_habit_reminders_notification_type",
            native_enum=False,
        ),
        nullable=False,
        default="push",
    )

    is_enabled = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime, nullable=False)
    created_by = Column(Integer, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    updated_by = Column(Integer, nullable=False)
