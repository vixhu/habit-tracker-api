"""Turn D1 rows into plain objects Pydantic and service code can read."""

from __future__ import annotations

import json
from datetime import date, datetime, time, timezone

DATE_FIELDS = frozenset({"start_date", "end_date", "completion_date"})
DATETIME_FIELDS = frozenset(
    {
        "last_login_at",
        "created_at",
        "updated_at",
        "deleted_at",
        "expires_at",
        "revoked_at",
        "completed_at",
        "event_date",
        "generated_at",
    }
)
TIME_FIELDS = frozenset({"target_time"})
JSON_FIELDS = frozenset({"event_data", "metadata", "insight_metadata"})


def parse_datetime(value):
    if value is None or isinstance(value, datetime):
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value
    text = str(value).strip().replace("Z", "+00:00")
    if not text:
        return None
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def parse_date(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    return date.fromisoformat(text[:10])


def parse_time(value):
    if value is None or isinstance(value, time):
        return value
    text = str(value).strip()
    if not text:
        return None
    if len(text) == 5:
        text = f"{text}:00"
    return time.fromisoformat(text)


def parse_json(value):
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return {}
        loaded = json.loads(text)
        return loaded if isinstance(loaded, dict) else {"value": loaded}
    return value


def sql_param(value):
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, time):
        return value.isoformat()
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, (dict, list)):
        return json.dumps(value)
    return value


def coerce_row(data: dict) -> dict:
    row = {}
    for key, value in data.items():
        name = str(key)
        if name in DATE_FIELDS:
            row[name] = parse_date(value)
        elif name in DATETIME_FIELDS:
            row[name] = parse_datetime(value)
        elif name in TIME_FIELDS:
            row[name] = parse_time(value)
        elif name in JSON_FIELDS:
            row[name] = parse_json(value)
        else:
            row[name] = value
    if "metadata" in row and "insight_metadata" not in row:
        row["insight_metadata"] = row["metadata"]
    return row


class Row:
    """Attribute and mapping access for one database record."""

    def __init__(self, data: dict):
        coerced = coerce_row(data)
        object.__setattr__(self, "_data", coerced)

    def __getattr__(self, name: str):
        try:
            return self._data[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __getitem__(self, name: str):
        return self._data[name]

    def __contains__(self, name: str) -> bool:
        return name in self._data

    def get(self, name: str, default=None):
        return self._data.get(name, default)

    def keys(self):
        return self._data.keys()

    def to_dict(self) -> dict:
        return dict(self._data)

    def __repr__(self) -> str:
        return f"Row({self._data!r})"
