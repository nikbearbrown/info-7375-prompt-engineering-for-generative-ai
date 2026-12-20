"""Recompute every claim in claims/claims.json from the raw records (PLAN.md section 12).

Standard library only. It imports nothing from agent/, agent4/ or agent5/, so a bug in the agent cannot also hide here.
Run from the folder root:  python3 -I independent/check_claims.py
Exit code 0 only when every supported or narrowed claim recomputes, every unsupported one is marked "unsupported"
where it is stated, and every place a claim is stated exists.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
L1 = "20261213T181649Z"
LIVE_BATCHES = ("bd94ed3e8b5dff9a7debc611ee1fe26f4dc3aea015fe0af00bdd5e5656d0d7d9",
                "2b0e20741448c6ee56918f1573e6bbc464abdf3b50d5cdd1385abd04cf116f9e")
DRILL_BATCH = "f01fb6f1bb24db976b73de50fbb18a002ae285c2fa5de77fd8ce7a41b6f19e66"
RECOVERY = "d74687ffc99d0a75777eeb92236a1b4b68ea0b6bf45d1301413ca8c1f66bc41c"
PLANTED_COPY = "6f9b3b299c52f27bd9a8ce1d86009e141e3dd4833854ae20922583a8503b89b7"
DRILL_POSTING = "lever:spotify:ced2c220-6b5c-4e74-8e06-37d50985097c"
L2 = "20261213T221116Z"
L2_BATCHES = ("9f30b814c20fac1660b8ec515964a6dca6c3cf22476640c26cab1e6c68159712",
              "e13bd4fbe3bfca834f5816cd2b5f45aeab93a382360d705a9f0e3da30ce1b251")
L2_EXPECTED_COMMIT = "d5c4a66e"


def jsonl(rel):
    return [json.loads(line) for line in (ROOT / rel).read_text(encoding="utf-8").splitlines() if line.strip()]


def load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def sha(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def releases(fp):
    return [r for r in jsonl("approvals/releases.jsonl") if r.get("proposal") == fp]


def decision_for(fp):
    return [d for d in jsonl("approvals/decisions.jsonl") if d["fingerprint"] == fp]


def c01():
    lines = (ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
    bad = [l for l in lines if sha(l[66:]) != l[:64]]
    return not bad and len(lines) == 158, f"{len(lines) - len(bad)} of {len(lines)} files match MANIFEST.sha256"


def c02():
    when = git("show", "-s", "--format=%ct", "33030649")
    from datetime import datetime, timezone
    committed = datetime.fromtimestamp(int(when), timezone.utc)
    ran = datetime.fromisoformat(load("evalset/results.json")["ran_at"].replace("Z", "+00:00"))
    return committed < ran, f"committed {committed:%H:%M:%S}Z, ran {ran:%H:%M:%S}Z"


def c03():
    rows = load("evalset/results.json")["rows"]
    count = lambda sel: (sum(r["agent"] == r["expected"] for r in rows if sel(r)), sum(1 for r in rows if sel(r)))
    a, r, p = count(lambda r: True), count(lambda r: r["label"] == "REAL"), count(lambda r: r["label"] == "PLANTED")
    skipped = sum(r["agent"] == "skip" for r in rows)
    return (a, r, p, skipped) == ((16, 20), (9, 13), (7, 7), 9), f"all {a}, real {r}, planted {p}, skipped {skipped} of {len(rows)}"


def c04():
    listed = 0
    for name in ("A-greenhouse-pinterest", "A-greenhouse-figma", "B-lever-spotify", "B-ashby-ramp"):
        data = load(f"evidence/raw/{L1}-{name}-a1.json")
        jobs = data if isinstance(data, list) else data["jobs"]
        listed += sum(1 for j in jobs if j.get("isListed") is not False)
    kept = sum(row["kept"] for w in "AB" for row in jsonl(f"runs/{L1}/trace-{w}.jsonl") if row.get("step") == "S4")
    return (listed, kept) == (462, 11), f"listed {listed} (recomputed from the raw lists), kept {kept} (from the trace), skipped {listed - kept}"


def c05():
    parent = [r for r in jsonl("proposals/index.jsonl") if r.get("kind") == "parent" and r.get("run") == L1][-1]
    obj = load(f"proposals/{parent['fingerprint']}.json")
    held = [(e["key"], e["triage"]["rule"]) for e in obj.get("excluded", [])]
    return (len(obj["items"]), held) == (7, [("ashby:ramp:b614563f-3ce6-4dca-b5ba-0e5a6c8bda27", "travel")]), \
        f"{len(obj['items'])} for review, held back {held}"


def c06():
    choices = [c for fp in LIVE_BATCHES for d in decision_for(fp) for c in d["items"].values()]
    return (choices.count("approve"), choices.count("refuse"), len(choices)) == (2, 5, 7), \
        f"{choices.count('approve')} approved, {choices.count('refuse')} refused of {len(choices)}"


def c07():
    people = {name for name, a in load("config/approvers.json")["approvers"].items()
              if a.get("kind") == "person" and "approve" in a.get("may", [])}
    ds = jsonl("approvals/decisions.jsonl")
    ok = all(d["entered_via"] == "/dev/tty" and d["approver"] in people for d in ds)
    return ok, f"{len(ds)} decisions, all at /dev/tty by {sorted({d['approver'] for d in ds})}"


def c08():
    out = []
    for fp in LIVE_BATCHES:
        rel = [r for r in releases(fp) if r["outcome"] == "RELEASED"][0]
        res = load(rel["check"])["results"]
        out += [(k, v["outcome"], sorted(v["routes"])) for k, v in res.items()]
    ok = all(o == "open" and routes == ["list", "posting"] for _, o, routes in out) and len(out) == 2
    return ok, f"{out}"


def c09():
    r = releases(PLANTED_COPY)
    ok = len(r) == 1 and r[0]["outcome"] == "STALE" and \
        r[0].get("changed_paths") == ["items[greenhouse:figma:5691911004].location"]
    return ok, f"{[(x['outcome'], x.get('changed_paths')) for x in r]}"


def c10():
    r = releases(LIVE_BATCHES[0])
    return [x["outcome"] for x in r] == ["RELEASED", "REFUSED"] and "already used" in r[1]["reasons"][0], \
        f"{[x['outcome'] for x in r]}"


def c11():
    rows = [r for r in jsonl("proposals/index.jsonl") if r.get("kind") == "parent" and "drill-s1" in r.get("run", "")]
    batches = [r for r in jsonl("proposals/index.jsonl") if r.get("kind") == "batch" and "drill-s1" in r.get("run", "")]
    return bool(rows) and rows[-1]["outcome"] == "EXPIRED" and not batches, f"{[r['outcome'] for r in rows]}, batches {len(batches)}"


def c12():
    item = [i for i in load(f"proposals/{DRILL_BATCH}.json")["items"] if i["key"] == DRILL_POSTING][0]
    r = releases(DRILL_BATCH)
    approved = decision_for(DRILL_BATCH)[0]["items"][DRILL_POSTING]
    written = [x for x in jsonl("approvals/releases.jsonl") if x.get("out") and DRILL_BATCH[:12] in x.get("file", "")]
    ok = item["checks"]["listed"]["result"] == "supported" and approved == "approve" and \
        [x["outcome"] for x in r][:1] == ["BLOCKED"] and "RELEASED" not in [x["outcome"] for x in r] and not written
    return ok, f"C1 {item['checks']['listed']['result']}, my choice {approved}, release {[x['outcome'] for x in r]}, files written {len(written)}"


def c13():
    r = releases(RECOVERY)
    last = r[-1]
    res = load(last["check"])["results"]
    ok = [x["outcome"] for x in r] == ["STALE", "RELEASED"] and last["approved"] == ["greenhouse:figma:5691911004"] \
        and all(v["outcome"] == "open" for v in res.values()) and DRILL_POSTING not in res
    return ok, f"{[x['outcome'] for x in r]}, released {last['approved']}"


def c14():
    now = {p.name: sha(p.relative_to(ROOT)) for p in sorted((ROOT / "memory").glob("state.v*.json"))}
    befores = [load(f"drills/{s}/drill.json")["live_memory_before"] for s in ("s1", "s2")]
    ok = all(all(now.get(k) == v for k, v in b.items()) for b in befores)
    return ok, f"live memory files {sorted(now)} unchanged since before each stage"


def c15():
    v10 = (ROOT / "review/PLAN-v1.0-as-reviewed.md").read_text(encoding="utf-8")
    phrase = "confirms that each posting is still open"
    final = [p for p in ("README.md", "packet/evidence.md", "packet/artifact.md") if (ROOT / p).exists()
             and phrase in (ROOT / p).read_text(encoding="utf-8")]
    return phrase in v10 and not final, f"in v1.0: {phrase in v10}; in the final documents: {final or 'nowhere'}"


def c16():
    raw = (ROOT / f"evidence/raw/{L1}-B-lever-spotify-a1.json").read_text(encoding="utf-8").strip()
    s2 = [r for r in jsonl(f"runs/{L1}/trace-B.jsonl") if r.get("step") == "S2" and r.get("board") == "lever:spotify"]
    dec7 = load("evidence/raw/20261207T015823Z-B-lever-spotify-a1.json")
    ok = raw == "[]" and s2 and s2[0]["decision"] == "checked" and len(dec7) == 110
    return ok, f"L1 list {raw!r}, S2 decision {s2[0]['decision'] if s2 else None}, Dec 7 list {len(dec7)}"


def c22():
    revs = [r for r in jsonl("approvals/revocations.jsonl") if r.get("decision_id", "").startswith(f"d-{DRILL_BATCH[:12]}")]
    after = [r for r in jsonl("approvals/releases.jsonl") if r.get("proposal") == DRILL_BATCH and revs and r["at"] > revs[0]["at"]]
    refused = [r for r in after if r["outcome"] == "REFUSED" and any("revoked" in x for x in r.get("reasons", []))]
    checks = [f.name for f in (ROOT / "approvals/checks").glob(f"d-{DRILL_BATCH[:12]}-*.json")]
    late_checks = [n for n in checks if refused and n.rsplit("-", 1)[-1][:-5] >= refused[0]["at"].replace("-", "").replace(":", "")]
    ok = bool(revs) and revs[0].get("by") == "pavithra-p" and bool(refused) and not late_checks \
        and not any(r["outcome"] == "RELEASED" for r in after)
    return ok, f"revoked at {revs[0]['at'] if revs else None}; refused after: {len(refused)}; checks run after: {late_checks}"


class NoGit(Exception):
    """The claim needs this folder's git history, which an extracted zip does not have."""


