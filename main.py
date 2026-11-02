from fastapi import FastAPI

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

app = FastAPI(title="Habit Tracker API")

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
