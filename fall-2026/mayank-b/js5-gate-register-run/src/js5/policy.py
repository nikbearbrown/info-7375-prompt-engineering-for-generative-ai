"""JS5 permission policy: the JS4 host allow-list (GET, https, exact host, no redirects) and the
JS5 write roots. Refusals raise PolicyError. Adapted from js4-plan-evidence-memory/src/js4/policy.py."""
from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlsplit

ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io", "api.ashbyhq.com"})
ALLOWED_METHODS = frozenset({"GET"})
WRITE_ROOTS = ("runs", "proposals", "decisions", "shortlist", "state/consumed")
READ_ONLY_OUTSIDE = ("../js3-filter-tool-score/runs", "../js4-plan-evidence-memory/runs", "../js4-plan-evidence-memory/scripts")


class PolicyError(Exception):
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason, self.detail = reason, detail


def check_url(url: str, method: str = "GET") -> str:
    if method.upper() not in ALLOWED_METHODS:
        raise PolicyError("method-not-allowed", method)
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise PolicyError("scheme-not-https", url)
    if parts.username or parts.password or parts.port not in (None, 443):
        raise PolicyError("host-not-allowed", url)
    if (parts.hostname or "") not in ALLOWED_HOSTS:   # exact match, never a suffix
        raise PolicyError("host-not-allowed", parts.hostname or url)
    return url


def write_path(root, target) -> Path:
    """Resolve `target` under `root` and refuse anything outside the JS5 write roots (symlinks resolved)."""
    root = Path(os.path.abspath(root)).resolve()
    path = (root / target).resolve()
    for r in WRITE_ROOTS:
        base = (root / r).resolve()
        if path != base and path.is_relative_to(base):
            return path
    raise PolicyError("outside-write-root", str(target))
