"""Tiny fictional boards, a fake network, and a throwaway project root. Nothing here touches the real network."""
import io
import json
import shutil
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent

BOARDS = [
    {"key": "greenhouse:acme", "platform": "greenhouse", "name": "acme"},
    {"key": "greenhouse:bolt", "platform": "greenhouse", "name": "bolt"},
]


def gh_job(jid, title="Software Engineer", loc="Boston, MA, United States",
           text="We build tools. Entry level welcome. No security clearance is required."):
    return {"id": jid, "title": title, "location": {"name": loc}, "absolute_url": f"https://acme.example/{jid}",
            "content": f"&lt;p&gt;{text}&lt;/p&gt;"}


def gh_board(jobs):
    return json.dumps({"jobs": jobs}).encode()


def make_root(tmp, boards=None):
    root = Path(tmp)
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "config" / "boards.json").write_text(json.dumps(boards or BOARDS), encoding="utf-8")
    shutil.copy(PROJECT / "PLAN.md", root / "PLAN.md")
    (root / "data" / "resume").mkdir(parents=True, exist_ok=True)
    shutil.copy(PROJECT / "data" / "resume" / "rohan-desai.example.json", root / "data" / "resume")
    return root


def write_raw(root, day, files):
    """files: {'greenhouse_acme.json': bytes}. Saved responses for a replay (seeded) day."""
    d = Path(root) / "data" / "raw" / day
    d.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (d / name).write_bytes(body)


class FakeResponse:
    def __init__(self, body):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeNet:
    """opener(req, timeout). routes: url -> bytes | int (HTTP error code). Unknown URL -> 404. Records every call."""

    def __init__(self, routes):
        self.routes, self.calls = dict(routes), []

    def __call__(self, req, timeout=30):
        url = req.full_url
        self.calls.append(url)
        r = self.routes.get(url, 404)
        if isinstance(r, int):
            raise urllib.error.HTTPError(url, r, f"fake {r}", {}, io.BytesIO(b"fake error body"))
        return FakeResponse(r)


GH = "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true"
GH_ONE = "https://boards-api.greenhouse.io/v1/boards/{}/jobs/{}"
