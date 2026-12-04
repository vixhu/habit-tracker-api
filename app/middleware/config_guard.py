from collections.abc import Awaitable, Callable

from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from config import settings

_EXEMPT_PATHS = frozenset({"/health", "/openapi.json", "/docs", "/redoc"})


class ConfigGuardMiddleware:
    def __init__(
        self,
        app: Callable[[Request, Callable], Awaitable[Response]],
    ) -> None:
        self.app = app

    async def __call__(
        self,
        scope: dict,
        receive: Callable,
        send: Callable,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if (
            path in _EXEMPT_PATHS
            or path.startswith("/health")
            or not settings.runtime_config_errors
        ):
            await self.app(scope, receive, send)
            return

        response = JSONResponse(
            status_code=503,
            content={
                "detail": "Service misconfigured",
                "config_errors": settings.runtime_config_errors,
            },
        )
        await response(scope, receive, send)
