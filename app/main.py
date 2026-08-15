from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.security import OAuth2PasswordBearer
from app.api.auth import router as auth_router

app = FastAPI(
    title="Habit Tracker",
    description="Habit Tracker APIs",
    version="1.0.0",
    root_path="",
    docs_url="/",
    openapi_url="/openapi.json"
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://localhost:3001",
    "http://localhost:8000",
    "https://habits.vichu.xyz",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https://habits.*\.pages\.dev",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title="Habit Tracker",
        version="1.0.0",
        description="Habit Tracker APIs",
        routes=app.routes,
    )

    openapi_schema.setdefault("components", {})
    openapi_schema["components"].setdefault("securitySchemes", {})
    openapi_schema["components"]["securitySchemes"]["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
    }

    for path in openapi_schema.get("paths", {}):
        for method in openapi_schema["paths"][path]:
            openapi_schema["paths"][path][method]["security"] = [{"BearerAuth": []}]

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

from app.api.habits import router as habits_router
from app.api.dashboard import router as dashboard_router
from app.api.analytics import router as analytics_router
from app.api.routines import router as routines_router
from app.api.mood import router as mood_router

app.include_router(auth_router)
app.include_router(habits_router)
app.include_router(dashboard_router)
app.include_router(analytics_router)
app.include_router(routines_router)
app.include_router(mood_router)
