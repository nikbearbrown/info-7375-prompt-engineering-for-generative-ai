"""Permissions (PLAN.md v2 "Permissions"): GET only, to five URL forms; redirects never followed;
writes only inside memory/, notes/ and runs/<run_id>/. A preflight, not an OS sandbox."""
import re
import urllib.parse
from pathlib import Path

ALLOWED = (
    ("boards-api.greenhouse.io", re.compile(r"/v1/boards/(faire|instacart)/jobs"), frozenset({"content=true"})),
    ("boards-api.greenhouse.io", re.compile(r"/v1/boards/(faire|instacart)/jobs/\d+"), frozenset({""})),
    ("api.ashbyhq.com", re.compile(r"/posting-api/job-board/poshmark"), frozenset({""})),
)


class PolicyRefused(PermissionError):
    pass


class Policy:
    def __init__(self, root, run_id):
        self.root = Path(root).resolve()
        self.run_id = run_id

    def authorize_fetch(self, url, method="GET"):
        if method != "GET":
            raise PolicyRefused(f"method {method!r} refused: GET only")
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https" or parts.username or parts.password or parts.port or parts.fragment:
            raise PolicyRefused(f"refused: {url!r} (https, no userinfo, port or fragment)")
        for host, path, queries in ALLOWED:
            if parts.hostname == host and path.fullmatch(parts.path) and parts.query in queries:
                return host
        raise PolicyRefused(f"refused: {url!r} is not one of PLAN.md's allowed hosts and paths")

    def on_redirect(self, status, location):
        raise PolicyRefused(f"redirect refused (HTTP {status} to {location!r}): redirects are never followed")

    def authorize_write(self, rel):
        path = (self.root / rel).resolve()
        bases = (self.root / "memory", self.root / "notes", self.root / "runs" / self.run_id)
        if not any(path.is_relative_to(b.resolve()) for b in bases):
            raise PolicyRefused(f"write refused: {rel!r} is outside memory/, notes/ and runs/{self.run_id}/")
        return path
