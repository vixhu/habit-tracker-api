"""Register all ORM models and create tables when missing (Vercel / fresh SQLite)."""

import app.models.ai_insights  # noqa: F401
import app.models.challenge_members  # noqa: F401
import app.models.challenges  # noqa: F401
import app.models.email_otps  # noqa: F401
import app.models.habit_categories  # noqa: F401
import app.models.habit_completions  # noqa: F401
import app.models.habit_events  # noqa: F401
import app.models.habit_misses  # noqa: F401
import app.models.habit_reminders  # noqa: F401
import app.models.habit_schedules  # noqa: F401
import app.models.habit_templates  # noqa: F401
import app.models.habits  # noqa: F401
import app.models.legal_pages  # noqa: F401
import app.models.password_reset_tokens  # noqa: F401
import app.models.payments  # noqa: F401
import app.models.plans  # noqa: F401
import app.models.subscription_events  # noqa: F401
import app.models.subscriptions  # noqa: F401
import app.models.user_sessions  # noqa: F401
import app.models.user_settings  # noqa: F401
import app.models.users  # noqa: F401
from sqlalchemy.exc import OperationalError

from database import Base, engine


def ensure_tables() -> None:
    # D1 rejects the PRAGMA table_info checks SQLAlchemy uses for checkfirst.
    for table in Base.metadata.sorted_tables:
        try:
            table.create(bind=engine, checkfirst=False)
        except OperationalError as exc:
            if "already exists" not in str(exc).lower():
                raise
