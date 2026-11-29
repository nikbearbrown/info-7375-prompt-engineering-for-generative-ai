"""Live GET client and replay client. Redirects are never followed: a 3xx comes back as a status.
The caller authorizes every URL with Policy before calling."""
import json
import socket
import urllib.error
import urllib.request
from pathlib import Path

USER_AGENT = "info7375-js4-coursework (GET only)"


class _NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoFollow)


def live_get(url, timeout):
    """(status, body). HTTP errors and 3xx are returned; timeouts raise TimeoutError and other
    connection failures raise ConnectionError."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
    try:
        with _OPENER.open(request, timeout=max(0.1, timeout)) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, (exc.read() if exc.fp is not None else b"")
    except (socket.timeout, TimeoutError) as exc:
        raise TimeoutError(str(exc)) from exc
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (socket.timeout, TimeoutError)):
            raise TimeoutError(str(exc)) from exc
        raise ConnectionError(str(exc)) from exc


class NotInReplay(Exception):
    pass


class ReplayClient:
    """Serves saved responses from a manifest {url: {"status", "body", "fetched_at"}}.
    "body" is a path relative to the manifest's folder (or absent for a status-only entry)."""

    def __init__(self, manifest_path):
        self.path = Path(manifest_path)
        self.manifest = json.loads(self.path.read_text(encoding="utf-8"))
        self.calls = []

    def __call__(self, url, timeout):
        self.calls.append(url)
        entry = self.manifest.get(url)
        if entry is None:
            raise NotInReplay(url)
        if not entry.get("body"):
            return entry["status"], b"{}"
        path = self.body_path(url)
        try:
            body = path.read_bytes()
        except OSError as exc:
            # A missing saved body is a replay problem, never a transient network error.
            raise NotInReplay(f"{url}: saved body unreadable at {path}: {exc}") from None
        return entry["status"], body

    def body_path(self, url):
        """Resolved, so a '../' path stays short (Windows MAX_PATH; found by the fresh-clone check)."""
        return (self.path.parent / self.manifest[url]["body"]).resolve()

    def has(self, url):
        return url in self.manifest

    def fetched_at(self, url):
        entry = self.manifest.get(url) or {}
        return entry.get("fetched_at")
