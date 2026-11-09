import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.habit_completion import router as habit_completion_router
from app.api.habit_schedule import router as habit_schedule_router
from app.api.habit_tracking import router as habit_tracking_router
from app.api.habits import router as habits_router
from app.api.insights import router as insights_router
from app.api.public import router as public_router
from app.api.streaks import router as streaks_router
from app.api.user_settings import router as user_settings_router
from app.api.users import router as users_router
from app.db_bootstrap import ensure_tables
from app.health import health_payload
from app.middleware.config_guard import ConfigGuardMiddleware
from app.middleware.request_id import RequestIdMiddleware
from app.rate_limit import limiter
from config import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.should_bootstrap_tables:
        ensure_tables()
    yield


app = FastAPI(title="Habit Tracker API", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(ConfigGuardMiddleware)
app.add_middleware(SlowAPIMiddleware)
app.add_middleware(RequestIdMiddleware)

if settings.should_bootstrap_tables:
    ensure_tables()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=settings.cors_allow_credentials,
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
app.include_router(insights_router)
app.include_router(public_router)


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    request_id = getattr(request.state, "request_id", None)
    logger.exception("Database error request_id=%s", request_id)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
def health_check():
    return health_payload()
