"""Read-only checks before and after the supervised gate apply of prop-js5-live-2026-12-12.

Standard library only. It does NOT import gate.py, fingerprint.py or approve.py: the canonical form is
re-implemented from APPROVAL.md section 2, and the allow-list is written out from JS4's pins.py and
JS2's policy.py. It writes only pre-snapshot.json (in `pre`), in this folder.

    python3 verify.py pre     # P1-P6 for batch 1, expiry, pause, committed bytes; snapshot
    python3 verify.py post    # outcomes, shortlist, references, log, requests, unchanged records and JS1-JS4

Each line is PASS, FAIL or INFO. Exit status 1 if any FAIL.
Written by Claude Code on 2026-12-12.
"""
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JS5 = HERE.parent.parent
YASH = JS5.parent
PROPOSAL_ID = "prop-js5-live-2026-12-12"
PROP = JS5 / "proposals" / f"{PROPOSAL_ID}.json"
APPROVAL = JS5 / "approvals" / f"{PROPOSAL_ID}.1.json"
CONFIG = JS5 / "config" / "gate.json"
LOG = JS5 / "shortlist" / "log.jsonl"
SNAP = HERE / "pre-snapshot.json"
CONSOLE = HERE / "console.txt"
REQUESTS = HERE / "requests.jsonl"
OTHER = ["js1-contract-and-watch", "js2-loop-tools-diff", "js3-filter-tool-score", "js4-plan-evidence-memory"]
EXPECTED_FP = "f39a3a95d419c9ec9d6bc44db3f1275242d6cd8640e738c1faf7f48af6650736"   # reported after the live run
LISTING = {"anthropic": "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true",       # JS4 pins.py
           "openai": "https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true"}
LOOKUP = re.compile(r"https://boards-api\.greenhouse\.io/v1/boards/anthropic/jobs/[1-9][0-9]{0,18}")  # JS4 pins.py
HOSTS = {"boards-api.greenhouse.io", "api.ashbyhq.com"}                                                 # JS2 policy.py
BUDGET, LISTING_PER_BOARD, LOOKUPS = 14, 2, 10                                                           # APPROVAL.md P7

results = []


def check(ok, text):
    results.append(ok)
    print(("PASS  " if ok else "FAIL  ") + text)


