"""api: the orders service. Talks to Postgres (through a connection pool) and to the payments service."""
import os
import time
from contextlib import asynccontextmanager

import httpx
import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool, PoolTimeout

from logsetup import setup

log = setup("api")
DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_PASSWORD = os.getenv("DB_PASSWORD", "demo")
POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "5"))
POOL_WAIT_S = float(os.getenv("DB_POOL_WAIT_S", "2"))
STATEMENT_TIMEOUT_MS = int(os.getenv("STATEMENT_TIMEOUT_MS", "2000"))
SLOW_QUERY_MS = int(os.getenv("SLOW_QUERY_MS", "500"))
PAYMENTS_URL = os.getenv("PAYMENTS_URL", "http://payments:8001")
PAYMENTS_TIMEOUT_S = float(os.getenv("PAYMENTS_TIMEOUT_S", "2"))
REPORT_SECONDS = float(os.getenv("REPORT_SECONDS", "1.5"))

CONNINFO = (f"host={DB_HOST} port={DB_PORT} dbname=shop user=postgres password={DB_PASSWORD} connect_timeout=3 "
            f"options='-c statement_timeout={STATEMENT_TIMEOUT_MS}'")
pool = ConnectionPool(CONNINFO, min_size=1, max_size=POOL_SIZE, timeout=POOL_WAIT_S, open=False)


@asynccontextmanager
async def lifespan(app):
    log.info(f"starting; database {DB_HOST}:{DB_PORT}, pool size {POOL_SIZE}")
    pool.open(wait=False)
    try:
        with pool.connection(timeout=5) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS orders (id serial PRIMARY KEY, total numeric NOT NULL)")
            if conn.execute("SELECT count(*) FROM orders").fetchone()[0] == 0:
                conn.execute("INSERT INTO orders (total) SELECT (random() * 100)::numeric(8,2) FROM generate_series(1, 50)")
        log.info("database ready")
    except Exception as e:
        log.error(f"database not reachable at startup: {e}")
    yield
    pool.close()


app = FastAPI(lifespan=lifespan)


def ms_since(t0):
    return int((time.monotonic() - t0) * 1000)


def db_error(route, t0, e):
    """Log a database failure the way a real service would, and turn it into a 503."""
    ms = ms_since(t0)
    first = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
    if isinstance(e, psycopg.errors.QueryCanceled):
        log.error(f"{route} 503 after {ms} ms: db query canceled: {first}")
    elif isinstance(e, PoolTimeout):
        log.error(f"{route} 503 after {ms} ms: no db connection available: {first}")
    else:
        log.error(f"{route} 503 after {ms} ms: database error: {first}")
    return JSONResponse({"error": "database unavailable"}, status_code=503)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/orders")
def orders():
    t0 = time.monotonic()
    try:
        with pool.connection() as conn:
            rows = conn.execute("SELECT id, total FROM orders ORDER BY id DESC LIMIT 20").fetchall()
    except Exception as e:
        return db_error("GET /orders", t0, e)
    ms = ms_since(t0)
    if ms > SLOW_QUERY_MS:
        log.warning(f"slow query: SELECT orders took {ms} ms")
    log.info(f"GET /orders 200 in {ms} ms")
    return {"orders": [{"id": r[0], "total": float(r[1])} for r in rows]}


@app.post("/checkout")
def checkout():
    t0 = time.monotonic()
    try:
        r = httpx.post(f"{PAYMENTS_URL}/charge", json={"amount": 42.0}, timeout=PAYMENTS_TIMEOUT_S)
    except httpx.TimeoutException:
        log.error(f"POST /checkout 502 after {ms_since(t0)} ms: payments call timed out after {PAYMENTS_TIMEOUT_S} s")
        return JSONResponse({"error": "payments timeout"}, status_code=502)
    except httpx.HTTPError as e:
        log.error(f"POST /checkout 502 after {ms_since(t0)} ms: cannot reach payments: {e}")
        return JSONResponse({"error": "payments unreachable"}, status_code=502)
    if r.status_code >= 500:
        log.error(f"POST /checkout 502 after {ms_since(t0)} ms: payments returned {r.status_code}")
        return JSONResponse({"error": "payments failed"}, status_code=502)
    try:
        with pool.connection() as conn:
            conn.execute("INSERT INTO orders (total) VALUES (42.0)")
    except Exception as e:
        return db_error("POST /checkout", t0, e)
    log.info(f"POST /checkout 201 in {ms_since(t0)} ms")
    return JSONResponse({"ok": True}, status_code=201)


@app.get("/report")
def report():
    """A reporting query that holds a database connection for REPORT_SECONDS."""
    t0 = time.monotonic()
    try:
        with pool.connection() as conn:
            conn.execute("SELECT pg_sleep(%s)", (REPORT_SECONDS,))
    except Exception as e:
        return db_error("GET /report", t0, e)
    log.info(f"GET /report 200 in {ms_since(t0)} ms")
    return {"ok": True}
