"""Register all ORM models and create missing database tables."""

from sqlalchemy.exc import OperationalError

from app.models import (
    ai_insight,
    email_otp,
    habit,
    habit_completion,
    habit_event,
    habit_schedule,
    password_reset_token,
    user,
    user_session,
    user_setting,
)
from config import settings
from database import Base, engine

_MODEL_MODULES = (
    ai_insight,
    email_otp,
    habit,
    habit_completion,
    habit_event,
    habit_schedule,
    password_reset_token,
    user,
    user_session,
    user_setting,
)


def register_models() -> None:
    """Import every ORM model so SQLAlchemy metadata is complete."""
    if not _MODEL_MODULES:
        raise RuntimeError("No ORM models are registered")


def ensure_tables() -> None:
    register_models()
    if not settings.should_bootstrap_tables:
        return
    for table in Base.metadata.sorted_tables:
        try:
            table.create(bind=engine, checkfirst=False)
        except OperationalError as exc:
            if "already exists" not in str(exc).lower():
                raise
