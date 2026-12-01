"""Validate a per-posting liveness endpoint before trusting it (EVIDENCE.md, "Still live").

    python scripts/validate_liveness_endpoint.py --board gleanwork --gone-id <id> --live-id <id> --confirm-network

Sends exactly two GETs (one per id, no retries) through agent/policy.py's allow-listed client.
The endpoint is "usable" only if the known-gone id returns 404 AND the listed id returns 200.
agent/run_js4.py reads evidence/js4/liveness_endpoint_validation_<board>.json and sends
liveness requests only for boards whose file says "usable": true.

Without --confirm-network it prints the two URLs it would request and exits 2 (no network).
"""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone

from _evidence import ROOT, save_evidence  # noqa: F401  (also puts ROOT on sys.path)

import httpx

from agent.policy import PolicyError, make_client
from agent.run_js4 import LIVENESS_URLS

BOARDS = {"gleanwork": "greenhouse:gleanwork", "palantir": "lever:palantir"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--board", required=True, choices=sorted(BOARDS))
    ap.add_argument("--gone-id", required=True, help="an id absent from the latest board list")
    ap.add_argument("--live-id", required=True, help="an id present in the latest board list")
    ap.add_argument("--confirm-network", action="store_true",
                    help="required: you are explicitly approving these two GET requests")
    args = ap.parse_args(argv)

    board_key = BOARDS[args.board]
    urls = {"gone": LIVENESS_URLS[board_key].format(id=args.gone_id),
            "live": LIVENESS_URLS[board_key].format(id=args.live_id)}
    if not args.confirm_network:
        print("REFUSED: no network without --confirm-network. Would send exactly these 2 GETs:")
        for k, u in urls.items():
            print(f"  [{k}] GET {u}")
        return 2

    results = {}
    with make_client() as client:
        for kind, url in urls.items():  # one request each, never retried
            rec = {"url": url, "expected_status": 404 if kind == "gone" else 200}
            try:
                r = client.get(url, follow_redirects=True)
                rec.update(status=r.status_code, redirects=len(r.history), bytes=len(r.content),
                           body_sha256=hashlib.sha256(r.content).hexdigest())
                save_evidence(f"liveness_validation_{args.board}_{kind}_{args.gone_id if kind == 'gone' else args.live_id}.body",
                              r.text)
            except (httpx.HTTPError, PolicyError) as e:
                rec.update(status=None, error=f"{type(e).__name__}: {e}")
            results[kind] = rec

    usable = results["gone"].get("status") == 404 and results["live"].get("status") == 200
    out = {
        "board": board_key,
        "endpoint_template": LIVENESS_URLS[board_key],
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "gone_id": args.gone_id, "live_id": args.live_id,
        "requests_sent": 2,
        "results": results,
        "usable": usable,
        "rule": "usable only if the known-gone id returns 404 and the listed id returns 200",
    }
    stamp = datetime.now().strftime("%Y-%m-%dT%H%M%S")
    p1 = save_evidence(f"liveness_endpoint_validation_{args.board}.json", out)
    p2 = save_evidence(f"liveness_endpoint_validation_{args.board}_{stamp}.json", out)
    print(json.dumps(out, indent=2))
    print(f"saved: {p1} and {p2}")
    return 0 if usable else 1


if __name__ == "__main__":
    sys.exit(main())
