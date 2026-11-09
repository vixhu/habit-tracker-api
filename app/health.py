from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config import settings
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


def check_bridge() -> tuple[bool, str]:
    bridge_url = (settings.d1_bridge_url or "").strip()
    bridge_secret = (settings.d1_bridge_secret or "").strip()
    if not bridge_url or not bridge_secret:
        if settings.is_production:
            return False, "not_configured"
        return True, "not_used"
    ok, db_status = check_database()
    if ok:
        return True, "ok"
    return False, db_status


def health_payload() -> dict:
    config_errors = settings.runtime_config_errors
    if config_errors:
        return {
            "status": "misconfigured",
            "db": "not_checked",
            "bridge": "not_checked",
            "config_errors": config_errors,
        }

    db_ok, db_status = check_database()
    bridge_ok, bridge_status = check_bridge()
    overall = "ok" if db_ok else "degraded"
    if settings.is_production and bridge_status == "not_configured":
        overall = "degraded"
    return {
        "status": overall,
        "db": db_status if db_ok else "error",
        "bridge": bridge_status if bridge_ok else "error",
    }
