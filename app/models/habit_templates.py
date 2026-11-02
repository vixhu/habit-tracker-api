from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, String

from database import Base


class HabitTemplate(Base):
    __tablename__ = "habit_template"

    id = Column(Integer, primary_key=True, autoincrement=True)

    name = Column(String(50), nullable=False)
    description = Column(String(255), nullable=True)

    category_id = Column(Integer, ForeignKey("habit_categories.id"), nullable=False)
    default_frequency_type = Column(
        Enum(
            "daily",
            "weekly",
            "monthly",
            name="ck_habit_template_frequency_type",
            native_enum=False,
        ),
        nullable=False,
        default="daily",
    )
    default_target_value = Column(Integer, nullable=False, default=1)
    default_unit = Column(
        Enum(
            "count",
            "minutes",
            "hours",
            name="ck_habit_template_unit",
            native_enum=False,
        ),
        nullable=False,
        default="count",
    )

    is_active = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime(timezone=True), nullable=False)
    created_by = Column(Integer, nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False)
    updated_by = Column(Integer, nullable=True)
