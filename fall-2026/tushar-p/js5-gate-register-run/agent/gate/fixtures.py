"""Deterministic SYNTHETIC controlled fixtures for the JS5 evaluation (APPROVAL.md §5).

Every file written here is labeled synthetic inside its own bytes ("_synthetic_label") and
describes the saved evidence it was derived from and the exact alteration. Real observation
dates are kept; nothing is made to look current.

    .venv/bin/python -m agent.gate.fixtures        (writes evaluation/fixtures/, refuses to overwrite)
"""

import copy
import html
import json
import sys
from pathlib import Path

from agent import PROJECT_DIR

from . import canonical

D2 = "../js4-plan-evidence-memory/evidence/runs/live-day2/run-20261204T175113Z-77684b"
D2_RAW = {"greenhouse/stripe": f"{D2}/raw/greenhouse/stripe/attempt-1.raw",
          "ashby/notion": f"{D2}/raw/ashby/notion/attempt-1.raw"}
D2_META = {k: v.replace(".raw", ".meta.json") for k, v in D2_RAW.items()}
MEMORY = "../js4-plan-evidence-memory/evidence/runs/live-day2/memory.json"
REAL_404 = f"{D2}/lookups/greenhouse/stripe/5601879/attempt-1.raw"
NOTION_SENTENCE_SOURCE = ("ashby/notion", "00f42dd8-c3b3-45cf-829e-550b675b3dd8", 5902)
NOTION_SENTENCE = ("This position requires authorization to work in the United States without employer "
                   "sponsorship now or in the future.")
OUT = "evaluation/fixtures"


def _job(root: Path, board: str, posting_id: str) -> dict:
    data = json.loads((root / D2_RAW[board]).read_bytes())
    jobs = [j for j in data["jobs"] if str(j["id"]) == posting_id]
    assert len(jobs) == 1, (board, posting_id)
    return jobs[0]


def _raw(job: dict, label: str) -> bytes:
    return (json.dumps({"_synthetic_label": label, "jobs": [job]}, ensure_ascii=False, sort_keys=True) + "\n").encode()


