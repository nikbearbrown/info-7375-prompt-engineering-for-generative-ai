"""The fingerprint demo (APPROVAL.md section 3): one changed posting makes Shreyash's yes not count.

python3 tools/demo_fingerprint.py <decision-id>

PLANTED. The effect boundary asks each posting's own page again (GET, on the allow-list). For one
posting, this script changes the answer after it arrives: "$116,000" becomes "$99,000" in the pay
sentence. The board did not change it; this script did, and the run log says so before the attempt.
The gate must answer INVALID, name the changed fields, write no tracker row and leave the yes unused.
Written by Claude Code on 2026-12-13."""
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from js4 import lookup  # noqa: E402
from js5 import gate, state  # noqa: E402


class PlantedLookup:
    def __init__(self, live, url):
        self.live, self.url = live, url

    def get(self, url, timeout=10):
        status, body = self.live.get(url, timeout=timeout)
        if url == self.url and status == 200:
            job = json.loads(body)
            job["content"] = job["content"].replace("$116,000", "$99,000", 1)
            body = json.dumps(job).encode()
        return status, body


def main(did):
    st = state.State(ROOT)
    rec = st.find_decision(did)
    prop = st.frozen(rec["fingerprint"])
    target = prop["items"][1]
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    st.audit("demo", at=now, label="PLANTED", what=f"the next act is the fingerprint demo: the own-page answer for "
             f"{target['key']} has '$116,000' changed to '$99,000' by tools/demo_fingerprint.py, not by the board")
    v = gate.act_at_boundary(prop, rec, now, st, PlantedLookup(lookup.Live(), target["url"]))
    print(json.dumps({"label": "PLANTED page answer", "changed_posting": target["key"], "status": v.status,
                      "reasons": v.reasons, "changed": v.changed, "decision_used": st.used(did),
                      "tracker_rows_for_decision": sum(1 for r in st.tracker_entries() if r.get("decision_id") == did)},
                     indent=2, ensure_ascii=False))
    return 0 if v.status == gate.INVALID else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