def info(text):
    print("INFO  " + text)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def fp(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def et(dt):
    return (dt - datetime.timedelta(hours=5)).strftime("%Y-%m-%d %H:%M:%S ET (EST, UTC-5)")


def tree_digest(folder):
    h, n = hashlib.sha256(), 0
    for p in sorted(x for x in Path(folder).rglob("*") if x.is_file()):
        h.update(str(p.relative_to(folder)).encode("utf-8") + b"\0" + hashlib.sha256(p.read_bytes()).digest())
        n += 1
    return {"files": n, "digest": h.hexdigest()}


def pycache_dirs():
    return sorted(str(p.relative_to(YASH)) for p in YASH.rglob("__pycache__"))


def git(*args):
    return subprocess.run(["git", *args], cwd=YASH, capture_output=True, text=True).stdout.strip()


def load():
    return json.loads(PROP.read_text(encoding="utf-8")), json.loads(APPROVAL.read_text(encoding="utf-8")), \
        json.loads(CONFIG.read_text(encoding="utf-8"))


def pre():
    now = datetime.datetime.now(datetime.timezone.utc)
    prop, rec, cfg = load()
    fp_now = fp(prop)
    batch1 = [it for it in prop["items"] if it["batch"] == 1]
    items = {it["key"]: it for it in prop["items"]}
    info(f"checked at {now:%Y-%m-%dT%H:%M:%SZ} = {et(now)}")

    # committed bytes
    for p in (PROP, APPROVAL, CONFIG):
        rel = str(p.relative_to(YASH.parent.parent))
        blob = hashlib.sha1(b"blob %d\0" % p.stat().st_size + p.read_bytes()).hexdigest()
        check(blob == git("rev-parse", f"HEAD:{rel}"), f"{p.relative_to(JS5)} is byte-identical to HEAD ({blob[:12]})")

    # P1
    check(rec["approver"] == "Yash Saraf" and cfg["approvers"] == ["Yash Saraf"],
          f"P1: approver {rec['approver']!r}; allowed approvers {cfg['approvers']}")
    # P2
    check(fp_now == EXPECTED_FP, f"P2: proposal fingerprint recomputed independently = {fp_now}")
    check(rec["proposal_fingerprint"] == fp_now, "P2: the approval's proposal_fingerprint equals the recomputed one")
    check(rec["confirm"] == fp_now[:12], f"P2: --confirm prefix {rec['confirm']} equals the fingerprint's first 12")
    bad = [k for k in rec["item_fingerprints"] if k not in items or fp(items[k]) != rec["item_fingerprints"][k]]
    check(not bad, f"P2: all {len(rec['item_fingerprints'])} item fingerprints match the items recomputed now {bad or ''}")
    # P3
    check(rec["scope"] == prop["scope"] and rec["observation_date"] == prop["scope"]["observation_date"] == "2026-12-12"
          and prop["scope"]["boards"] == ["anthropic", "openai"],
          f"P3: scope {prop['scope']['boards']} and observation date {prop['scope']['observation_date']} match")
    # P4
    approved_at, expires = parse(rec["approved_at"]), parse(prop["expires_at"])
    deadline = min(approved_at + datetime.timedelta(hours=24), expires)
    check(approved_at < expires, f"P4: approved at {et(approved_at)}, before the proposal expires ({et(expires)})")
    check(now < deadline, f"P4: valid until {et(deadline)}; {(deadline - now).total_seconds() / 3600:.1f} h left")
    # P5
    files = sorted(p.name for p in (JS5 / "approvals").iterdir())
    check(files == [APPROVAL.name], f"P5: exactly one approval record for this proposal ({files})")
    check(rec["n"] == 1 and len(rec["decisions"]) <= 10 and set(rec["decisions"]) == {it["key"] for it in batch1},
          f"P5: approval 1 decides exactly the {len(batch1)} batch-1 items (at most 10)")
    check(set(rec["decisions"].values()) <= {"approve", "refuse", "defer", "escalate"}, "P5: every decision is a valid outcome")
    approved = sorted(k for k, d in rec["decisions"].items() if d == "approve")
    info(f"decisions: {sum(d == 'approve' for d in rec['decisions'].values())} approve, "
         f"{sum(d == 'refuse' for d in rec['decisions'].values())} refuse, "
         f"{sum(d == 'defer' for d in rec['decisions'].values())} defer, "
         f"{sum(d == 'escalate' for d in rec['decisions'].values())} escalate; approved: {approved}")
    # P6
    pre_review = {o["key"] for o in prop["pre_review"]["items"]} if isinstance(prop["pre_review"], dict) and "items" in prop["pre_review"] \
        else {o["key"] for o in prop["pre_review"]}
    check(all(k in items and k not in pre_review for k in approved), "P6: approved items are proposed items, not skipped or escalated")
    check(not list((JS5 / "approvals").glob("*.revoked.json")), "P6: no revocation exists")
    check(all(items[k]["category"] == "review" for k in approved), "approved items keep the category 'review'")
    # pause
    check(not (JS5 / "config" / "PAUSED").exists(), "pause: config/PAUSED does not exist")
    check(not (JS5 / "config" / "pause-log.jsonl").exists(), "pause: no pause-log entries (never paused)")
    # nothing applied yet
    check(not list((JS5 / "shortlist").glob("approved*.json")), "no shortlist version exists yet")

    snap = {"taken_at": f"{now:%Y-%m-%dT%H:%M:%SZ}",
            "records": {str(p.relative_to(JS5)): sha(p) for p in (PROP, APPROVAL, CONFIG)},
            "log": {"bytes": LOG.stat().st_size, "sha256": sha(LOG)},
            "proposals_dir": sorted(p.name for p in (JS5 / "proposals").iterdir()),
            "other_projects": {d: tree_digest(YASH / d) for d in OTHER},
            "other_projects_git_status": git("status", "--porcelain", "--", *OTHER),
            "pycache": pycache_dirs()}
    SNAP.write_text(json.dumps(snap, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    info(f"snapshot written: {SNAP.name}; JS1-JS4 files: {sum(v['files'] for v in snap['other_projects'].values())}; "
         f"__pycache__ dirs under yash-s: {len(snap['pycache'])}")


def post():
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    prop, rec, cfg = load()
    fp_now = fp(prop)
    items = {it["key"]: it for it in prop["items"]}
    approved = sorted(k for k, d in rec["decisions"].items() if d == "approve")
    refused = sorted(k for k, d in rec["decisions"].items() if d == "refuse")
    others = sorted(k for k in items if k not in rec["decisions"])

    # the gate's printed summary
    text = CONSOLE.read_text(encoding="utf-8")
    summary = json.loads(text[text.index("\n{") + 1:] if not text.startswith("{") else text)
    states = summary["states"]
    check(summary["fingerprint"] == fp_now, "summary: the gate used the recomputed proposal fingerprint")
    added = sorted(k for k, s in states.items() if s[0] == "added")
    for k in approved:
        info(f"approved {k}: {states[k][0]} ({states[k][1]})")
    check(all(states[k][0] in ("added", "deferred", "refused") for k in approved), "approved items each got a P7 outcome")
    check(all(states[k] == ["refused", "my decision in approval 1: refuse"] for k in refused),
          f"the {len(refused)} items I refused are refused with my decision as the reason")
    check(all(states[k][0] == "pending" for k in others), f"the {len(others)} items in batches 2-5 stay pending (not added)")

    # requests: the gate's count and the observer's record
    used = summary["requests_used"]
    obs = [json.loads(x) for x in REQUESTS.read_text(encoding="utf-8").splitlines() if x.strip()] if REQUESTS.exists() else []
    urls = [o for o in obs if o["event"] == "urllib.Request"]
    lines = [o for o in obs if o["event"] == "http.client.send"]
    conns = [o for o in obs if o["event"] == "http.client.connect"]
    check(used <= BUDGET, f"requests: the gate counted {used} (budget {BUDGET})")
    check(len(urls) == used, f"requests: the observer saw {len(urls)} urllib requests, equal to the gate's count")
    check(all(o["method"] == "GET" for o in urls), "requests: every request was GET")
    check(all(o["url"] in LISTING.values() or LOOKUP.fullmatch(o["url"]) for o in urls),
          "requests: every URL is on the JS4 path allow-list")
    for board, u in LISTING.items():
        n = sum(o["url"] == u for o in urls)
        check(n <= LISTING_PER_BOARD, f"requests: {board} listing requested {n} time(s) (at most {LISTING_PER_BOARD})")
    nl = sum(bool(LOOKUP.fullmatch(o["url"])) for o in urls)
    check(nl <= LOOKUPS, f"requests: {nl} Anthropic single-posting lookup(s) (at most {LOOKUPS})")
    check(len(conns) == used and all(c["class"] == "HTTPSConnection" and c["host"] in HOSTS and c["port"] in (None, 443)
                                     for c in conns), f"connections: {len(conns)}, all HTTPS to an allowed host on port 443")
    check(len(lines) == used and all(l["request_line"].startswith("GET /") for l in lines),
          f"wire: {len(lines)} request lines sent, all 'GET /...'")
    for o in urls:
        info(f"request  {o['t']}  {o['method']} {o['url']}")

    # shortlist versions and references
    versions = sorted(p.name for p in (JS5 / "shortlist").glob("approved.v*.json"))
    if added:
        v1 = JS5 / "shortlist" / "approved.v1.json"
        check(versions == ["approved.v1.json"], f"shortlist: exactly one version written ({versions})")
        check((JS5 / "shortlist" / "approved.json").read_bytes() == v1.read_bytes(), "shortlist: approved.json is identical to approved.v1.json")
        doc = json.loads(v1.read_text(encoding="utf-8"))
        check(doc["version"] == 1 and doc["removed"] == [], "shortlist: version 1, nothing removed")
        check(sorted(e["key"] for e in doc["entries"]) == added, f"shortlist: entries are exactly the added items {added}")
        for e in doc["entries"]:
            it = items[e["key"]]
            ok = (e["category"] == it["category"] == "review"
                  and e["item_fingerprint"] == fp(it) == rec["item_fingerprints"][e["key"]]
                  and e["proposal_id"] == PROPOSAL_ID and e["proposal_fingerprint"] == fp_now
                  and e["approval_file"] == f"approvals/{APPROVAL.name}" and e["approval_n"] == 1
                  and e["approval_sha256"] == sha(APPROVAL) and e["p7"]["result"] == "live"
                  and e["title_untrusted"] == it["quoted_untrusted"]["title"])
            check(ok, f"shortlist entry {e['key']}: category 'review', item and proposal fingerprints, "
                      f"approval file, number and sha256, P7 live")
        check("not confirmed and not eligible" in doc["note"], "shortlist: its note says a 'review' entry is not confirmed and not eligible")
    else:
        check(versions == [], "shortlist: nothing added, so no version was written")

    # the audit log: append-only, and one line per outcome
    raw = LOG.read_bytes()
    old_n = snap["log"]["bytes"]
    check(hashlib.sha256(raw[:old_n]).hexdigest() == snap["log"]["sha256"], "log: the earlier lines are unchanged (append-only)")
    new = [json.loads(x) for x in raw[old_n:].decode("utf-8").splitlines() if x.strip()]
    ev = {}
    for r in new:
        ev.setdefault(r["event"], []).append(r)
    info("log: new events " + json.dumps({k: len(v) for k, v in sorted(ev.items())}))
    check(sorted(r["key"] for r in ev.get("refused", []) if r["reason"].startswith("my decision")) == refused,
          "log: one 'refused' line for each item I refused")
    check(sorted(r["key"] for r in ev.get("added", [])) == added, "log: one 'added' line for each added item")
    if added:
        sv = ev.get("shortlist version", [])
        check(len(sv) == 1 and sv[0]["file"] == "shortlist/approved.v1.json" and sv[0]["entries"] == len(added),
              "log: one 'shortlist version' line naming approved.v1.json")
    check(set(ev) <= {"refused", "added", "deferred", "shortlist version"}, "log: no unexpected events (no duplicate, revocation or removal)")

    # nothing else changed
    for rel, h in snap["records"].items():
        check(sha(JS5 / rel) == h, f"unchanged: {rel}")
    check(sorted(p.name for p in (JS5 / "approvals").iterdir()) == [APPROVAL.name], "unchanged: approvals/ holds only my record")
    check(sorted(p.name for p in (JS5 / "proposals").iterdir()) == snap["proposals_dir"], "unchanged: proposals/")
    for d in OTHER:
        check(tree_digest(YASH / d) == snap["other_projects"][d], f"unchanged: {d} ({snap['other_projects'][d]['files']} files, every byte)")
    check(git("status", "--porcelain", "--", *OTHER) == snap["other_projects_git_status"] == "", "unchanged: git status of JS1-JS4 is clean")
    check(pycache_dirs() == snap["pycache"], "unchanged: no new __pycache__ under yash-s")


if __name__ == "__main__":
    {"pre": pre, "post": post}[sys.argv[1]]()
    print(f"\n{sum(results)} PASS, {len(results) - sum(results)} FAIL")
    sys.exit(0 if all(results) else 1)
