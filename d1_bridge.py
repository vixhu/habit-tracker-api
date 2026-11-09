"""SQLAlchemy connection that runs SQLite statements through the D1 bridge worker."""

import json
import re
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


def _returns_rows(sql: str) -> bool:
    return bool(
        re.match(r"^\s*(select|pragma|with|explain)\b", sql, re.I)
        or re.search(r"\breturning\b", sql, re.I)
    )


def _tx_keyword(sql: str) -> str | None:
    head = sql.strip().split(maxsplit=1)[0].upper() if sql.strip() else ""
    if head in {"BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT", "RELEASE"}:
        return head
    return None


class Cursor:
    def __init__(self, connection: "Connection"):
        self._connection = connection
        self.description = None
        self.rowcount = -1
        self.lastrowid = None
        self._rows: list[tuple] = []
        self.arraysize = 1

    @property
    def _url(self) -> str:
        return self._connection._sql_url

    @property
    def _secret(self) -> str:
        return self._connection._secret

    def _apply_payload(self, payload: dict, sql: str) -> None:
        if payload.get("error"):
            raise OperationalError(sql, (), Exception(payload["error"]))
        raw_rows = payload.get("rows") or []
        columns = list(payload.get("columns") or [])
        if raw_rows and isinstance(raw_rows[0], dict):
            if not columns:
                columns = list(raw_rows[0].keys())
            self._rows = [
                tuple(row.get(column) for column in columns) for row in raw_rows
            ]
        else:
            self._rows = [tuple(row) for row in raw_rows]
        self.description = tuple(
            (name, None, None, None, None, None, None) for name in columns
        )
        if not self.description:
            self.description = None
        self.rowcount = (
            payload.get("changes")
            if payload.get("changes") is not None
            else len(self._rows)
        )
        self.lastrowid = payload.get("last_row_id")

    def _post_json(self, url: str, body: dict) -> dict:
        data = json.dumps(body).encode("utf-8")
        request = Request(
            url,
            data=data,
            method="POST",
            headers={
                "Authorization": f"Bearer {self._secret}",
                "Content-Type": "application/json",
                "User-Agent": "habit-tracker-api",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            try:
                message = json.loads(detail).get("error") or detail
            except json.JSONDecodeError:
                message = detail or exc.reason
            raise OperationalError(str(body), (), Exception(message)) from exc
        except URLError as exc:
            raise OperationalError(str(body), (), exc) from exc

    def execute(self, statement, parameters=None):
        sql = (
            statement.decode("utf-8")
            if isinstance(statement, bytes)
            else str(statement)
        )
        if sql.strip().upper() == "PRAGMA READ_UNCOMMITTED":
            self._rows = [(0,)]
            self.description = [
                ("read_uncommitted", None, None, None, None, None, None)
            ]
            self.rowcount = 1
            return self

        params = [_adapt(value) for value in (parameters or ())]

        tx = _tx_keyword(sql)
        if tx == "BEGIN":
            self._connection._in_transaction = True
            self._connection._pending_writes.clear()
            return self
        if tx == "ROLLBACK":
            self._connection._in_transaction = False
            self._connection._pending_writes.clear()
            return self
        if tx == "COMMIT":
            self._connection._flush_pending_writes()
            self._connection._in_transaction = False
            return self
        if tx in {"SAVEPOINT", "RELEASE"}:
            return self

        if self._connection._in_transaction and not _returns_rows(sql):
            self._connection._pending_writes.append({"sql": sql, "params": params})
            self.rowcount = 0
            return self

        payload = self._post_json(
            self._url, {"sql": sql, "params": params, "statements": None}
        )
        self._apply_payload(payload, sql)
        return self

    def executemany(self, statement, seq_of_parameters):
        total = 0
        for parameters in seq_of_parameters:
            self.execute(statement, parameters)
            count = self.rowcount
            if isinstance(count, int) and count > 0:
                total += count
        self.rowcount = total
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
    def __init__(self, base_url: str, secret: str):
        root = base_url.rstrip("/")
        if root.endswith("/sql"):
            root = root[: -len("/sql")]
        self._sql_url = f"{root}/sql"
        self._batch_url = f"{root}/batch"
        self._secret = secret
        self.isolation_level = ""
        self._in_transaction = False
        self._pending_writes: list[dict] = []

    def create_function(self, *args, **kwargs):
        return None

    def cursor(self):
        return Cursor(self)

    def _flush_pending_writes(self) -> None:
        if not self._pending_writes:
            return
        cursor = self.cursor()
        payload = cursor._post_json(
            self._batch_url, {"statements": self._pending_writes}
        )
        if payload.get("error"):
            raise OperationalError("batch", (), Exception(payload["error"]))
        cursor._apply_payload(payload, "batch")
        self._pending_writes.clear()

    def commit(self):
        self._flush_pending_writes()
        self._in_transaction = False

    def rollback(self):
        self._pending_writes.clear()
        self._in_transaction = False

    def close(self):
        return None


def connect(url: str, secret: str) -> Connection:
    bridge = url.rstrip("/")
    if bridge.endswith("/sql"):
        bridge = bridge[: -len("/sql")]
    return Connection(bridge, secret)
