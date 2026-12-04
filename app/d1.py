"""Native Cloudflare D1 helpers.

Statements use `?` placeholders. JavaScript-backed results are converted with
`to_py()` before they are treated as Python dicts. A local SQLite adapter
implements the same helper entry points for tests.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.rows import Row, sql_param

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


class DatabaseError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def to_py(value):
    """Convert a Pyodide JsProxy, or a nested structure, into Python values."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    converter = getattr(value, "to_py", None)
    if callable(converter):
        try:
            converted = converter()
        except TypeError:
            converted = value
        else:
            if converted is not value:
                return to_py(converted)
    if isinstance(value, dict):
        return {str(key): to_py(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_py(item) for item in value]
    length = getattr(value, "length", None)
    if isinstance(length, int) and not isinstance(value, (bytes, bytearray)):
        try:
            return [to_py(value[index]) for index in range(length)]
        except Exception:
            return value
    return value


def _params(params) -> tuple:
    if params is None:
        return ()
    return tuple(sql_param(value) for value in params)


def _row_from_mapping(value) -> Row | None:
    if value is None:
        return None
    data = to_py(value)
    if isinstance(data, Row):
        return data
    if isinstance(data, dict):
        return Row(data)
    raise DatabaseError("D1 row could not be converted to a dictionary")


def _meta(result) -> dict:
    data = to_py(result)
    if not isinstance(data, dict):
        meta = getattr(result, "meta", None)
        data = {"meta": to_py(meta)} if meta is not None else {}
    meta = data.get("meta") or {}
    if not isinstance(meta, dict):
        meta = to_py(meta) or {}
    return meta if isinstance(meta, dict) else {}


def _last_row_id(meta: dict) -> int:
    for key in ("last_row_id", "lastRowId"):
        if meta.get(key) is not None:
            return int(meta[key])
    return 0


def _changes(meta: dict) -> int:
    for key in ("changes", "rows_written"):
        if meta.get(key) is not None:
            return int(meta[key])
    return 0


def placeholders(count: int) -> str:
    if count < 1:
        raise ValueError("An IN list needs at least one value")
    return ", ".join("?" for _ in range(count))


def clamp_page(limit: int, offset: int, max_limit: int = 100) -> tuple[int, int]:
    safe_limit = min(max(int(limit), 1), max_limit)
    safe_offset = max(int(offset), 0)
    return safe_limit, safe_offset


def _bind(statement, params: tuple):
    if not params:
        return statement
    return statement.bind(*params)


async def _d1_first(db, sql: str, params: tuple):
    statement = _bind(db.prepare(sql), params)
    return await statement.first()


async def _d1_all(db, sql: str, params: tuple):
    statement = _bind(db.prepare(sql), params)
    return await statement.all()


async def _d1_run(db, sql: str, params: tuple):
    statement = _bind(db.prepare(sql), params)
    return await statement.run()


async def fetch_one(db, sql: str, params=()) -> Row | None:
    bound = _params(params)
    try:
        if getattr(db, "is_local_sqlite", False):
            return db.fetch_one(sql, bound)
        return _row_from_mapping(await _d1_first(db, sql, bound))
    except DatabaseError:
        raise
    except Exception as exc:
        raise DatabaseError(str(exc)) from exc


async def fetch_all(db, sql: str, params=()) -> list[Row]:
    bound = _params(params)
    try:
        if getattr(db, "is_local_sqlite", False):
            return db.fetch_all(sql, bound)
        payload = to_py(await _d1_all(db, sql, bound))
        if isinstance(payload, dict):
            raw_rows = payload.get("results") or []
        elif isinstance(payload, list):
            raw_rows = payload
        else:
            raw_rows = []
        return [
            row for item in raw_rows if (row := _row_from_mapping(item)) is not None
        ]
    except DatabaseError:
        raise
    except Exception as exc:
        raise DatabaseError(str(exc)) from exc


async def execute(db, sql: str, params=()) -> dict:
    bound = _params(params)
    try:
        if getattr(db, "is_local_sqlite", False):
            return db.execute(sql, bound)
        if " returning " in f" {sql.lower()} ":
            rows = await fetch_all(db, sql, bound)
            last_row_id = int(rows[0]["id"]) if rows and "id" in rows[0] else 0
            return {"changes": len(rows), "last_row_id": last_row_id, "rows": rows}
        result = await _d1_run(db, sql, bound)
        meta = _meta(result)
        return {
            "changes": _changes(meta),
            "last_row_id": _last_row_id(meta),
            "rows": [],
        }
    except DatabaseError:
        raise
    except Exception as exc:
        raise DatabaseError(str(exc)) from exc


async def insert(db, sql: str, params=()) -> int:
    """Insert a row and return its id.

    `sql` should end with `RETURNING id` so the id does not depend on driver meta.
    """
    if "returning" not in sql.lower():
        raise DatabaseError("insert() requires a RETURNING clause")
    result = await execute(db, sql, params)
    rows = result.get("rows") or []
    if rows:
        return int(rows[0]["id"])
    if result.get("last_row_id"):
        return int(result["last_row_id"])
    raise DatabaseError("Insert did not return an id")


async def execute_batch(db, statements: list[tuple[str, tuple]]) -> list[dict]:
    """Run statements in one atomic D1 batch. An empty list is a no-op."""
    if not statements:
        return []
    normalized = [(sql, _params(params)) for sql, params in statements]
    try:
        if getattr(db, "is_local_sqlite", False):
            return db.execute_batch(normalized)
        prepared = [_bind(db.prepare(sql), params) for sql, params in normalized]
        raw_results = to_py(await db.batch(prepared))
        if not isinstance(raw_results, list):
            raw_results = [raw_results]
        outputs = []
        for item in raw_results:
            data = to_py(item)
            meta = data.get("meta", {}) if isinstance(data, dict) else {}
            if not isinstance(meta, dict):
                meta = {}
            raw_rows = data.get("results") if isinstance(data, dict) else None
            rows = []
            if isinstance(raw_rows, list):
                rows = [
                    row
                    for entry in raw_rows
                    if (row := _row_from_mapping(entry)) is not None
                ]
            outputs.append(
                {
                    "changes": _changes(meta),
                    "last_row_id": _last_row_id(meta),
                    "rows": rows,
                }
            )
        return outputs
    except DatabaseError:
        raise
    except Exception as exc:
        raise DatabaseError(str(exc)) from exc


async def fetch_page(db, sql: str, params=(), limit: int = 50, offset: int = 0):
    safe_limit, safe_offset = clamp_page(limit, offset)
    bound = tuple(params) + (safe_limit, safe_offset)
    return await fetch_all(db, f"{sql} LIMIT ? OFFSET ?", bound)


class LocalDatabase:
    """SQLite stand-in used by tests. It is not the Worker binding."""

    is_local_sqlite = True

    def __init__(self, connection: sqlite3.Connection | None = None):
        self.connection = connection or sqlite3.connect(
            ":memory:", check_same_thread=False
        )
        self.connection.row_factory = sqlite3.Row
        self.connection.isolation_level = None

    def apply_migrations(self) -> None:
        for path in sorted(MIGRATIONS.glob("*.sql")):
            script = path.read_text(encoding="utf-8")
            self.connection.executescript(script)
        self.connection.commit()

    def fetch_one(self, sql: str, params: tuple) -> Row | None:
        cursor = self.connection.execute(sql, params)
        record = cursor.fetchone()
        if record is None:
            return None
        return Row(dict(record))

    def fetch_all(self, sql: str, params: tuple) -> list[Row]:
        cursor = self.connection.execute(sql, params)
        return [Row(dict(record)) for record in cursor.fetchall()]

    def execute(self, sql: str, params: tuple) -> dict:
        cursor = self.connection.execute(sql, params)
        self.connection.commit()
        rows = []
        if cursor.description:
            rows = [Row(dict(record)) for record in cursor.fetchall()]
        return {
            "changes": cursor.rowcount if cursor.rowcount is not None else 0,
            "last_row_id": cursor.lastrowid or 0,
            "rows": rows,
        }

    def execute_batch(self, statements: list[tuple[str, tuple]]) -> list[dict]:
        outputs = []
        try:
            self.connection.execute("BEGIN")
            for sql, params in statements:
                cursor = self.connection.execute(sql, params)
                rows = []
                if cursor.description:
                    rows = [Row(dict(record)) for record in cursor.fetchall()]
                outputs.append(
                    {
                        "changes": cursor.rowcount
                        if cursor.rowcount is not None
                        else 0,
                        "last_row_id": cursor.lastrowid or 0,
                        "rows": rows,
                    }
                )
            self.connection.execute("COMMIT")
        except Exception:
            self.connection.execute("ROLLBACK")
            raise
        return outputs
