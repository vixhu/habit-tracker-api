import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

from app.api import analytics, auth, dashboard, habits, mood, routines
from app.config import settings


app = FastAPI(
    title="Habits APIs",
    description="Backend Service API for the Habits Application",
    version="1.0.0",
    docs_url="/" if settings.docs_enabled else None,
    redoc_url=None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
    redirect_slashes=False,
)

origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://localhost:3001",
    "http://localhost:8000",
    "https://habits.vichu.xyz",
]

if settings.cors_origins:
    for origin in settings.cors_origins.split(","):
        cleaned = origin.strip()
        if cleaned and cleaned not in origins:
            origins.append(cleaned)

origin_regex = (
    r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$|"
    r"^https://habits.*\.pages\.dev$"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _cors_headers_for_request(request):
    origin = request.headers.get("origin")
    if not origin:
        return {}
    if origin in origins or origin.endswith(".pages.dev"):
        return {
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Credentials": "true",
        }
    return {}


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=_cors_headers_for_request(request),
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logging.exception("Unhandled server error")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
        headers=_cors_headers_for_request(request),
    )


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title="Habits APIs",
        version="1.0.0",
        description="Backend Service API for the Habits Application",
        routes=app.routes,
    )

    openapi_schema.setdefault("components", {})
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
        }
    }

    public_paths = {
        "/",
        "/health",
        "/auth/login",
        "/auth/register",
        "/auth/verify-email",
        "/auth/check-username/{username}",
        "/auth/check-email/{email}",
        "/auth/resend-otp",
        "/auth/refresh",
        "/auth/logout",
        "/auth/forgot-password",
        "/auth/reset-password",
    }
    for path, operations in openapi_schema["paths"].items():
        for method, operation in operations.items():
            if not isinstance(operation, dict):
                continue
            if path in public_paths:
                operation["security"] = []
            else:
                operation["security"] = [{"BearerAuth": []}]

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


@app.get("/health")
def health():
    return {"status": "ok"}


if not settings.docs_enabled:
    @app.get("/")
    def root():
        return {"status": "ok"}


app.include_router(auth.router)
app.include_router(habits.router)
app.include_router(dashboard.router)
app.include_router(analytics.router)
app.include_router(routines.router)
app.include_router(mood.router)
