"""SQLite storage for DayThread: schema, connections, sequence numbers and the event log.

Claude's implementation (Opus 5.5, 2026-12-18). Standard library only.
- Every public DayThread call opens its own connection, so several DayThread objects (or threads)
  can share one database file. Writes run inside BEGIN IMMEDIATE transactions, so check-then-write
  steps (for example consuming an approval) are atomic across processes.
- Raw turns are append-only twice over: the application never updates them, and SQLite triggers
  abort any UPDATE or DELETE. daythread.testing.corrupt_turn_text simulates an administrator who
  bypasses both by dropping the trigger.
- `events` is an append-only log of every state change and every refused attempt. Its `seq` is the
  global order used for freshness checks (a snapshot request is fresh only if its seq is greater
  than the review item's latest material change), and it is the audit trail the dashboard shows.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
  seq INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, kind TEXT NOT NULL,
  ref TEXT, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (
  session_id TEXT PRIMARY KEY, client_id TEXT NOT NULL, day TEXT NOT NULL,
  n_turns INTEGER NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS turns (
  turn_id TEXT PRIMARY KEY, session_id TEXT NOT NULL, client_id TEXT NOT NULL, day TEXT NOT NULL,
  turn_index INTEGER NOT NULL, speaker TEXT NOT NULL, text TEXT NOT NULL, sha256 TEXT NOT NULL,
  UNIQUE (session_id, turn_index));
CREATE TRIGGER IF NOT EXISTS turns_no_update BEFORE UPDATE ON turns
  BEGIN SELECT RAISE(ABORT, 'raw_append_only'); END;
CREATE TRIGGER IF NOT EXISTS turns_no_delete BEFORE DELETE ON turns
  BEGIN SELECT RAISE(ABORT, 'raw_append_only'); END;
CREATE TABLE IF NOT EXISTS observations (
  n INTEGER PRIMARY KEY AUTOINCREMENT, observation_id TEXT UNIQUE NOT NULL,
  client_id TEXT NOT NULL, session_id TEXT NOT NULL, day TEXT NOT NULL, turn_id TEXT NOT NULL,
  turn_sha256 TEXT NOT NULL, speaker TEXT NOT NULL, char_start INTEGER NOT NULL,
  char_end INTEGER NOT NULL, quote TEXT NOT NULL, interpretation TEXT NOT NULL,
  created_at TEXT NOT NULL, status TEXT NOT NULL, supersedes TEXT);
CREATE TABLE IF NOT EXISTS reports (
  session_id TEXT PRIMARY KEY, status TEXT NOT NULL, body TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS review_items (
  n INTEGER PRIMARY KEY AUTOINCREMENT, review_item_id TEXT UNIQUE NOT NULL,
  client_id TEXT NOT NULL, session_id TEXT NOT NULL, day TEXT NOT NULL, turn_id TEXT NOT NULL,
  concern_type TEXT NOT NULL, check_row TEXT NOT NULL, evidence TEXT NOT NULL,
  current_proposal_id TEXT, last_change_seq INTEGER NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS proposals (
  n INTEGER PRIMARY KEY AUTOINCREMENT, proposal_id TEXT UNIQUE NOT NULL,
  review_item_id TEXT NOT NULL, version INTEGER NOT NULL, action TEXT NOT NULL,
  created_at TEXT NOT NULL, expires_at TEXT NOT NULL, superseded_by TEXT);
CREATE TABLE IF NOT EXISTS snapshot_requests (
  n INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT UNIQUE NOT NULL,
  review_item_id TEXT NOT NULL, proposal_id TEXT NOT NULL, digest TEXT NOT NULL,
  requested_at TEXT NOT NULL, seq INTEGER NOT NULL, consumed_by TEXT);
CREATE TABLE IF NOT EXISTS decisions (
  n INTEGER PRIMARY KEY AUTOINCREMENT, decision_id TEXT UNIQUE NOT NULL,
  review_item_id TEXT NOT NULL, proposal_id TEXT NOT NULL, snapshot_request_id TEXT NOT NULL,
  snapshot_digest TEXT NOT NULL, decision TEXT NOT NULL, reviewer TEXT NOT NULL, note TEXT NOT NULL,
  decided_at TEXT NOT NULL, expires_at TEXT, seq INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS receipts (
  n INTEGER PRIMARY KEY AUTOINCREMENT, receipt_id TEXT UNIQUE NOT NULL,
  proposal_id TEXT UNIQUE NOT NULL, body TEXT NOT NULL);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(str(db_path), timeout=30, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout = 30000")
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = connect(db_path)
    try:
        con.execute("PRAGMA journal_mode = WAL")
        con.executescript(SCHEMA)
    finally:
        con.close()


@contextmanager
def read(db_path: Path):
    con = connect(db_path)
    try:
        yield con
    finally:
        con.close()


@contextmanager
def write(db_path: Path):
    """One atomic transaction; rolled back if the body raises."""
    con = connect(db_path)
    try:
        con.execute("BEGIN IMMEDIATE")
        try:
            yield con
        except BaseException:
            con.execute("ROLLBACK")
            raise
        con.execute("COMMIT")
    finally:
        con.close()


def event(con: sqlite3.Connection, at: str, kind: str, ref: str | None, detail: dict) -> int:
    cur = con.execute("INSERT INTO events (at, kind, ref, detail) VALUES (?, ?, ?, ?)",
                      (at, kind, ref, json.dumps(detail, sort_keys=True, ensure_ascii=False)))
    return int(cur.lastrowid)


def next_id(con: sqlite3.Connection, table: str, prefix: str) -> str:
    (n,) = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
    return f"{prefix}-{n + 1:04d}"
