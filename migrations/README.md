# Database migrations

## Local (SQLite / Postgres)

1. Install dependencies (`alembic` is in `requirements.txt`).
2. Set `DATABASE_URL` in `.env`.
3. Create a revision from ORM models:
   ```bash
   alembic revision --autogenerate -m "describe change"
   alembic upgrade head
   ```

On Vercel, set `BOOTSTRAP_TABLES=false` and apply the schema via Alembic before deploy.

The API should **not** rely on `ensure_tables()` when `VERCEL` is set.
