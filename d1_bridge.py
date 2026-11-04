"""SQLAlchemy connection that runs SQLite statements through the D1 bridge worker."""

import json
from datetime import date, datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from sqlalchemy.exc import OperationalError


def _adapt(value):
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return value


class Cursor:
    def __init__(self, url: str, secret: str):
        self._url = url
        self._secret = secret
        self.description = None
        self.rowcount = -1
        self.lastrowid = None
        self._rows: list[tuple] = []
        self.arraysize = 1

    def execute(self, statement, parameters=None):
        sql = statement.decode("utf-8") if isinstance(statement, bytes) else str(statement)
        if sql.strip().upper() == "PRAGMA READ_UNCOMMITTED":
            self._rows = [(0,)]
            self.description = [("read_uncommitted", None, None, None, None, None, None)]
            self.rowcount = 1
            return self
        params = [_adapt(value) for value in (parameters or ())]
        body = json.dumps({"sql": sql, "params": params}).encode("utf-8")
        request = Request(
            self._url,
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self._secret}",
                "Content-Type": "application/json",
                "User-Agent": "habit-tracker-api",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            try:
                message = json.loads(detail).get("error") or detail
            except json.JSONDecodeError:
                message = detail or exc.reason
            raise OperationalError(sql, params, Exception(message)) from exc
        except URLError as exc:
            raise OperationalError(sql, params, exc) from exc

        if payload.get("error"):
            raise OperationalError(sql, params, Exception(payload["error"]))

        raw_rows = payload.get("rows") or []
        columns = list(payload.get("columns") or [])
        if raw_rows and isinstance(raw_rows[0], dict):
            if not columns:
                columns = list(raw_rows[0].keys())
            self._rows = [tuple(row.get(column) for column in columns) for row in raw_rows]
        else:
            self._rows = [tuple(row) for row in raw_rows]
        self.description = tuple(
            (name, None, None, None, None, None, None) for name in columns
        )
        if not self.description:
            self.description = None
        self.rowcount = payload.get("changes") if payload.get("changes") is not None else len(self._rows)
        self.lastrowid = payload.get("last_row_id")
        return self

    def executemany(self, statement, seq_of_parameters):
        for parameters in seq_of_parameters:
            self.execute(statement, parameters)
        return self

    def fetchone(self):
        if not self._rows:
            return None
        return self._rows.pop(0)

    def fetchall(self):
        rows = self._rows
        self._rows = []
        return rows

    def fetchmany(self, size=None):
        count = self.arraysize if size is None else size
        rows = self._rows[:count]
        self._rows = self._rows[count:]
        return rows

    def close(self):
        self._rows = []


class Connection:
    def __init__(self, url: str, secret: str):
        self._url = url
        self._secret = secret
        self.isolation_level = ""

    def create_function(self, *args, **kwargs):
        return None

    def cursor(self):
        return Cursor(self._url, self._secret)

    def commit(self):
        return None

    def rollback(self):
        return None

    def close(self):
        return None


def connect(url: str, secret: str) -> Connection:
    bridge = url.rstrip("/")
    if not bridge.endswith("/sql"):
        bridge = f"{bridge}/sql"
    return Connection(bridge, secret)
