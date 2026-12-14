"""Helpers for the Job-Search Agent 4 tests (PLAN.md v1 at 5c89148, effective v2 decisions at c161b57).

Bodies built here are CONSTRUCTED test fixtures, not board results. The only real board data used by the
tests is the saved JS2 snapshot, which `make_base` copies byte-for-byte into a temporary repository.
"""
import json
import pathlib
import shutil

from jsloop.fetch import FetchResult

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS2_TRACE = "runs/js2/2026-11-10T06-33-08Z_normal.json"
SNAP = {
    "klaviyo": "evidence/js2/2026-11-10T06-33-08Z_klaviyo.body",
    "duolingo": "evidence/js2/2026-11-10T06-33-08Z_duolingo.body",
    "patchmypc": "evidence/js2/2026-11-10T06-33-08Z_patchmypc.body",
}
# PLAN.md §11a, "Seeded input check that can actually run" (computed 2026-11-28, not recorded on 11-10).
PLAN_SHA256 = {
    "klaviyo": "d92c86bc074ee6d096f6afe49c7ad4eddca51fe2766fcd855adca086b1b02067",
    "duolingo": "2d26e9d9e8686415ab8f51ecac4302eb273d6c170a13548a972ff50bb74932c7",
    "patchmypc": "4baa68428e69fc3b10cfb9fa4aed433b4cca10f3b4cefd80a92f5c9d958230cf",
}
URLS = {
    "klaviyo": "https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs?content=true",
    "duolingo": "https://boards-api.greenhouse.io/v1/boards/duolingo/jobs?content=true",
    "patchmypc": "https://api.lever.co/v0/postings/patchmypc?mode=json",
}
ATS = {"klaviyo": "greenhouse", "duolingo": "greenhouse", "patchmypc": "lever"}
RESUME = "resumes/aarav-patel.json"

# A JS3-kept Klaviyo posting that the constructed day-2 bodies drop, so memory's "present" goes stale.
DROPPED = ("klaviyo", "7855793003")
CONSTRUCTED_NEW_ID = 99000001


def make_base(tmp_path):
    """A temporary repository holding exact copies of the files a JS4 run may read."""
    base = tmp_path / "repo"
    for rel in (RESUME, JS2_TRACE, *SNAP.values()):
        dest = base / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dest)
    return base


def seeded_raw(board):
    return (ROOT / SNAP[board]).read_bytes()


def seeded_ids(board):
    data = json.loads(seeded_raw(board))
    items = data["jobs"] if ATS[board] == "greenhouse" else data
    return {str(item["id"]) for item in items}


def constructed_gh_job(job_id, title="Backend Engineer", location="Boston, MA"):
    content = "<p>Backend API services in Python, SQL and Docker on AWS.</p>"
    content = content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return {"id": job_id, "title": title, "location": {"name": location}, "content": content,
            "absolute_url": f"https://example.invalid/gh/{job_id}"}


def day2_bodies(*, drop=DROPPED, add_klaviyo=CONSTRUCTED_NEW_ID):
    """CONSTRUCTED day-2 responses: the seeded bodies with one Klaviyo posting removed and one added."""
    bodies = {}
    for board in SNAP:
        data = json.loads(seeded_raw(board))
        if board == "klaviyo":
            data["jobs"] = [j for j in data["jobs"] if (board, str(j["id"])) != drop]
            if add_klaviyo is not None:
                data["jobs"].append(constructed_gh_job(add_klaviyo))
        bodies[board] = json.dumps(data).encode()
    return bodies


class FakeFetcher:
    """Stands in for the network. `responses` maps board -> bytes (a 200) or a FetchResult."""

    def __init__(self, responses, clock=None, seconds_per_request=0.5):
        self.by_url = {URLS[b]: r for b, r in responses.items()}
        self.calls = []
        self.clock = clock
        self.seconds = seconds_per_request

    def __call__(self, url, timeout):
        self.calls.append(url)
        if self.clock is not None:
            self.clock.advance(self.seconds)
        r = self.by_url.get(url)
        if r is None:
            return FetchResult(None, None, "fake fetcher has no response for this URL")
        if isinstance(r, FetchResult):
            return r
        return FetchResult(200, r, None)


class FakeClock:
    def __init__(self, start=0.0):
        self.t = start

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


def now_seq(prefix="2026-11-29T12:00:"):
    """Deterministic wall-clock strings for traces and facts."""
    n = {"i": 0}

    def now():
        n["i"] += 1
        return f"{prefix}{n['i'] % 60:02d}+00:00"
    return now


def unsafe_last_writer_wins(state_path, stale_state, ops):
    """TEST-ONLY UNSAFE CONTROL (PLAN.md §11a): write a stale view back with no version check.

    It exists to show the lost update that the production guard prevents. It is never imported by jsmemory.
    """
    state = json.loads(json.dumps(stale_state))
    for op in ops:
        state["records"][op["key"]] = op["record"]
    state["version"] = stale_state["version"] + 1
    pathlib.Path(state_path).write_text(json.dumps(state))
    return state
