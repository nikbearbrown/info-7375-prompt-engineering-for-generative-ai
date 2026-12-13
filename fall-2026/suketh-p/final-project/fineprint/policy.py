"""The capture's network policy, enforced in code (DESIGN.md 5.8; plan Task 3).

A request may be sent only when an approval names this run and a request limit (on the command
line, --approve RUN_ID:MAX), and only as an HTTPS GET to one of the exact board endpoints the run
was configured with, on the two allowed hosts. Every request sent counts against the limit.
Files are written only inside the run's own folder, runs/<run_id>/. The path rules are JS5's
(jobwatch/policy.py at 41098bdf, Policy.check_file): a path with '..', a symlink anywhere below
the project folder, or a path that lands outside the project is refused, even when it would end
up inside the run folder. Every refusal raises jobwatch.errors.PolicyDenied naming the rule that
fired, so a refusal can be explained.

Only the network policy is here. The action policy of the agent loop waits for the student's
contract and tests (Phase 2)."""

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from jobwatch.errors import PolicyDenied

ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io", "api.ashbyhq.com"})
RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_LIMIT = re.compile(r"[0-9]+")


@dataclass(frozen=True)
class NetworkApproval:
    """The student's approval for one live run: its ID and the most requests it may send.
    On the command line: --approve RUN_ID:MAX. In tests it is a SIMULATED fixture."""

    run_id: str
    max_requests: int

    @classmethod
    def parse(cls, text):
        run_id, separator, limit = str(text).partition(":")
        if not separator or not RUN_ID.fullmatch(run_id) or not _LIMIT.fullmatch(limit) or int(limit) < 1:
            raise ValueError(f"an approval looks like RUN_ID:MAX, with MAX a whole number of requests "
                             f"from 1 up, not {text!r}")
        return cls(run_id, int(limit))

    def __str__(self):
        return f"{self.run_id}:{self.max_requests}"


def _inside(path, folder):
    """A path relation, not a string prefix: runs/R2-x is not inside runs/R2."""
    return path == folder or folder in path.parents


def _symlink_in_path(root, full):
    """The first existing component between the project folder and the target that is a
    symlink, or None. Components that do not exist yet cannot be links."""
    current = root
    for part in full.relative_to(root).parts:
        current = current / part
        if current.is_symlink():
            return current
        if not current.exists():
            return None
    return None


class NetworkPolicy:
    def __init__(self, root, run_id, approved_urls, approval):
        self.root = Path(root).resolve()
        self.run_id = run_id
        self.approved_urls = frozenset(approved_urls)
        self.approval = approval
        self.requests_used = 0

    # Requests -------------------------------------------------------------------------------

    def check_approval(self):
        """None when an approval names this run; otherwise PolicyDenied ('approval' or 'run')."""
        approval = self.approval
        if approval is None:
            raise PolicyDenied("approval", "no approval names this run; a request needs --approve RUN_ID:MAX")
        if not isinstance(approval, NetworkApproval):
            raise PolicyDenied("approval", f"{approval!r} is not an approval of the form RUN_ID:MAX")
        if approval.run_id != self.run_id:
            raise PolicyDenied("run", f"the approval names run {approval.run_id!r}, not this run ({self.run_id!r})")

    def _check_limit(self):
        if self.requests_used >= self.approval.max_requests:
            raise PolicyDenied("limit", f"the approval allows {self.approval.max_requests} request(s) and "
                                        f"{self.requests_used} have been sent")

    def check_request(self, method, url):
        """None when the request may be sent; otherwise PolicyDenied naming the rule."""
        self.check_approval()
        if method != "GET":
            raise PolicyDenied("method", f"{method} {url}: only GET is allowed")
        parts = urlsplit(url)
        if parts.scheme != "https":
            raise PolicyDenied("scheme", f"{url}: only https is allowed")
        host = parts.hostname or ""
        try:
            has_port = parts.port is not None
        except ValueError:
            has_port = True
        if parts.username is not None or parts.password is not None or has_port or host not in ALLOWED_HOSTS:
            raise PolicyDenied("host", f"{url}: host {host!r} is not on the allow-list")
        if url not in self.approved_urls:
            raise PolicyDenied("endpoint", f"{url} is not a board endpoint configured for this run")
        self._check_limit()

    def count_request(self):
        """Count one request against the approval's limit, before it is sent."""
        self.check_approval()
        self._check_limit()
        self.requests_used += 1

    # Files ----------------------------------------------------------------------------------

    def check_write(self, path):
        """The resolved path when it may be written; otherwise PolicyDenied naming the rule."""
        given = Path(path)
        if ".." in given.parts:
            raise PolicyDenied("parent-traversal", f"{path}: paths containing '..' are refused")
        full = given if given.is_absolute() else self.root / given
        if not _inside(full, self.root):
            raise PolicyDenied("outside-project", f"{path} is outside the project folder")
        link = _symlink_in_path(self.root, full)
        if link is not None:
            raise PolicyDenied("symlink", f"{path}: {link.relative_to(self.root).as_posix()} is a symlink")
        resolved = full.resolve()
        if not _inside(resolved, self.root):
            raise PolicyDenied("outside-project", f"{path} resolves outside the project folder")
        valid_run = isinstance(self.run_id, str) and RUN_ID.fullmatch(self.run_id)
        if valid_run and _inside(resolved, self.root / "runs" / self.run_id):
            return resolved
        raise PolicyDenied("not-writable", f"{path} is not inside this run's folder (runs/{self.run_id}/)")
