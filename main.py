from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.habit_completion import router as habit_completion_router
from app.api.habit_schedule import router as habit_schedule_router
from app.api.habit_tracking import router as habit_tracking_router
from app.api.habits import router as habits_router
from app.api.public import router as public_router
from app.api.streaks import router as streaks_router
from app.api.user_settings import router as user_settings_router
from app.api.users import router as users_router
from app.db_bootstrap import ensure_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_tables()
    yield


app = FastAPI(title="Habit Tracker API", lifespan=lifespan)

# Serverless (Vercel): lifespan is not always run; create tables at import too.
ensure_tables()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(habits_router)
app.include_router(habit_completion_router)
app.include_router(habit_schedule_router)
app.include_router(habit_tracking_router)
app.include_router(dashboard_router)
app.include_router(streaks_router)
app.include_router(user_settings_router)
app.include_router(users_router)
app.include_router(public_router)


@app.exception_handler(SQLAlchemyError)
async def database_error(_request: Request, exc: SQLAlchemyError):
    message = str(exc).split("\n", 1)[0][:300] or "Database error"
    return JSONResponse(status_code=500, content={"detail": message})


@app.get("/health")
def health_check():
    return {"status": "ok"}
