"""Stale-write demo on a COPY of real memory (out/stale_demo/), never the real file.
Two writers load the same version; the first writes; the second (stale) is rejected."""
import json, shutil, hashlib, pathlib, datetime, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from agent.memory import observe, write_state, StaleWrite

src = pathlib.Path("out/memory/greenhouse_gleanwork.json")
d = pathlib.Path("out/stale_demo"); d.mkdir(parents=True, exist_ok=True)
path = d / "greenhouse_gleanwork.json"
shutil.copy(src, path)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()[:12]

state = json.loads(path.read_text())
v = state["version"]
live = {k for k, p in state["postings"].items() if p["status"] == "live"}
# Writer A and Writer B both read version v.
a_prop, _ = observe(state, "greenhouse:gleanwork", "stale-demo-A", "n/a (demo)", live)
b_prop, _ = observe(state, "greenhouse:gleanwork", "stale-demo-B", "n/a (demo)", live)
write_state(path, a_prop, expected_version=v, root=pathlib.Path("."))
after_a = (json.loads(path.read_text())["version"], sha(path))
try:
    write_state(path, b_prop, expected_version=v, root=pathlib.Path("."))
    outcome = "NOT REJECTED (bug)"
except StaleWrite as e:
    outcome = f"REJECTED: {e}"
after_b = (json.loads(path.read_text())["version"], sha(path))
result = {"demo": "stale write on a copy of real memory (out/stale_demo/)",
          "both_read_version": v, "after_writer_A": after_a, "writer_B": outcome,
          "after_writer_B": after_b, "file_unchanged_by_B": after_a == after_b,
          "at": datetime.datetime.now().isoformat(timespec="seconds")}
print(json.dumps(result, indent=2))
pathlib.Path("evidence/js4/stale_write_demo.json").write_text(json.dumps(result, indent=2))