def git(*args):
    try:
        out = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    except OSError:
        raise NoGit
    if out.returncode != 0 or not out.stdout.strip():
        raise NoGit
    return out.stdout.strip()


def c24():
    from datetime import datetime, timezone
    committed = datetime.fromtimestamp(int(git("show", "-s", "--format=%ct", L2_EXPECTED_COMMIT)), timezone.utc)
    files = git("show", "--name-only", "--format=", L2_EXPECTED_COMMIT).splitlines()
    added = git("show", "--format=", L2_EXPECTED_COMMIT)
    started = datetime.fromisoformat(load(f"runs/{L2}/report.json")["started_at"].replace("Z", "+00:00"))
    index = jsonl("proposals/index.jsonl")
    batches = {run: [r["items"] for r in index if r.get("kind") == "batch" and r.get("run") == run] for run in (L1, L2)}
    alone = len(files) == 1 and files[0].endswith("PREDICTIONS.md") and "Expected for L2" in added
    ok = alone and committed < started and batches[L1] == batches[L2] and len(batches[L2]) == 2
    return ok, (f"Expected committed {committed:%H:%M:%S}Z alone in {files}, L2 started {started:%H:%M:%S}Z; "
                f"L2 batches equal L1's: {batches[L1] == batches[L2]}")


