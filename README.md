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

On first setup, `.env` is already populated for local SQLite dev (JWT secrets are random; regenerate if you rotate keys). See `.env.example` for every supported variable. Keep `DEBUG_RETURN_OTP=true` only in local dev so verify-email endpoints can return OTP codes in the JSON response.

3. Create tables (development):

```bash
python scripts/bootstrap_db.py
```

4. Run the API:

```bash
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI.

## Cloudflare D1

Production data lives in D1 database **`habit-tracker`** (`CLOUDFLARE_D1_DATABASE_ID` in `.env`). Local FastAPI still uses `DATABASE_URL` (SQLite file). Bindings are defined in [`wrangler.jsonc`](wrangler.jsonc).

Run SQL against the remote database:

```bash
wrangler d1 execute habit-tracker --remote --command "SELECT 1"
```

Use `--file=schema.sql` instead of `--command` for migrations. Install Wrangler with `npm install -D wrangler@latest` if needed.

## Deploy on Vercel

Vercel installs Python dependencies from **`pyproject.toml`** (not only `requirements.txt`). Entrypoint is **`main.py`** (`app`).

**Required** in Vercel → Settings → Environment Variables (enable for **Production** and **Preview**):

- `D1_BRIDGE_URL` and `D1_BRIDGE_SECRET` — persistent D1 via `bridge/`. Without them the API falls back to SQLite, and on Vercel that file is ephemeral, so logins disappear and a cold start can 500.
- `ACCESS_SECRET`, `REFRESH_SECRET`, `TEMP_SECRET`
- `DEBUG_RETURN_OTP=false`

`DATABASE_URL` is the local SQLite file when the bridge variables are empty. For Postgres use the **`postgresql+psycopg://`** scheme (not `psycopg2`).

If you see **`500 FUNCTION_INVOCATION_FAILED`**, the function usually crashed while importing the app: missing `DATABASE_URL`, a Postgres URL without the `psycopg` driver, or env vars not applied to the deployment environment. Check **Deployments → … → Runtime Logs**.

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
