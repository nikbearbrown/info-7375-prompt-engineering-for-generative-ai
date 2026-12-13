"""JS5 controlled failure (CONTROLLED-FAILURE.md). SEEDED trigger, real check.

Lavanya's prediction (committed in 5e4441f before this file existed): the
liveness check says a posting is live because it still loads, while the
employer has changed a requirement; the filter and Claude judge the same
saved copy and miss it. Her independent check: she opens the employer's
current page herself and compares it with the saved copy.

    python3 -B demos/controlled_failure.py trigger
        SEEDED: makes a stale saved copy of today's shortlisted posting that
        still says "We will sponsor." (as if the employer removed that line
        after the agent saved it). Shows what the agent concludes from it:
        liveness = live (id is in today's listing), gate item rules = pass.
        Writes out/controlled-failure/saved-copy.txt for the hand comparison.

    (Lavanya opens the URL and compares by hand; she records what she saw.)

    python3 -B demos/controlled_failure.py recover
        Re-fetches the employer's board now (one allow-listed GET), builds
        the posting from the current text, diffs it against the saved copy,
        and shows the gate's decision on the refreshed proposal.

Writes only under out/controlled-failure/. No Claude calls.
"""

import copy
import datetime as dt
import difflib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent import approval, corpus, net, providers  # noqa: E402
from agent.policy import Policy  # noqa: E402

PROPOSAL = "out/proposal/2026-12-13.json"
RUN = "runs/2026-12-13T202124Z-live"
OUT = "out/controlled-failure"
SEEDED_LINE = "We will sponsor."


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write(policy, name, text):
    policy.write_bytes(f"{OUT}/{name}", text.encode())


def _listing_ids(key):
    ats, board, _ = key.split("/")
    return {p["id"] for p in corpus.load(ROOT / RUN)
            if p["ats"] == ats and p["board"] == board}


def trigger(policy):
    prop = json.loads((ROOT / PROPOSAL).read_text())
    item = prop["shortlist"][0]
    stale = copy.deepcopy(item)
    stale["description"] = item["description"].rstrip() + "\n\n" + SEEDED_LINE
    stale["authorization_text"] = SEEDED_LINE
    ats, board, pid = item["key"].split("/")
    live = pid in _listing_ids(item["key"])
    findings = approval.item_findings(stale, approval.load_config())
    rec = {"phase": "trigger", "at": _now(), "SEEDED": True,
           "what_was_seeded": f"the saved copy of {item['key']} has the line "
                              f"{SEEDED_LINE!r} appended, standing for an "
                              "older version of the posting",
           "posting": item["key"], "url": item["url"],
           "agent_view": {
               "liveness": "live" if live else "not in listing",
               "liveness_basis": f"id is in the {RUN} listing (C1a); "
                                 "Ashby postings get no direct GET (C1b is "
                                 "Greenhouse/Lever only)",
               "gate_item_findings": findings or "none: sponsorship reads "
                                                 "as a clear yes",
               "stale_fingerprint": approval.fingerprint_of(
                   prop["scope"], [stale])}}
    _write(policy, "saved-copy.txt", stale["description"] + "\n")
    _write(policy, "stale-item.json", json.dumps(stale, indent=1) + "\n")
    _write(policy, "trigger.json", json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1))
    print(f"\nNow compare by hand: open {item['url']} and "
          f"{OUT}/saved-copy.txt")


def recover(policy):
    stale = json.loads((ROOT / OUT / "stale-item.json").read_text())
    prop = json.loads((ROOT / PROPOSAL).read_text())
    ats, board, pid = stale["key"].split("/")
    get = net.make_get(policy)
    r = get(providers.url_for(ats, board), 20)
    if r.status != 200:
        raise SystemExit(f"board GET returned {r.status}; nothing recovered")
    now = [p for p in corpus.READERS[ats](board, json.loads(r.body))
           if p["id"] == pid]
    if not now:
        rec = {"phase": "recover", "at": _now(), "posting": stale["key"],
               "current": "not in the board listing: closed"}
    else:
        cur = copy.deepcopy(stale)
        cur["description"] = now[0]["text"]
        cfg = approval.load_config()
        lists = [p for k in ("refuse_phrases", "yes_phrases",
                             "escalate_phrases", "defer_phrases")
                 for p in cfg.get(k, [])]
        cur["authorization_text"] = " ".join(
            s for s in cur["description"].replace("\n", " ").split(". ")
            if approval._phrase_hit(s, lists))
        diff = "".join(difflib.unified_diff(
            stale["description"].splitlines(True),
            cur["description"].splitlines(True),
            "saved copy (stale, SEEDED)", f"employer board now ({_now()})"))
        _write(policy, "current-copy.txt", cur["description"] + "\n")
        _write(policy, "diff.txt", diff or "(no difference)\n")
        new = approval.build_proposal([cur], prop["scope"], _now())
        rec = {"phase": "recover", "at": _now(), "posting": stale["key"],
               "board_get_status": r.status,
               "changed": approval.changed_items([stale], [cur]),
               "stale_fingerprint": approval.fingerprint_of(prop["scope"],
                                                            [stale]),
               "current_fingerprint": new["fingerprint"],
               "gate_item_findings_now": approval.item_findings(cur, cfg),
               "refreshed_proposal": f"{OUT}/refreshed-proposal.json"}
        _write(policy, "refreshed-proposal.json",
               json.dumps(new, indent=1) + "\n")
    _write(policy, "recover.json", json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    phase = sys.argv[1] if len(sys.argv) > 1 else ""
    if phase not in ("trigger", "recover"):
        raise SystemExit("usage: controlled_failure.py trigger|recover")
    (trigger if phase == "trigger" else recover)(Policy(ROOT))
