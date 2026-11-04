import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from config import settings


def resolve_database_url(url: str) -> str:
    if os.getenv("VERCEL") and url.startswith("sqlite"):
        if url.startswith("sqlite:///./") or url in {
            "sqlite:///habit_tracker.db",
            "sqlite:///:memory:",
        }:
            return "sqlite:////tmp/habit_tracker.db"
    return url


database_url = resolve_database_url(settings.database_url)

engine_kwargs: dict = {}
if database_url.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(database_url, **engine_kwargs)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
