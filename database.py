import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import NullPool, StaticPool

from config import settings


def resolve_database_url(url: str) -> str:
    if (
        os.getenv("VERCEL")
        and url.startswith("sqlite")
        and (
            url.startswith("sqlite:///./")
            or url
            in {
                "sqlite:///habit_tracker.db",
                "sqlite:///:memory:",
            }
        )
    ):
        return "sqlite:////tmp/habit_tracker.db"
    return url


def _engine():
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
