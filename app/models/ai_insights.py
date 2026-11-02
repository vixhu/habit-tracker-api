from sqlalchemy import JSON, Boolean, Column, DateTime, Enum, Integer, String

from database import Base


class AIInsight(Base):
    __tablename__ = "ai_insights"

    id = Column(Integer, autoincrement=True, primary_key=True)
    user_id = Column(Integer, nullable=False)
    habit_id = Column(Integer, nullable=False)

    insight_type = Column(
        Enum(
            "streak",
            "trend",
            "suggestion",
            name="ck_ai_insights_insight_type",
            native_enum=False,
        ),
        nullable=False,
    )
    title = Column(String(255), nullable=False)
    content = Column(String(1000), nullable=False)

    insight_metadata = Column("metadata", JSON, nullable=False)
    generated_at = Column(DateTime, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_read = Column(Boolean, nullable=False, default=False)

    created_at = Column(DateTime, nullable=False)
    created_by = Column(Integer, nullable=False)
