"""SIMULATED fresh check for the controlled-failure recovery (Claude Code, 2026-12-18).
Builds a replay manifest from the saved 2026-12-12 r7 bodies with ONE simulated change: the posting
Nishant U chose as 'closed' is removed from its board's list and its per-job check answers 404.
Then runs agent5.run.run (PAUSE check, then the JS4 run) against the given sandbox root, mode 'replay'.
No request is sent. Usage: python sim_fresh_check.py <final-project dir> <sandbox root> <run id> <gone key>"""
import json, sys, time
from pathlib import Path

proj, root, run_id, gone = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3], sys.argv[4]
sys.path.insert(0, str(proj))
from agent4.http import ReplayClient
from agent5 import run as run5

system, board, job = gone.split(":")
assert system == "greenhouse"
r7 = root / "runs" / "2026-12-12-r7-live"
out = root / "replay-fresh-check-SIMULATED"
out.mkdir()
GH = "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true"
manifest = {"_label": {"status": 0, "note": "SIMULATED: saved 2026-12-12 r7 bodies; " + gone + " removed from its list and answered 404; not a live response"}}
for i, b in ((1, "faire"), (2, "instacart")):
    src = r7 / "W-GH" / "raw" / f"0{i}-greenhouse-{b}.body"
    if b == board:
        data = json.loads(src.read_bytes())
        before = len(data["jobs"])
        data["jobs"] = [j for j in data["jobs"] if str(j["id"]) != job]
        assert len(data["jobs"]) == before - 1, "gone key not in the saved list"
        dst = out / f"0{i}-greenhouse-{b}-SIMULATED.body"
        dst.write_text(json.dumps(data), encoding="utf-8")
        manifest[GH.format(b)] = {"status": 200, "body": dst.name, "note": f"SIMULATED: {gone} removed"}
    else:
        manifest[GH.format(b)] = {"status": 200, "body": str(Path("..") / src.relative_to(root))}
manifest["https://api.ashbyhq.com/posting-api/job-board/poshmark"] = {
    "status": 200, "body": str(Path("..") / (r7 / "W-ASHBY" / "raw" / "01-ashby-poshmark.body").relative_to(root))}
manifest[f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{job}"] = {"status": 404, "note": "SIMULATED closed"}
for extra in sys.argv[5:]:                       # url=status pairs copied from r7 checks.json (saved statuses)
    u, s = extra.rsplit("=", 1)
    manifest[u] = {"status": int(s), "note": "status only, saved in r7 W-GH/checks.json"}
(out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
client = ReplayClient(out / "manifest.json")
report = run5.run(root, run_id, client, time.monotonic, label="SIMULATED fresh check (controlled-failure recovery)", mode="replay")
print(json.dumps({k: report.get(k) for k in ("run_id", "label", "exit", "failed_edge", "step_reached", "withheld")}
                 | {"memory": {k: (report.get("memory") or {}).get(k) for k in ("before", "after")},
                    "requests": client.calls}, indent=2))
