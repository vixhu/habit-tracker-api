import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import NullPool, StaticPool

from config import settings
from d1_bridge import connect as connect_d1


def resolve_database_url(url: str) -> str:
    if os.getenv("VERCEL") and url.startswith("sqlite"):
        if url.startswith("sqlite:///./") or url in {
            "sqlite:///habit_tracker.db",
            "sqlite:///:memory:",
        }:
            return "sqlite:////tmp/habit_tracker.db"
    return url


def _engine():
    bridge_url = (settings.d1_bridge_url or "").strip()
    bridge_secret = (settings.d1_bridge_secret or "").strip()
    if bridge_url and bridge_secret:
        return create_engine(
            "sqlite://",
            creator=lambda: connect_d1(bridge_url, bridge_secret),
            poolclass=NullPool,
        )

    database_url = resolve_database_url(settings.database_url)
    if ":memory:" in database_url:
        return create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

    engine_kwargs: dict = {"poolclass": NullPool}
    if database_url.startswith("sqlite"):
        engine_kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
    return create_engine(database_url, **engine_kwargs)


engine = _engine()

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