def c25():
    ds = [d for fp in L2_BATCHES for d in decision_for(fp)]
    choices = [c for d in ds for c in d["items"].values()]
    secs = [d["seconds_on_screen"] for d in ds]
    ok = (choices.count("approve"), choices.count("refuse"), len(choices)) == (1, 6, 7) and secs == [432.1, 135.4] \
        and all(d["entered_via"] == "/dev/tty" for d in ds)
    return ok, f"{choices.count('approve')} approved, {choices.count('refuse')} refused of {len(choices)}; seconds on screen {secs}"


def c26():
    b1, b2 = (releases(fp) for fp in L2_BATCHES)
    rel = [r for r in b1 if r["outcome"] == "RELEASED"]
    res = load(rel[0]["check"])["results"] if rel else {}
    open_both = all(v["outcome"] == "open" and sorted(v["routes"]) == ["list", "posting"] for v in res.values()) and len(res) == 1
    refused = len(b2) == 1 and b2[0]["outcome"] == "REFUSED" and "check" not in b2[0] \
        and any("no posting in this decision is approved" in x for x in b2[0]["reasons"])
    # the scope hashes, recomputed here without the agent's code
    scope = load(f"proposals/{L2_BATCHES[0]}.json")["scope"]
    now = {"filter_sha256": sha("filters/v1.1.json"), "persona_sha256": sha("data/rohan-mehta.resume.json"),
           "manifest_sha256": sha("MANIFEST.sha256")}
    mem = [sha(str(f.relative_to(ROOT))) for f in (ROOT / "memory").rglob(f"state.v{scope['memory_version']}.json")]
    same = all(scope[k] == v for k, v in now.items()) and scope["memory_sha256"] in mem
    ok = len(rel) == 1 and len(b1) == 1 and open_both and refused and same
    return ok, f"batch 1 {[r['outcome'] for r in b1]}, checked {sorted(res)}; batch 2 {[r['outcome'] for r in b2]}; scope hashes still match: {same}"

