"""Create database tables for local development.

Not a replacement for Alembic in production.
"""

from app.db_bootstrap import ensure_tables


def main() -> None:
    ensure_tables()
    print("Database tables created.")


if __name__ == "__main__":
    main()
