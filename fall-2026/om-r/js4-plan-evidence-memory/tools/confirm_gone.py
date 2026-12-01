"""One-off, outside the pipeline: confirm check-1 'gone' results with a
DIFFERENT endpoint than S1 used - Greenhouse's single-job endpoint
/v1/boards/<slug>/jobs/<id>. A 404 there is independent confirmation that the
posting is gone; a 200 would mean the board list and the job endpoint disagree.
Bounded: the ids on the command line only. Host checked by js4 check_url.

    python3 tools/confirm_gone.py gitlab:8638232002 gitlab:8621733002 gitlab:8704363002
"""
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4.permissions import check_url  # noqa: E402

assert len(sys.argv) - 1 <= 5, "bounded to 5 requests"
print(f"# {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
for arg in sys.argv[1:]:
    board, id_ = arg.split(":")
    assert board in ("gitlab", "stripe"), "Greenhouse boards only"
    url = check_url(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id_}")
    req = urllib.request.Request(url, headers={"User-Agent": "js4-plan-evidence-memory (INFO7375 coursework)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
            has_title = b'"title"' in body
            print(f"{arg}: HTTP {r.status}, {len(body)} bytes, has a title field: {has_title}")
    except urllib.error.HTTPError as e:
        print(f"{arg}: HTTP {e.code} {e.reason}")
