"""Pinned files from JS2 and JS3 (PLAN.md v1.1, section 1), and the path allow-list (section 1, review D11).

Nothing from JS2 or JS3 is imported until `verify()` has checked these hashes. The original
projects are only read, never written.
"""
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JS2 = HERE.parent / "js2-loop-tools-diff"
JS3 = HERE.parent / "js3-filter-tool-score"
RUN_1110 = "runs/run-2026-11-10T043813Z"

PINNED = {
    JS2 / "policy.py": "a7f3e2f384ed963cdbe7be5f21c9dd7f528b86eaa3d80c6363a4622294cc7836",
    JS2 / "providers.py": "f27de4229a3bb3d0bdfa1d6748f26feec1b98ada5b5672d6f912ccaf9ba4a901",
    JS2 / "persona" / "priya-nair.resume.example.json": "a4fdbc960457ba911b9d3b8593400d17ea77f35a33ce2a508128c1694c4493c1",
    JS3 / "job_filter.py": "1786c1031fc0061d2a2d6737fee9a63d92db5aead5cb71a4f6dd76e3ddb58da4",
    JS3 / "postings.py": "7c57f44a54023de0245b66e0fe75711997131bf315fb00177334cf0dd33aabc5",
    JS3 / "rules" / "filter_rules.json": "50eacdb13bd6b9a774c8c0fb2d42d2588c354e6ce2700c34bfce79320ca96f23",
    JS3 / "rules" / "us_locations.json": "8fbadc763851074be5198e1a74b378364f068ff40743033e2131f38447543d7d",
    JS3 / "rules" / "boilerplate.json": "8327bfe3e91a3ac43c82b5cff0319975ee0508d330ed9937e12644d050329916",
    JS2 / RUN_1110 / "raw-greenhouse-anthropic-attempt1-http200.json": "9c705a6bd2889b36ecd08e1f7ca96cf4c385ca7a04a4804ed897aa3457a4670a",
    JS2 / RUN_1110 / "raw-ashby-openai-attempt1-http200.json": "faf9491cab0106cbbddecd891edd191673534b82f08696189183cd2ac928e3f8",
}

# The only URLs a run may request (review D11). JS2's policy then checks method, host and redirects.
LISTING_URLS = {
    "anthropic": "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true",
    "openai": "https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true",
}
LOOKUP_RE = re.compile(r"https://boards-api\.greenhouse\.io/v1/boards/anthropic/jobs/[1-9][0-9]{0,18}")


class PinError(Exception):
    pass


class PathNotAllowed(Exception):
    pass


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify(pinned=None):
    """Every pinned file exists and has its pinned sha256. Returns the list of problems."""
    problems = []
    for path, want in (pinned or PINNED).items():
        if not Path(path).is_file():
            problems.append(f"missing: {path}")
        elif sha256(path) != want:
            problems.append(f"sha256 differs: {path}")
    return problems


def check_url(url):
    if url in LISTING_URLS.values() or LOOKUP_RE.fullmatch(url):
        return url
    raise PathNotAllowed(f"refusing {url!r}: not on the JS4 path allow-list")


def import_reused():
    """After verify() passes: make JS2's policy/providers and JS3's filter importable (read-only)."""
    problems = verify()
    if problems:
        raise PinError("; ".join(problems))
    for d in (JS2, JS3):
        if str(d) not in sys.path:
            sys.path.append(str(d))                 # after this folder, so local names win
    import policy                                   # noqa: F401  JS2
    import providers                                # noqa: F401  JS2
    import job_filter                               # noqa: F401  JS3 (imports JS3's postings)
    return sys.modules["policy"], sys.modules["providers"], sys.modules["job_filter"], sys.modules["postings"]
