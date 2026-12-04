from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database import engine


def check_database() -> tuple[bool, str]:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "ok"
    except SQLAlchemyError:
        return False, "unavailable"
    except Exception:
        return False, "unavailable"


def health_payload() -> dict:
    db_ok, db_status = check_database()
    overall = "ok" if db_ok else "degraded"
    return {
        "status": overall,
        "db": db_status if db_ok else "error",
    }
