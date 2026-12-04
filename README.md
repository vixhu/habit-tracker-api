# Habit Tracker API

FastAPI backend for habits, completions, tracking, streaks, and dashboard analytics. It runs on Cloudflare Python Workers and stores data in native D1.

## Setup

1. Install dependencies:

```bash
uv sync --group dev
```

2. Set long random `ACCESS_SECRET`, `REFRESH_SECRET`, and `TEMP_SECRET` before production. Keep `DEBUG_RETURN_OTP=true` only locally.

3. Run the API:

```bash
uv run pywrangler dev
```

`GET /health/routers` reports whether every router loaded. `GET /health/database` checks the `DB` binding.

## Cloudflare D1

The Worker uses the `DB` binding in `wrangler.jsonc`.

- Database name: `habit-tracker`
- Database ID: `f11b79a2-79f9-41de-b2d7-26c23c7f6a68`

Apply a new SQL file with:

```bash
npx wrangler d1 execute habit-tracker --remote --file=migrations/0002_indexes.sql
```

Passwords are stored as `d1pbkdf2` hashes because the bcrypt extension does not load in Python Workers. Existing `$2` hashes are checked only when the `bcrypt` package can be imported.

Email uses the log provider by default. `EMAIL_PROVIDER=resend` calls Resend with `fetch` inside the Worker. SMTP is available only outside the Worker runtime.

## Formatting

```bash
uv run ruff format app main.py config.py database.py worker.py
uv run ruff check app main.py config.py database.py worker.py
uv run pytest
```

## API overview

| Area | Prefix |
|------|--------|
| Auth | `/auth` (register, login, refresh, password reset, email verify) |
| Habits | `/habits` |
| Completions | `/habit-completions` |
| Schedules | `/habit-schedules` |
| Tracking | `/habit-events` |
| Streaks | `/streaks` |
| Dashboard | `/dashboard` |
| Settings | `/user-settings` |
| Users | `/users` |
| Public profiles | `/public/{username}` |
| Insights | `/insights` |
| Health | `/health` |

Also: `GET /users/me`, `GET /users/me/export`, `GET /auth/me`, `GET /auth/sessions`, `GET /auth/check-username`, `GET /auth/check-email`, and `DELETE /habit-events/habits/{habit_id}/miss`.
