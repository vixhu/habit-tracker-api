"""Create database tables for local development.

Not a replacement for Alembic in production.
"""

# Import models so metadata is registered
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
from database import Base, engine


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("Database tables created.")


if __name__ == "__main__":
    main()
