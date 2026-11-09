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

Copy `.env.example` to `.env` for local SQLite dev. Set long random `ACCESS_SECRET`, `REFRESH_SECRET`, and `TEMP_SECRET` before any production deploy. Keep `DEBUG_RETURN_OTP=true` only locally; set `DEBUG_RETURN_OTP=false` on Vercel. See `.env.example` for CORS, email (`EMAIL_PROVIDER`), and `PASSWORD_RESET_URL_BASE`.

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
- `CORS_ORIGINS` — comma-separated frontend URLs (not `*` when using cookies). Must include `https://habits.vichu.workers.dev` if the UI is deployed there. A **400 preflight** in the browser usually means this origin is missing on the API URL your UI was built with (`NEXT_PUBLIC_API_URL`).
- `BOOTSTRAP_TABLES=false` — use Alembic / D1 SQL migrations in production

`DATABASE_URL` is the local SQLite file when the bridge variables are empty. For Postgres use the **`postgresql+psycopg://`** scheme (not `psycopg2`).

If you see **`500 FUNCTION_INVOCATION_FAILED`** on every route, the Python function failed before it could run (check **Deployments → … → Runtime Logs**). Common causes: missing **Production + Preview** env vars, a Postgres `DATABASE_URL` without the `psycopg` driver, or a bad deploy artifact.

After deploy, **`GET /health`** should respond even when configuration is incomplete. A body like `{"status":"misconfigured","config_errors":[...]}` means Vercel is missing `D1_BRIDGE_URL` / `D1_BRIDGE_SECRET`, JWT secrets shorter than 32 characters, or `DEBUG_RETURN_OTP` still set to `true`. Fix those in Vercel → Settings → Environment Variables, redeploy, and hit `/health` again.

## Formatting

```bash
ruff format app main.py config.py database.py scripts
ruff check app main.py config.py database.py scripts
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
