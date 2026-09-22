"""Assert the routes Today, auth, and analytics depend on are in the OpenAPI spec."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app


REQUIRED = {
    "/habits/today": {"get"},
    "/habits/{habit_id}/completions": {"get", "post"},
    "/habits/{habit_id}/completions/{completion_id}": {"delete"},
    "/auth/me": {"get"},
    "/auth/resend-otp": {"post"},
    "/auth/refresh": {"post"},
    "/auth/logout": {"post"},
    "/auth/forgot-password": {"post"},
    "/auth/reset-password": {"post"},
    "/mood/": {"get", "post"},
    "/mood/{log_date}": {"get"},
    "/routines/{routine_id}": {"put", "delete"},
    "/dashboard/summary": {"get"},
    "/analytics/habits/{habit_id}": {"get"},
}


def main():
    spec = app.openapi()
    missing = []
    for path, methods in REQUIRED.items():
        operations = spec["paths"].get(path)
        if not operations:
            missing.append(f"{path} missing")
            continue
        for method in methods:
            operation = operations.get(method)
            if not operation:
                missing.append(f"{method.upper()} {path} missing")
                continue
            if path in {"/dashboard/summary", "/analytics/habits/{habit_id}", "/habits/today"}:
                schema = (
                    operation.get("responses", {})
                    .get("200", {})
                    .get("content", {})
                    .get("application/json", {})
                    .get("schema")
                )
                if not schema:
                    missing.append(f"{method.upper()} {path} has an empty 200 schema")
    if missing:
        raise SystemExit("\n".join(missing))
    print("openapi ok", len(REQUIRED), "routes")


if __name__ == "__main__":
    main()
