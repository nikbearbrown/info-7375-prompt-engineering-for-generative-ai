"""Independent check of memory version 1 (does not import build_memory_v1, shared_memory or pins).
Re-reads JS2's pinned 2026-11-10 raw listings and JS2's state, and compares them with memory/."""
import hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
JS2 = HERE.parent / "js2-loop-tools-diff"
RUN = JS2 / "runs" / "run-2026-11-10T043813Z"
PINNED = {"anthropic": "9c705a6b", "openai": "faf9491c"}          # PLAN v1.1 section 1 (first 8 hex)
FILES = {"anthropic": ("greenhouse", "raw-greenhouse-anthropic-attempt1-http200.json"),
         "openai": ("ashby", "raw-ashby-openai-attempt1-http200.json")}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
mem = HERE / "memory"
doc = json.loads((mem / "postings.json").read_bytes())
problems = []
print(f"memory/postings.json: version {doc['version']}, written_by {doc['written_by']}, {len(doc['postings'])} postings")
for board, (ats, fname) in FILES.items():
    raw_path = RUN / fname
    raw_sha = sha(raw_path)
    raw_ids = [str(j["id"]) for j in json.loads(raw_path.read_bytes())["jobs"]]
    state_ids = {str(i) for i in json.loads((JS2 / "state" / f"{ats}-{board}.state.json").read_text())["seen_ids"]}
    mem_items = {k: v for k, v in doc["postings"].items() if v["board"] == board}
    mem_ids = {v["id"] for v in mem_items.values()}
    labels = [f["label"] for v in mem_items.values() for f in v["facts"]]
    paths_ok = all(raw_ids[int(f["label"]["json_path"][5:-1])] == v["id"] for v in mem_items.values() for f in v["facts"])
    rows = [("raw sha256 starts with the PLAN §1 pin", raw_sha.startswith(PINNED[board]), raw_sha[:16] + "…"),
            ("raw ids unique", len(raw_ids) == len(set(raw_ids)), len(raw_ids)),
            ("memory ids == raw ids", mem_ids == set(raw_ids), f"{len(mem_ids)} vs {len(raw_ids)}"),
            ("memory ids == JS2 state seen_ids", mem_ids == state_ids, f"{len(mem_ids)} vs {len(state_ids)}"),
            ("every key is '<board>:<id>'", all(k == f"{board}:{v['id']}" for k, v in mem_items.items()), ""),
            ("every fact labeled js2-import with this raw file's sha256",
             all(l["kind"] == "js2-import" and l["raw_sha256"] == raw_sha and l["raw_file"].endswith(fname) for l in labels), f"{len(labels)} facts"),
            ("every json_path jobs[i] points at that posting's id in the raw file", paths_ok, ""),
            ("board's last_listing_sha256 == raw sha256", doc["boards"][board]["last_listing_sha256"] == raw_sha, "")]
    for name, ok, detail in rows:
        print(f"  {board:9} {'PASS' if ok else 'FAIL'}  {name}  {detail}")
        if not ok: problems.append(f"{board}: {name}")
cur, snap = sha(mem / "postings.json"), sha(mem / "postings.v1.json")
log = [json.loads(x) for x in (mem / "write-log.jsonl").read_text().splitlines() if x.strip()]
acc = {(e["store"], e["new_version"]): e["sha256"] for e in log if e["event"] == "accepted"}
for name, ok in [("postings.json == postings.v1.json (bytes)", cur == snap),
                 ("write log's accepted postings v1 sha256 == file", acc.get(("postings", 1)) == cur),
                 ("write log's accepted notes v1 sha256 == notes.json", acc.get(("notes", 1)) == sha(mem / "notes.json")),
                 ("notes.json == notes.v1.json", sha(mem / "notes.json") == sha(mem / "notes.v1.json")),
                 ("lock files exist and are empty", all((mem / f).stat().st_size == 0 for f in ("postings.lock", "notes.lock")))]:
    print(f"  {'memory':9} {'PASS' if ok else 'FAIL'}  {name}")
    if not ok: problems.append(name)
print(f"postings.json sha256 {cur}")
print("RESULT:", "all checks pass" if not problems else f"{len(problems)} FAILED: {problems}")
sys.exit(1 if problems else 0)