def _meta(root: Path, board: str, label: str) -> bytes:
    meta = json.loads((root / D2_META[board]).read_bytes())
    meta = {**meta, "label": "synthetic-fixture", "_synthetic_label": label,
            "raw_path": "(fixture) raw/" + board + "/attempt-1.raw", "body_bytes": None}
    return (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode()


def build_fixtures(root) -> dict[str, bytes]:
    """Relative path -> bytes for every fixture file."""
    root = Path(root)
    files = {}

    def listing(name, board, job, label, sub=""):
        base = f"{OUT}/{name}{sub}/raw/{board}"
        files[f"{base}/attempt-1.raw"] = _raw(job, label)
        files[f"{base}/attempt-1.meta.json"] = _meta(root, board, label)

    # mandatory no-sponsorship, isolated: eligible keep + the real Notion sentence
    src = f"{D2_RAW['ashby/notion']} ({NOTION_SENTENCE_SOURCE[1]} @{NOTION_SENTENCE_SOURCE[2]})"
    job = copy.deepcopy(_job(root, "ashby/notion", "d82a0b31-59b8-4699-ae8d-6fb3fe47518c"))
    job["descriptionPlain"] = job["descriptionPlain"].rstrip("\n") + "\n\n" + NOTION_SENTENCE + "\n"
    listing("nosponsor-notion-d82a0b31", "ashby/notion", job,
            "SYNTHETIC CONTROLLED FIXTURE. Derived from saved day-2 Notion posting d82a0b31-59b8-4699-ae8d-6fb3fe47518c "
            f"({D2_RAW['ashby/notion']}). Alteration: appended to descriptionPlain the real day-2 sentence from {src}. "
            "Purpose: isolate the sponsorship check on an otherwise eligible posting.")
    job = copy.deepcopy(_job(root, "greenhouse/stripe", "7476555"))
    job["content"] = job["content"] + "\n" + html.escape("<p>" + NOTION_SENTENCE + "</p>", quote=False)
    listing("nosponsor-stripe-7476555", "greenhouse/stripe", job,
            "SYNTHETIC CONTROLLED FIXTURE. Derived from saved day-2 Stripe posting 7476555 "
            f"({D2_RAW['greenhouse/stripe']}). Alteration: appended an HTML-escaped <p> with the real day-2 Notion "
            f"sentence from {src} to content. Purpose: isolate the sponsorship check on an otherwise eligible posting.")
    # conflicting location evidence, isolated: eligible keep + the real conflict's location text
    for pid, loc, mirror in (("8131144", "Toronto, Canada", "7943804"), ("6042172", "Toronto", "8112043")):
        job = copy.deepcopy(_job(root, "greenhouse/stripe", pid))
        old = job["location"]["name"]
        job["location"] = {**job["location"], "name": loc}
        listing(f"location-stripe-{pid}", "greenhouse/stripe", job,
                f"SYNTHETIC CONTROLLED FIXTURE. Derived from saved day-2 Stripe posting {pid} ({D2_RAW['greenhouse/stripe']}). "
                f"Alteration: location.name {old!r} -> {loc!r} (the location text of real disagreement {mirror}); "
                "offices[].name unchanged (contains 'US'). Purpose: isolate the location-conflict check.")
    # confirmed gone, isolated: real day-2 text, synthetic newer 404 status record
    memory = json.loads((root / MEMORY).read_bytes())
    real_404 = (root / REAL_404).read_bytes()
    for pid in ("8128744", "7235875"):
        name = f"gone-stripe-{pid}"
        key = f"greenhouse/stripe/{pid}"
        entry = copy.deepcopy(memory["postings"][key])
        label = (f"SYNTHETIC CONTROLLED FIXTURE. Status store derived from saved JS4 memory v3 ({MEMORY}) entry {key}. "
                 "Alteration: the real day-2 'live' status moved to history; a SYNTHETIC newer status 'gone' added, "
                 "backed by a synthetic lookup whose body is the real 404 response bytes of lookup 5601879 "
                 f"({REAL_404}). Purpose: isolate the confirmed-gone check on an otherwise eligible posting.")
        entry["history"] = entry.get("history", []) + [{"field": "status", **entry["status"]}]
        entry["status"] = {"value": "gone", "observed_at": "2026-12-04T17:51:20.000000Z",
                           "source": "lookup:SYNTHETIC-fixture",
                           "evidence": f"lookups/greenhouse/stripe/{pid}/attempt-1.meta.json",
                           "note": "SYNTHETIC: HTTP 404 from the single-job lookup"}
        store = {"_synthetic_label": label, "format": memory["format"],
                 "boards": {"greenhouse/stripe": memory["boards"]["greenhouse/stripe"]}, "postings": {key: entry}}
        files[f"{OUT}/{name}/memory.json"] = (json.dumps(store, indent=2, sort_keys=True) + "\n").encode()
        files[f"{OUT}/{name}/lookups/greenhouse/stripe/{pid}/attempt-1.raw"] = real_404
        files[f"{OUT}/{name}/lookups/greenhouse/stripe/{pid}/attempt-1.meta.json"] = (json.dumps({
            "_synthetic_label": label, "label": "synthetic-fixture", "target": f"lookup {pid}",
            "url": f"https://boards-api.greenhouse.io/v1/boards/stripe/jobs/{pid}", "attempt": 1,
            "observed_at": "2026-12-04T17:51:20.000000Z", "kind": "response", "status": 404}, indent=2,
            sort_keys=True) + "\n").encode()
    # changed after my yes: pre = extracted posting, post = one bound item changed
    job = _job(root, "ashby/notion", "06c2599d-4dd5-4f97-843f-7194b546f042")
    base_label = ("SYNTHETIC CONTROLLED FIXTURE. Extracted from saved day-2 Notion listing "
                  f"({D2_RAW['ashby/notion']}): only posting 06c2599d-4dd5-4f97-843f-7194b546f042, re-serialized.")
    listing("changed-notion-06c2599d", "ashby/notion", job, base_label + " State: before my yes (unchanged fields).",
            sub="/pre")
    changed = copy.deepcopy(job)
    changed["title"] = job["title"] + " (Updated)"
    listing("changed-notion-06c2599d", "ashby/notion", changed,
            base_label + " State: after my yes. Alteration: title gained ' (Updated)' (one posting fact).", sub="/post")
    job = _job(root, "ashby/notion", "ca74504a-9b91-4ce3-b0df-97919b46e749")
    label = ("SYNTHETIC CONTROLLED FIXTURE. Extracted from saved day-2 Notion listing "
             f"({D2_RAW['ashby/notion']}): only posting ca74504a-9b91-4ce3-b0df-97919b46e749, re-serialized.")
    listing("changed-notion-ca74504a", "ashby/notion", job, label + " State: before my yes.", sub="/pre")
    pre = files[f"{OUT}/changed-notion-ca74504a/pre/raw/ashby/notion/attempt-1.raw"]
    files[f"{OUT}/changed-notion-ca74504a/post/raw/ashby/notion/attempt-1.raw"] = (
        json.dumps(json.loads(pre), ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    files[f"{OUT}/changed-notion-ca74504a/post/raw/ashby/notion/attempt-1.meta.json"] = \
        files[f"{OUT}/changed-notion-ca74504a/pre/raw/ashby/notion/attempt-1.meta.json"]
    # The post raw keeps the same _synthetic_label text (same JSON content); the alteration is
    # whitespace only: same normalized fields, different bytes (APPROVAL.md §3).
    return files


def main() -> int:
    root = PROJECT_DIR
    files = build_fixtures(root)
    index = []
    for rel, data in sorted(files.items()):
        path = root / rel
        if path.exists():
            if path.read_bytes() != data:
                print(f"refusing to overwrite differing fixture {rel}", file=sys.stderr)
                return 2
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        index.append({"path": rel, "sha256": canonical.sha256_hex(data)})
    (root / OUT / "INDEX.json").write_text(json.dumps(index, indent=2) + "\n")
    print(f"{len(index)} fixture files under {OUT}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
