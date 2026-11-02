# Habit Tracker API

FastAPI backend for habits, completions, tracking, streaks, and dashboard analytics.

## Setup

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

2. Copy environment variables (minimum):

```env
DATABASE_URL=sqlite:///./habit_tracker.db
ACCESS_SECRET=change-me-access
REFRESH_SECRET=change-me-refresh
TEMP_SECRET=change-me-temp
DEBUG_RETURN_OTP=true
```

Optional: set `DEBUG_RETURN_OTP=true` only in local dev to return OTP codes from verify-email endpoints.

3. Create tables (development):

```bash
python scripts/bootstrap_db.py
```

4. Run the API:

```bash
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI.

## Formatting

```bash
ruff format app main.py config.py database.py scripts
ruff check app main.py config.py database.py scripts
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
| Health | `/health` |

## Planned models (no REST API yet)

ORM definitions exist for future features: subscriptions, payments, plans, challenges, habit templates/categories, legal pages, habit reminders. `habit_misses` is legacy; tracking uses `habit_events`. AI insights are read in the dashboard only (no CRUD API).