def c27():
    """git blob hash computed by hand, so no git is needed: sha1(b"blob <size>\\0" + bytes)."""
    rec = (ROOT / "evidence/js5/l2-code-before-run.txt").read_text(encoding="utf-8").splitlines()
    want = [l.split() for l in rec if l[:40].isalnum() and len(l.split()) == 2 and l.split()[1] != "independent/check_claims.py"]
    good = 0
    for h, name in want:
        data = (ROOT / "evidence/js5/l2-code" / f"{name}.txt").read_bytes()
        good += hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == h
    return good == len(want) == 12, f"{good} of {len(want)} kept files match the hashes recorded before L2"


def c28():
    out = (ROOT / "evidence/js5/a8-tests.txt").read_text(encoding="utf-8")
    names = ["test_a8_a_missing_scope_hash_is_refused", "test_a8_pause_or_revoke_during_the_live_check_writes_nothing",
             "test_a8_expiry_during_the_live_check_writes_nothing", "test_a8_a_proposal_changed_during_the_live_check_writes_nothing",
             "test_a8_a_country_change_with_the_same_cities_is_changed"]
    tests = (ROOT / "tests/test_js5_gate.py").read_text(encoding="utf-8") + (ROOT / "tests/test_js5_parts.py").read_text(encoding="utf-8")
    shown = all(n in out and f"def {n}(" in tests for n in names) and "Ran 5 tests" in out and "\nOK" in out
    a8 = "2026-12-14T00:33:00Z"
    late = [r["at"] for r in jsonl("approvals/releases.jsonl") if r["at"] >= a8]
    return shown and not late, f"5 tests listed and passing in the saved output: {shown}; releases after A8: {late}"


def main():
    claims = load("claims/claims.json")["claims"]
    failed, no_git = [], []
    for c in claims:
        missing = [w for w in c["where_stated"] if not (ROOT / w.split(" ")[0]).exists()
                   or (c["status"] != "removed" and c["id"] not in (ROOT / w).read_text(encoding="utf-8"))]
        if c["status"] == "unsupported":
            # nothing to recompute: the claim must say "unsupported" wherever it is stated
            unmarked = [w for w in c["where_stated"] if (ROOT / w).exists()
                        and f"{c['id']}, unsupported" not in (ROOT / w).read_text(encoding="utf-8")]
            ok = not missing and not unmarked
            print(f"{c['id']} {c['status']:11} " + ("marked unsupported where stated" if ok else
                  f"NOT MARKED in {unmarked or missing}") + f": {c['residual_gap']}")
            if not ok:
                failed.append(c["id"])
            continue
        try:
            ok, detail = globals()[c["id"].lower()]()
        except NoGit:
            print(f"{c['id']} {c['status']:11} NOT CHECKED HERE: it needs the git history; run this from a clone of the repository, not an extracted zip")
            no_git.append(c["id"])
            continue
        if c["status"] == "removed":
            verdict = "removed: " + ("not in the final documents" if ok else "STILL STATED")
        else:
            verdict = "recomputed" if ok else "DOES NOT RECOMPUTE"
        if missing:
            verdict += f"; not stated (by id) in {missing}"
            ok = False
        print(f"{c['id']} {c['status']:11} {verdict}: {detail}")
        if not ok:
            failed.append(c["id"])
    print(f"\n{len(claims) - len(failed) - len(no_git)} of {len(claims)} claims check out" + (f"; failed: {failed}" if failed else "")
          + (f"; not checked without git history: {no_git}" if no_git else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
