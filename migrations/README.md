# Database migrations

## Local (SQLite / Postgres)

1. Install dependencies (`alembic` is in `requirements.txt`).
2. Set `DATABASE_URL` in `.env`.
3. Create a revision from ORM models:
   ```bash
   alembic revision --autogenerate -m "describe change"
   alembic upgrade head
   ```

On Vercel, set `BOOTSTRAP_TABLES=false` and apply schema via Alembic or D1 SQL before deploy.

## Cloudflare D1 (production)

Export the generated DDL from Alembic or `scripts/bootstrap_db.py`, then apply on D1:

```bash
wrangler d1 execute habit-tracker --remote --file=path/to/migration.sql
```

The API should **not** rely on `ensure_tables()` when `VERCEL` is set.
