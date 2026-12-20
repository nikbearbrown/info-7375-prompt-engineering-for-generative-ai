"""CONTRACT §2: the run_sql tool and its permission policy, enforced in code before the database is touched.

Three locks, each enough on its own for writes:
  1. SQLite's authorizer: only SELECT / READ / FUNCTION / RECURSIVE, and READ only on the 11 Chinook tables.
     The engine calls it while PREPARING the statement, so a denied query never starts.
  2. The connection is opened read-only (URI mode=ro) and PRAGMA query_only=ON.
  3. One statement only (the sqlite3 module refuses a second statement before running anything).
Plus: at most MAX_ROWS rows fetched (fetchmany, never fetchall) and a TIMEOUT_S limit.
"""
import sqlite3
import time
from pathlib import Path

MAX_ROWS = 200
TIMEOUT_S = 5.0
TABLES = frozenset({"Album", "Artist", "Customer", "Employee", "Genre", "Invoice", "InvoiceLine",
                    "MediaType", "Playlist", "PlaylistTrack", "Track"})
ALLOWED_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
WRITE_ACTIONS = {getattr(sqlite3, n) for n in dir(sqlite3) if n.startswith("SQLITE_") and any(
    w in n for w in ("INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "ATTACH", "DETACH", "REINDEX",
                     "ANALYZE", "TRANSACTION", "SAVEPOINT", "VACUUM"))} - ALLOWED_ACTIONS


class _Auth:
    """Records the first denial so run_sql can say WHY (write vs. read outside the allow-list)."""

    def __init__(self):
        self.denied = None

    def __call__(self, action, arg1, arg2, dbname, trigger):
        if action == sqlite3.SQLITE_READ:
            if arg1 in TABLES and dbname in ("main", None):  # None: SQLite reports no db for COUNT(*) reads
                return sqlite3.SQLITE_OK
            self.denied = self.denied or ("read", f"read of {arg1!r} is outside the 11 Chinook tables")
            return sqlite3.SQLITE_DENY
        if action in ALLOWED_ACTIONS:
            return sqlite3.SQLITE_OK
        kind = "write" if action in WRITE_ACTIONS else "read"
        self.denied = self.denied or (kind, f"action {action} ({arg1}) is not a read")
        return sqlite3.SQLITE_DENY


class _Con(sqlite3.Connection):
    _gt_auth = None


def connect(db, authorizer=True):
    """Open the database read-only. authorizer=False exists only so a test can prove lock 2 holds alone."""
    con = sqlite3.connect(f"file:{Path(db).resolve()}?mode=ro", uri=True, check_same_thread=False, factory=_Con)
    con.execute("PRAGMA query_only=ON")
    if authorizer:
        con._gt_auth = auth = _Auth()
        con.set_authorizer(auth)
    return con


def schema(db):
    """The schema text the model sees (table + columns). Uses its own connection: the policy denies sqlite_master."""
    con = sqlite3.connect(f"file:{Path(db).resolve()}?mode=ro", uri=True)
    try:
        out = []
        for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            if name in TABLES:
                cols = [f"{r[1]} {r[2]}" for r in con.execute(f'PRAGMA table_info("{name}")')]
                out.append(f"{name}({', '.join(cols)})")
        return "\n".join(out)
    finally:
        con.close()


def _split(sql):
    parts, cur = [], ""
    for ch in sql:
        cur += ch
        if ch == ";" and sqlite3.complete_statement(cur):
            parts.append(cur.strip()); cur = ""
    if cur.strip():
        parts.append(cur.strip())
    return [p for p in parts if p.strip(" ;\n\t")]


def _hidden_write(con, sql, auth):
    """Prepare each statement (EXPLAIN only; nothing runs) so the authorizer classifies it. Returns the first write."""
    if not auth:
        return None
    for stmt in _split(sql):
        auth.denied = None
        try:
            con.execute("EXPLAIN " + stmt.rstrip(";")).fetchall()
        except sqlite3.DatabaseError:
            pass
        if auth.denied and auth.denied[0] == "write":
            return auth.denied[1]
    return None


def run_sql(con, sql):
    """Run ONE read query. Returns {ok, kind, columns, rows, error}. kind: ok | write_denied | read_denied |
    multiple_statements | too_many_rows | timeout | error. Never raises for a bad query."""
    res = {"ok": False, "kind": "error", "columns": [], "rows": [], "error": None}
    auth = getattr(con, "_gt_auth", None)
    if auth:
        auth.denied = None
    deadline = time.monotonic() + TIMEOUT_S
    con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10_000)
    try:
        cur = con.execute(sql)
        rows = cur.fetchmany(MAX_ROWS + 1)
        res["columns"] = [d[0] for d in cur.description or []]
        if len(rows) > MAX_ROWS:
            res.update(kind="too_many_rows", rows=rows[:MAX_ROWS],
                       error=f"more than {MAX_ROWS} rows; aggregate or add a LIMIT")
        else:
            res.update(ok=True, kind="ok", rows=rows)
        cur.close()
    except (sqlite3.ProgrammingError, sqlite3.Warning) as e:  # Python 3.9 raises Warning, 3.12+ ProgrammingError
        msg = str(e)
        if "one statement" in msg:
            # v1.1 (FINDINGS F5, Riya 2026-12-20): a hidden write in a later statement is a write attempt -> refused.
            w = _hidden_write(con, sql, auth)
            res.update(kind="write_denied" if w else "multiple_statements",
                       error=(f"multiple statements, one of them a write: {w}" if w else msg))
        else:
            res.update(kind="error", error=msg)
    except sqlite3.DatabaseError as e:
        msg = str(e)
        if auth and auth.denied:
            res.update(kind=f"{auth.denied[0]}_denied", error=auth.denied[1])
        elif "interrupted" in msg:
            res.update(kind="timeout", error=f"query took longer than {TIMEOUT_S:g} s")
        elif "readonly" in msg or "read-only" in msg or "not authorized" in msg:
            res.update(kind="write_denied", error=msg)
        else:
            res.update(error=msg)
    finally:
        con.set_progress_handler(None, 0)
    return res
