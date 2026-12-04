"""Small in-process limiter. SlowAPI is not used in the Worker."""

from __future__ import annotations

import functools
import time
from collections import defaultdict

from fastapi import HTTPException, Request

_HITS: dict[str, list[float]] = defaultdict(list)
_WINDOWS = {
    "second": 1,
    "minute": 60,
    "hour": 3600,
    "day": 86400,
}


def _parse(spec: str) -> tuple[int, float]:
    count_text, _, unit = spec.partition("/")
    window = _WINDOWS.get(unit.strip().rstrip("s"), 60)
    return int(count_text), float(window)


def _client_key(request: Request, name: str) -> str:
    forwarded = request.headers.get("cf-connecting-ip")
    if not forwarded and request.client is not None:
        forwarded = request.client.host
    return f"{forwarded or 'unknown'}:{name}"


class _Limiter:
    def limit(self, spec: str):
        return limit(spec)


limiter = _Limiter()


def limit(spec: str):
    maximum, window = _parse(spec)

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            request = kwargs.get("request")
            if request is None:
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break
            if request is not None:
                key = _client_key(request, func.__name__)
                now = time.monotonic()
                recent = [stamp for stamp in _HITS[key] if now - stamp < window]
                if len(recent) >= maximum:
                    raise HTTPException(status_code=429, detail="Rate limit exceeded")
                recent.append(now)
                _HITS[key] = recent
            return await func(*args, **kwargs)

        return wrapper

    return decorator
