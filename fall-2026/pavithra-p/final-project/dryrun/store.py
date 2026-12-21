"""SQLite state: registered workspaces, attempts (with the model request, the application result and
the claim kept as three separate records), decisions and applies (PLAN.md section 6)."""
import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS workspaces (id TEXT PRIMARY KEY, path TEXT NOT NULL, fixture TEXT,
    spec_sha256 TEXT, built_at REAL);
CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY AUTOINCREMENT, workspace_id TEXT,
    request TEXT, commands TEXT, created REAL, revises INTEGER, status TEXT, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY AUTOINCREMENT, attempt_id INTEGER NOT NULL,
    decision TEXT NOT NULL, fingerprint TEXT, screen BLOB, bound TEXT, image TEXT, policy_version TEXT,
    created REAL, used REAL);
CREATE TABLE IF NOT EXISTS applies (id INTEGER PRIMARY KEY AUTOINCREMENT, attempt_id INTEGER, decision_id INTEGER,
    status TEXT, detail TEXT, created REAL);
"""



class NoAttempt(KeyError):
    """An attempt id that is not in the store (A37: `show 7` printed a traceback)."""

    def __str__(self):
        return self.args[0]


def prediction_key(predicted):
    """A prediction in a fixed order, so two equal predictions compare equal."""
    predicted = predicted or {}
    return {k: sorted(predicted.get(k) or []) for k in ("delete", "create", "modify")}


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.dir = self.path.parent
        self.db = sqlite3.connect(str(self.path))
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        cols = [r["name"] for r in self.db.execute("PRAGMA table_info(workspaces)")]
        if "protected" not in cols:  # A33: the protected list is kept here, not only in the marker
            self.db.execute("ALTER TABLE workspaces ADD COLUMN protected TEXT")
        self.db.commit()

    def close(self):
        """Close the database (A37: unclosed connections printed ResourceWarnings)."""
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    # workspaces
    def register_workspace(self, wid, path, fixture, spec_sha256, built_at, protected=None):
        self.db.execute("INSERT INTO workspaces (id, path, fixture, spec_sha256, built_at, protected) "
                        "VALUES (?,?,?,?,?,?)", (wid, path, fixture, spec_sha256, built_at,
                                                 None if protected is None else json.dumps(list(protected))))
        self.db.commit()

    def workspace_at(self, path):
        """The workspace registered at this folder, found by path, not by the marker (PLAN.md A34)."""
        row = self.db.execute("SELECT * FROM workspaces WHERE path=?", (str(path),)).fetchone()
        return dict(row) if row else None

    def workspace(self, wid):
        row = self.db.execute("SELECT * FROM workspaces WHERE id=?", (wid,)).fetchone()
        return dict(row) if row else None

    # attempts
    def add_attempt(self, data):
        cur = self.db.execute(
            "INSERT INTO attempts (workspace_id, request, commands, created, revises, status, data) VALUES (?,?,?,?,?,?,?)",
            (data.get("workspace_id"), data.get("request"), json.dumps(data.get("commands_tokens")),
             data.get("created"), data.get("revises"), data.get("status"), json.dumps(data)))
        self.db.commit()
        return cur.lastrowid

    def update_attempt(self, attempt_id, data):
        self.db.execute("UPDATE attempts SET workspace_id=?, commands=?, status=?, data=? WHERE id=?",
                        (data.get("workspace_id"), json.dumps(data.get("commands_tokens")), data.get("status"),
                         json.dumps(data), attempt_id))
        self.db.commit()

    def attempt(self, attempt_id):
        row = self.db.execute("SELECT data FROM attempts WHERE id=?", (attempt_id,)).fetchone()
        if not row:
            raise NoAttempt(f"no attempt {attempt_id}")
        data = json.loads(row["data"])
        data["id"] = attempt_id
        return data

    def attempts(self):
        return [dict(r) for r in self.db.execute("SELECT id, workspace_id, request, created, revises, status FROM attempts ORDER BY id")]

    def proposals_tried(self, workspace_id, request, exclude=None):
        """[command tokens, prediction] pairs already tried for this request (PLAN.md A24)."""
        rows = self.db.execute("SELECT id, data FROM attempts WHERE workspace_id=? AND request=?",
                               (workspace_id, request)).fetchall()
        out = []
        for r in rows:
            d = json.loads(r["data"])
            if r["id"] != exclude and d.get("commands_tokens") is not None:
                out.append([d["commands_tokens"], prediction_key(d.get("predicted"))])
        return out

    # decisions
    def add_decision(self, attempt_id, decision, fingerprint, screen, bound, image, policy_version, created):
        cur = self.db.execute(
            "INSERT INTO decisions (attempt_id, decision, fingerprint, screen, bound, image, policy_version, created)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (attempt_id, decision, fingerprint, screen, json.dumps(bound, sort_keys=True), image, policy_version, created))
        self.db.commit()
        return cur.lastrowid

    def decision(self, decision_id):
        row = self.db.execute("SELECT * FROM decisions WHERE id=?", (decision_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["bound"] = json.loads(d["bound"]) if d["bound"] else {}
        return d

    def latest_decision(self, attempt_id):
        row = self.db.execute("SELECT id FROM decisions WHERE attempt_id=? ORDER BY id DESC LIMIT 1",
                              (attempt_id,)).fetchone()
        return self.decision(row["id"]) if row else None

    def mark_used(self, decision_id, when):
        self.db.execute("UPDATE decisions SET used=? WHERE id=? AND used IS NULL", (when, decision_id))
        self.db.commit()

    def add_apply(self, attempt_id, decision_id, status, detail, created):
        self.db.execute("INSERT INTO applies (attempt_id, decision_id, status, detail, created) VALUES (?,?,?,?,?)",
                        (attempt_id, decision_id, status, json.dumps(detail), created))
        self.db.commit()
