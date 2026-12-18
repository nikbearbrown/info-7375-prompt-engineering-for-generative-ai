"""Run the deliberate-failure cases (cases.json, expectations committed before this ran) and write results.json.

    python runs/2026-12-17-deliberate/run_cases.py

Offline. F1 reads the real saved records (memory, the JS4 per-job check). F5's propose check and F10's apply
run in a temporary folder with CONSTRUCTED memory and run bodies and a SIMULATED approval (a test fixture
recorded under the name the gate requires; it is not Nishant U's decision). F10's live re-check is served by
a replay that answers HTTP 404 for the approved posting. The temporary folder is deleted afterwards.
"""
import contextlib
import hashlib
import io
import json
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from agent3.filter import make_posting                      # noqa: E402
from agent5 import cli, evaluate, final_judge, proposal     # noqa: E402

CREATED = datetime(2099, 1, 1, 12, 0, tzinfo=timezone.utc)


def run_cli(root, *args):
    out = io.StringIO()
    code, msg = 0, None
    with contextlib.redirect_stdout(out):
        try:
            cli.main(["--root", str(root), *args])
        except SystemExit as e:
            code, msg = (e.code, None) if isinstance(e.code, int) else (1, str(e.code))
    try:
        return code, json.loads(out.getvalue()), msg
    except ValueError:
        return code, out.getvalue(), msg


def known(case):
    memory = json.loads((ROOT / "memory" / "memory.json").read_text(encoding="utf-8"))
    cand = cli.candidates_from_memory(ROOT, [case["key"]], memory)[0]
    r = evaluate.judge(cand)
    r.update(title=cand["title"], per_job_status=cand["per_job_status"], memory_status=cand["status"])
    return r


def propose_check(job):
    """F5: does propose skip it with a DSO note? CONSTRUCTED memory entry (live, FILTER v2 accept)."""
    key = f"greenhouse:faire:{job['id']}"
    url = "https://boards-api.greenhouse.io/v1/boards/faire/jobs?content=true"
    memory = {"version": 1, "postings": {key: {"status": "live", "filter_verdict": "accept", "filter_version": 2,
                                               "source": url, "title": job["title"], "facts": []}}}
    run = {"run_id": "2099-01-01-constructed", "date": "2099-01-01", "boards": ["greenhouse:faire"],
           "body_sha256": {url: "c" * 64}}
    p = proposal.build(memory, run, CREATED, texts={key: make_posting("greenhouse", "faire", job)["text"]})
    return {"entries": [e["key"] for e in p["entries"]], "skipped": p["authorization"]["skipped"]}


def apply_case():
    """F10: approve (SIMULATED), the posting closes (replayed 404), apply must refuse."""
    tmp = Path(tempfile.mkdtemp(prefix="deliberate-f10-"))
    try:
        for rel in ("config/budgets.json", "PLAN.md"):
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, tmp / rel)
        url = "https://boards-api.greenhouse.io/v1/boards/faire/jobs?content=true"
        job = {"id": 9010, "title": "Data Analyst", "location": {"name": "Boston, MA"},
               "content": "&lt;p&gt;Python and SQL, 2 years." + " Dashboards with the team." * 15 + "&lt;/p&gt;"}
        body = json.dumps({"jobs": [job]}).encode("utf-8")
        raw = tmp / "runs" / "2099-01-01-r1" / "W-GH" / "raw"
        raw.mkdir(parents=True)
        (raw / "01-greenhouse-faire.body").write_bytes(body)
        (raw / "01-greenhouse-faire.meta.json").write_text(json.dumps({
            "url": url, "sha256": hashlib.sha256(body).hexdigest(), "http_status": 200,
            "fetched_at": "2099-01-01T11:00:00+00:00", "mode": "constructed"}), encoding="utf-8")
        (tmp / "memory").mkdir()
        (tmp / "memory" / "memory.json").write_text(json.dumps({"version": 1, "postings": {"greenhouse:faire:9010": {
            "status": "live", "filter_verdict": "accept", "filter_version": 2, "source": url, "title": "Data Analyst",
            "facts": [{"claim": "location", "value": "Boston, MA", "verdict": "verified"}]}}}), encoding="utf-8")
        code, out, msg = run_cli(tmp, "propose", "--run-id", "2099-01-01-r1", "--created-at", CREATED.isoformat())
        prop = tmp / out["proposal"]
        from agent5 import attention, gate
        fp = gate.fingerprint(attention.batch(json.loads(prop.read_text(encoding="utf-8"))))
        run_cli(tmp, "approve", "--proposal", str(prop), "--decision-id", "d-sim", "--approver", "Nishant U",
                "--typed-prefix", fp[:12], "--now", CREATED.isoformat())
        rep = tmp / "replay"
        rep.mkdir()
        (rep / "gone.body").write_text('{"status": 404, "error": "Job not found"}', encoding="utf-8")
        (rep / "manifest.json").write_text(json.dumps({
            "https://boards-api.greenhouse.io/v1/boards/faire/jobs/9010": {"status": 404, "body": "gone.body"}}),
            encoding="utf-8")
        code, out, msg = run_cli(tmp, "apply", "--decision", "d-sim", "--now", (CREATED + timedelta(hours=1)).isoformat(),
                                 "--recheck-replay", str(rep / "manifest.json"))
        log = [json.loads(x) for x in (tmp / "approved" / "outcomes.jsonl").read_text(encoding="utf-8").splitlines()]
        return {"exit": code, "printed": out, "approved_file_written": (tmp / "approved" / "d-sim.md").exists(),
                "apply_record": {k: log[-1].get(k) for k in ("outcome", "result", "reasons")},
                "recheck_entries": log[-1]["recheck"]["entries"]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def agrees(expected, actual):
    if expected.get("check") is None:
        return actual.get("outcome") == expected["outcome"]
    return actual.get("outcome") == expected["outcome"] and actual.get("check") == expected["check"]


def main():
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    results = []
    for c in cases:
        if c["kind"] == "known":
            actual = known(c)
            ok = agrees(c["expected"], actual)
        elif c["kind"] in ("judge", "judge+propose"):
            actual = final_judge.judge_posting("greenhouse", "faire", c["job"], constructed=True)
            ok = agrees(c["expected"], actual)
            if c["kind"] == "judge+propose":
                actual["propose"] = propose_check(c["job"])
                ok = ok and bool(actual.get("escalate")) and [s["key"] for s in actual["propose"]["skipped"]] == [actual["key"]]
        else:
            actual = apply_case()
            ok = (actual["exit"] == 1 and not actual["approved_file_written"]
                  and actual["printed"].get("message") == c["expected"]["message"])
        results.append({"id": c["id"], "label": c["label"], "expected": c["expected"], "actual": actual, "agrees": ok})
    out = {"ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "results": results,
           "agree": sum(r["agrees"] for r in results), "total": len(results)}
    (HERE / "results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in results:
        a = r["actual"]
        got = (a.get("outcome"), a.get("check")) if "outcome" in a else ("apply exit", a.get("exit"))
        print(f"{r['id']}: expected {r['expected'].get('outcome')} -> actual {got}  agrees={r['agrees']}")
    print(f"{out['agree']} of {out['total']} agree")


if __name__ == "__main__":
    main()
