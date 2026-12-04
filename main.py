import logging
from importlib import import_module

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.d1 import fetch_one
from config import settings
from database import get_db

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Habit Tracker API",
    version="1.0.0",
    description="Habit Tracker API powered by Cloudflare D1",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Application routers

router_modules = [
    "app.api.auth",
    "app.api.habits",
    "app.api.habit_completion",
    "app.api.habit_schedule",
    "app.api.habit_tracking",
    "app.api.dashboard",
    "app.api.streaks",
    "app.api.user_settings",
    "app.api.users",
    "app.api.insights",
    "app.api.public",
]

loaded_routers = []
failed_routers = {}


for module_name in router_modules:
    try:
        module = import_module(module_name)
        app.include_router(module.router)

        loaded_routers.append(module_name)
        logger.info("Loaded router: %s", module_name)

    except Exception as exc:
        failed_routers[module_name] = str(exc)
        logger.exception(
            "Failed to load router: %s", module_name
        )


@app.get("/", tags=["System"])
async def root():
    return {
        "message": "Habit Tracker API is running"
    }


@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "healthy",
        "runtime": "Cloudflare Python Workers",
        "database": "Cloudflare D1",
    }


@app.get("/health/database", tags=["System"])
async def database_health(db=Depends(get_db)):
    result = await fetch_one(db, "SELECT 1 AS connected")
    connected = result is not None and int(result["connected"]) == 1
    return {
        "database": "Cloudflare D1",
        "connected": connected,
    }


@app.get("/health/routers", tags=["System"])
async def router_health():
    return {
        "total": len(router_modules),
        "loaded": len(loaded_routers),
        "failed": len(failed_routers),
        "loaded_routers": loaded_routers,
        "failed_routers": failed_routers,
    }