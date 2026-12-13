"""JS5 Phase 3f: trigger the controlled failure predicted in CONTROLLED_FAILURE.md.

After Deepak's real approval of the day-3 proposal, the pre-action gate check runs with --fresh
--after-approval:
- Two items get real fresh lookups at their sources.
- One approved item (greenhouse:stripe:8243617) is served, SEEDED, the real 404 response body that a
  real day-3 fresh lookup captured for the dead posting greenhouse:stripe:5601879. This simulates the
  employer closing the posting between approval and action.
Then the recovery is staged: the closed item is dropped, a new proposal is fingerprinted, and the gate
shows that the old approval no longer counts.

Run: .venv/bin/python -B scripts/trigger_closure.py
Written by Claude Code (claude-opus-5-5), 2026-12-13."""
import glob
import io
import json
import sys
import urllib.error
from email.message import Message

sys.path.insert(0, ".")
from jobwatch import cli, gate  # noqa: E402
from jobwatch.tools import build_transport  # noqa: E402

PROPOSAL = "proposals/20261213T205808Z-v1.json"
TARGET_KEY = "greenhouse:stripe:8243617"
TARGET_URL = "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8243617"
REAL_404 = sorted(glob.glob("evaluation/day3-real/lookup-bodies/greenhouse_stripe_5601879-*.body"))[0]


class ClosureTransport:
    """Real transport, except TARGET_URL, which gets the captured real 404 body (SEEDED)."""

    def __init__(self, body):
        self.real = build_transport()
        self.body = body
        self.seeded_urls = []

    def open(self, request, timeout=None):
        if request.full_url == TARGET_URL:
            self.seeded_urls.append(request.full_url)
            msg = Message()
            msg["Content-Type"] = "application/json; charset=utf-8"
            raise urllib.error.HTTPError(request.full_url, 404, "SEEDED closure", msg, io.BytesIO(self.body))
        return self.real.open(request, timeout=timeout)


def main():
    body = open(REAL_404, "rb").read()
    print(f"SEEDED: {TARGET_URL} is served the real 404 body from {REAL_404} ({len(body)} bytes): {body.decode()}")
    t = ClosureTransport(body)
    print("$ python -m jobwatch gate --proposal " + PROPOSAL + " --fresh --after-approval --out SEEDED-closure")
    code = cli.main(["gate", "--proposal", PROPOSAL, "--fresh", "--after-approval", "--out", "SEEDED-closure"], opener=t)
    print(f"exit={code}; SEEDED requests intercepted: {t.seeded_urls}")
    out = json.load(open("proposals/20261213T205808Z-v1/gate-SEEDED-closure.json", encoding="utf-8"))
    side = out["lookups"] + ".SEEDED.txt"
    with open(side, "w", encoding="utf-8") as f:
        f.write(f"SEEDED: in {out['lookups']}, the record for {TARGET_KEY} is a simulated closure. Its body is the real "
                f"404 body captured for greenhouse:stripe:5601879 ({REAL_404}); no request reached the source for this "
                f"item. The other records are real lookups.\n")
    print(f"marked SEEDED: {side}")

    # recovery: drop the closed item, re-fingerprint, show the old approval no longer counts
    p = json.load(open(PROPOSAL, encoding="utf-8"))
    closed = [k for k, v in out["items"].items() if v["verdict"] == gate.REFUSE]
    items = [it for it in p["items"] if it["key"] not in closed]
    q = gate.build_proposal(items, p["scope"], p["created_at"], p["expires_at"],
                            proposal_id=p["proposal_id"] + "-recovery", budget=p["attention_budget"])
    rpath = f"proposals/{q['proposal_id']}.json"
    with open(rpath, "w", encoding="utf-8") as f:
        f.write(json.dumps(q, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(f"recovery: dropped {closed}; new proposal {rpath} with {len(items)} items, fingerprint {q['fingerprint']} "
          f"(old {p['fingerprint']})")
    print(f"$ python -m jobwatch gate --proposal {rpath} --lookups {out['lookups']} --out old-approval")
    code2 = cli.main(["gate", "--proposal", rpath, "--lookups", out["lookups"], "--out", "old-approval"])
    print(f"exit={code2}")
    return 0 if (code == 8 and code2 == 8) else 1


if __name__ == "__main__":
    sys.exit(main())
