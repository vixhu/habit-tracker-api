"""Register all ORM models and create tables when missing (Vercel / fresh SQLite)."""

from sqlalchemy.exc import OperationalError

import app.models.ai_insights  # noqa: F401
import app.models.email_otps  # noqa: F401
import app.models.habit_completions  # noqa: F401
import app.models.habit_events  # noqa: F401
import app.models.habit_schedules  # noqa: F401
import app.models.habits  # noqa: F401
import app.models.password_reset_tokens  # noqa: F401
import app.models.user_sessions  # noqa: F401
import app.models.user_settings  # noqa: F401
import app.models.users  # noqa: F401
from config import settings
from database import Base, engine


def ensure_tables() -> None:
    if not settings.should_bootstrap_tables:
        return
    # D1 rejects the PRAGMA table_info checks SQLAlchemy uses for checkfirst.
    for table in Base.metadata.sorted_tables:
        try:
            table.create(bind=engine, checkfirst=False)
        except OperationalError as exc:
            if "already exists" not in str(exc).lower():
                raise
