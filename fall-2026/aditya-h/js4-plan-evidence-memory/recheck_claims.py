"""Re-run the S7 claim checks on a run's SAVED raw files and SAVED Claude replies (no new Claude calls),
with the current checks.py. Used after the not-stated check was fixed (checks v2).
Usage: python3 recheck_claims.py runs/<run-id>
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checks  # noqa: E402
from jobwatch2 import ats  # noqa: E402

run = pathlib.Path(sys.argv[1])
reports = json.loads((run / "reports.json").read_text())
posts = {}
for f in (run / "raw").iterdir():
    board = f.stem.replace("__", "/")
    posts.update({f"{board}:{p['id']}": {**p, "id": f"{board}:{p['id']}"} for p in ats.parse(board.split("/")[0], f.read_bytes())})
rows = []
for w, r in reports.items():
    old = {(c["posting_id"], c.get("claim")): c["status"] for c in r["checks"] if c.get("claim")}
    for e in r["claims"]:
        if e.get("status") != "valid":
            continue
        p = posts[e["posting_id"]]
        for field, c in e["claims"].items():
            if c["status"] == "not stated":
                new = checks.not_stated(p, field)
            elif field == "pay":
                new = checks.pay(p, c)
            else:
                new = checks.quote_in_source(p, c["quote"])
            rows.append({"worker": w, "posting_id": e["posting_id"], "claim": field, "value": c["value"],
                         "as_run": old.get((e["posting_id"], field)), "checks_current": new["status"],
                         "detail": new.get("detail")})
(run / "recheck-claims-v2.json").write_text(json.dumps(rows, indent=1))
changed = [r for r in rows if r["as_run"] != r["checks_current"]]
print(f"{len(rows)} claim checks re-run on saved replies; changed: {len(changed)}")
for r in changed:
    print("  ", r)
