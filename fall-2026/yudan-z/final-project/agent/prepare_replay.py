"""Copy the JS2 responses of 2026-11-10 (run 20261110T234346Z) into runs/replay-source/ for the day-1 replay.

python -m agent.prepare_replay "<path to js2-loop-tools-diff>"

PLAN §3 S2 -> S3 (replay): each file's size must equal the byte count JS2's own trace recorded at fetch time,
with outcome http-200. JS2 recorded no hash, so the SHA-256 here is computed now and labelled so.
The big response files are not committed (.gitignore); manifest.json is.
"""
import json
import os
import shutil
import sys

from agent import ats
from agent.checks import sha256

STAMP = "20261110T234346Z"
FETCHED_AT = "2026-11-10T23:43:46Z"
BOARDS = [("greenhouse", "pinterest"), ("greenhouse", "databricks"), ("ashby", "ramp"), ("lever", "palantir")]


def main(js2):
    live = os.path.join(js2, "runs", "live")
    trace = {}
    with open(os.path.join(live, f"trace-{STAMP}.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            e = json.loads(line)
            if e["tool"] == "fetch":
                trace[e["target"]] = e
    out = os.path.join("runs", "replay-source")
    os.makedirs(out, exist_ok=True)
    manifest = {"source": f"JS2 run {STAMP} (my JS2 agent, live fetch)", "fetched_at": FETCHED_AT,
                "sha256_note": "computed when copied on 2026-12-05; JS2 recorded no hash at fetch time", "boards": []}
    ok = True
    for system, board in BOARDS:
        src = os.path.join(live, "evidence", f"{STAMP}-{system}-{board}.json")
        dst = os.path.join(out, f"{system}-{board}.json")
        shutil.copyfile(src, dst)
        raw = open(dst, "rb").read()
        t = trace.get(ats.url(system, board), {})
        match = t.get("outcome") == "http-200" and t.get("bytes") == len(raw)
        ok &= match
        manifest["boards"].append({"system": system, "board": board, "url": ats.url(system, board),
                                   "js2_trace_outcome": t.get("outcome"), "js2_trace_bytes": t.get("bytes"),
                                   "file_bytes": len(raw), "bytes_match": match, "sha256_computed_now": sha256(raw)})
        print(f"{system}/{board}: JS2 trace {t.get('outcome')} {t.get('bytes')} bytes; file {len(raw)} bytes; "
              f"{'MATCH' if match else 'MISMATCH'}")
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
