"""All network access goes through here: allow-listed hosts, a User-Agent, per-host pacing,
bounded retries on 429/5xx, and a SQLite cache. Every response carries its retrieval time.

Set WAYPOINT_NET=0 to forbid network (tests); cached responses are still served.
"""
from contextvars import ContextVar
from . import policy
import hashlib
import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

UA = "Waypoint-course-project/0.1 (INFO 7375 student project)"
ALLOWED_HOSTS = {
    "geocoding-api.open-meteo.com", "api.open-meteo.com", "archive-api.open-meteo.com",
    "router.project-osrm.org", "en.wikivoyage.org", "api.gsa.gov", "api.frankfurter.dev",
    "overpass-api.de", "app.ticketmaster.com", "serpapi.com",
    "en.wikipedia.org", "ja.wikipedia.org", "fr.wikipedia.org", "de.wikipedia.org", "es.wikipedia.org", "it.wikipedia.org",
    "zh.wikipedia.org", "ko.wikipedia.org", "pt.wikipedia.org", "nl.wikipedia.org", "ru.wikipedia.org",
}
MIN_INTERVAL = {"router.project-osrm.org": 1.0, "overpass-api.de": 2.0, "en.wikivoyage.org": 1.0, "en.wikipedia.org": 1.0}
CACHE = Path(os.environ.get("WAYPOINT_CACHE", Path(__file__).resolve().parents[1] / "var" / "cache.sqlite"))
_lock = threading.Lock()
_last = {}


class ToolError(Exception):
    """kind: offline | not_allowed | rate_limited | timeout | http_error | bad_response | no_key | no_quota | not_found"""

    def __init__(self, kind, message, source=None):
        super().__init__(message)
        self.kind, self.source = kind, source

    def as_dict(self):
        return {"error": self.kind, "message": str(self), "source": self.source}


@dataclass
class Fetched:
    data: object
    url: str
    host: str
    retrieved_at: str  # ISO-8601 UTC, when the bytes were actually fetched (not when served from cache)
    cached: bool

    @property
    def retrieved_on(self):
        return self.retrieved_at[:10]


def _db():
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(CACHE)
    c.execute("create table if not exists cache (k text primary key, url text, body text, at text)")
    return c


def _error_text(e):
    """The service's own error message from a JSON error body ({"error": "..."}), if any; max 200 chars."""
    try:
        body = e.read().decode("utf-8", "replace")
        msg = json.loads(body).get("error")
        return str(msg)[:200] if msg else None
    except Exception:
        return None


def _key(url, body):
    return hashlib.sha256((url + "\n" + (body or "")).encode()).hexdigest()


current_owner = ContextVar("current_owner", default=None)


def reserve_call(service):
    """Atomically charge attempts across app and MCP processes sharing the cache."""
    default = {"serpapi": 30, "anthropic": 60}[service]
    limit = int(os.getenv(f"WAYPOINT_{service.upper()}_DAILY", str(default)))
    today = datetime.now(timezone.utc).date().isoformat()
    with _db() as db:
        db.execute("CREATE TABLE IF NOT EXISTS quota (day TEXT, service TEXT, used INTEGER, PRIMARY KEY(day, service))")
        limits = [(service, limit)]
        if current_owner.get():
            per_session = int(os.getenv(f"WAYPOINT_{service.upper()}_SESSION_DAILY", str(default // 2)))
            limits.append((service + ":" + current_owner.get(), per_session))
        for key, cap in limits:
            db.execute("INSERT OR IGNORE INTO quota VALUES (?, ?, 0)", (today, key))
            changed = db.execute("UPDATE quota SET used = used + 1 WHERE day = ? AND service = ? AND used < ?",
                                 (today, key, cap))
            if not changed.rowcount:
                raise ToolError("no_quota", f"{service} daily call limit reached", service)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ToolError("not_allowed", "provider redirects are disabled")


def fetch_json(url, params=None, data=None, ttl_hours=24, headers=None, redact=()):
    """GET (or POST form `data`) and parse JSON. `redact` names query params to hide in the
    recorded URL (API keys)."""
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    host = urllib.parse.urlsplit(url).hostname
    if urllib.parse.urlsplit(url).scheme != "https" or host not in ALLOWED_HOSTS:
        raise ToolError("not_allowed", f"host not allow-listed: {host}")
    try:
        service = policy.authorize_provider(host, params)
    except policy.PermissionDenied as exc:
        raise ToolError("not_allowed", str(exc), host) from exc
    shown = url
    for r in redact:
        if params and r in params:
            shown = shown.replace(urllib.parse.quote_plus(str(params[r])), "REDACTED")
    body = urllib.parse.urlencode(data) if data else None
    k = _key(url, body)

    with _db() as db:
        row = db.execute("select body, at from cache where k=?", (k,)).fetchone()
    if row:
        age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(row[1])).total_seconds() / 3600
        if age_h <= ttl_hours or os.environ.get("WAYPOINT_NET") == "0":
            return Fetched(json.loads(row[0]), shown, host, row[1], True)
    if os.environ.get("WAYPOINT_NET") == "0":
        raise ToolError("offline", f"network disabled and no cached response for {shown}", host)

    delay = 1.0
    for attempt in range(3):
        if service == "serpapi":
            reserve_call(service)
        with _lock:
            wait = MIN_INTERVAL.get(host, 0) - (time.monotonic() - _last.get(host, 0))
            if wait > 0:
                time.sleep(wait)
            _last[host] = time.monotonic()
        req = urllib.request.Request(url, data=body.encode() if body else None,
                                     headers={"User-Agent": UA, "Accept": "application/json", **(headers or {})})
        try:
            with urllib.request.build_opener(NoRedirect()).open(req, timeout=25) as r:
                raw = r.read().decode("utf-8")
            break
        except ToolError:
            raise
        except urllib.error.HTTPError as e:
            said = _error_text(e)
            if said and ("run out of searches" in said or "Invalid API key" in said):
                # quota or key problems: retrying only burns time; say what the service said
                raise ToolError("no_quota" if "run out" in said else "no_key", f"{host}: {said}", host)
            if e.code == 404:
                raise ToolError("not_found", f"404 from {host}", host)
            if e.code in (429, 502, 503, 504) and attempt < 2:
                ra = e.headers.get("Retry-After") if e.headers else None
                wait_s = float(ra) if ra and ra.isdigit() else delay
                time.sleep(min(wait_s, 20)); delay *= 2
                continue
            kind = "rate_limited" if e.code == 429 else "http_error"
            raise ToolError(kind, f"HTTP {e.code} from {host}" + (f": {said}" if said else ""), host)
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < 2:
                time.sleep(delay); delay *= 2
                continue
            raise ToolError("timeout", f"{host}: {e}", host)
        except Exception as e:  # malformed URL etc.: a named failure, never a crash
            raise ToolError("http_error", f"{host}: {type(e).__name__}: {e}", host)
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        raise ToolError("bad_response", f"non-JSON response from {host}", host)
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _db() as db:
        db.execute("insert or replace into cache values (?,?,?,?)", (k, shown, raw, at))
    return Fetched(parsed, shown, host, at, False)
