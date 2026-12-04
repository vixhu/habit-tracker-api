# Habit Tracker API

FastAPI backend for habits, completions, tracking, streaks, and dashboard analytics.

## Setup

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

2. Environment variables:

```bash
copy .env.example .env
```

Copy `.env.example` to `.env` for local SQLite development. Set long random `ACCESS_SECRET`, `REFRESH_SECRET`, and `TEMP_SECRET` before any production deployment. Keep `DEBUG_RETURN_OTP=true` only locally. See `.env.example` for CORS, email (`EMAIL_PROVIDER`), and `PASSWORD_RESET_URL_BASE`.

3. Run the API:

```bash
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI.

Development tables are created automatically when `BOOTSTRAP_TABLES=true`. For
managed environments, set it to `false` and apply schema changes with Alembic:

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

## Production configuration

- `DATABASE_URL` — use a persistent production database such as Postgres.
- `ACCESS_SECRET`, `REFRESH_SECRET`, `TEMP_SECRET`
- `DEBUG_RETURN_OTP=false`
- `CORS_ORIGINS` — comma-separated frontend URLs (not `*` when using cookies)
- `BOOTSTRAP_TABLES=false` — use Alembic migrations in production

For Postgres, use the **`postgresql+psycopg://`** scheme (not `psycopg2`).

## Formatting

```bash
ruff format .
ruff check .
```

## Tests

```bash
pytest
```

## API overview

| Area | Prefix |
|------|--------|
| Auth | `/auth` (register, login, refresh, password reset, email verify) |
| Habits | `/habits` |
| Completions | `/habit-completion` |
| Schedules | `/habit-schedule` |
| Tracking | `/habit-tracking` |
| Streaks | `/streaks` |
| Dashboard | `/dashboard` |
| Settings | `/user-settings` |
| Users | `/users` |
| Public profiles | `/public/{username}` |
| Insights | `/insights` |
| Health | `/health` |

Also: `GET /users/me`, `GET /users/me/export`, `GET /auth/me`, `GET /auth/sessions`, `GET /auth/check-username`, `GET /auth/check-email`, `POST /habit-tracking/undo-miss/{habit_id}`.

## AI insights

The dashboard may read `ai_insights` rows when present; there is no CRUD API for insights yet.
