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

# Amendment 2026-12-17 (PLAN.md "Permissions", Nishant U): two boards for the held-out transfer test only.
# Same URL forms as the Greenhouse boards above; allowed only by a Policy built with purpose=TRANSFER.
TRANSFER = "heldout-transfer"
TRANSFER_ALLOWED = (
    ("boards-api.greenhouse.io", re.compile(r"/v1/boards/(stitchfix|renttherunway)/jobs"), frozenset({"content=true"})),
    ("boards-api.greenhouse.io", re.compile(r"/v1/boards/(stitchfix|renttherunway)/jobs/\d+"), frozenset({""})),
)
PURPOSES = {None: ALLOWED, TRANSFER: ALLOWED + TRANSFER_ALLOWED}


class PolicyRefused(PermissionError):
    pass


class Policy:
    def __init__(self, root, run_id, purpose=None):
        if purpose not in PURPOSES:
            raise PolicyRefused(f"refused: unknown policy purpose {purpose!r}")
        self.root = Path(root).resolve()
        self.run_id = run_id
        self.purpose = purpose
        self.allowed = PURPOSES[purpose]

    def authorize_fetch(self, url, method="GET"):
        if method != "GET":
            raise PolicyRefused(f"method {method!r} refused: GET only")
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https" or parts.username or parts.password or parts.port or parts.fragment:
            raise PolicyRefused(f"refused: {url!r} (https, no userinfo, port or fragment)")
        for host, path, queries in self.allowed:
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
