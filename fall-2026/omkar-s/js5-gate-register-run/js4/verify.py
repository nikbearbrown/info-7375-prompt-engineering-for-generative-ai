"""Re-check the committed evidence, offline (no network, no Claude). For a stranger, a TA, or Omkar.

    python3 -m js4.verify            # exit 0 if every check passes; prints one line per check

What it checks (each from files, not from what the docs say):
  frozen    PLAN v0/v1 and PREMORTEM frozen copies hash to the values in evidence/TIMELINE.md;
            PREMORTEM.md is unchanged since it was frozen
  seed      the seed bytes hash to the sha256 JS3 recorded on 2026-11-17
  versions  state/versions are consecutive, each parent = n-1, and match the accepted rows in writes.jsonl
  rejected  every rejected_stale row has a proposal file, and that proposal was rebased or resolved
  provenance every fact in the current memory names an existing observation record
  counts    each run's counts.json equals the counts recomputed from that run's own files
  c6        each run's narrative passes C6 and its planted copy fails it
  fresh     greenhouse:toast:8334794 is 'listed' (observed 2026-11-17, seeded) in v2 and 'gone' (HTTP 404) in v4
  canary    every run's canary rows are 'contradicted'
  docs      numbers the docs state (test count, day-2 counts, memory status counts) equal what the files say
"""
import glob
import gzip
import hashlib
import json
import os
import re
import sys

from . import checks, memory, run as runmod

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main(argv=None):
    os.chdir(BASE)
    res = []

    def ok(name, cond, detail):
        res.append((name, bool(cond), detail))

    tl = open("evidence/TIMELINE.md", encoding="utf-8").read()
    for f, label in (("evidence/PLAN-v0-frozen.md", "PLAN"), ("evidence/PLAN-v1-frozen.md", "PLAN"),
                     ("evidence/PREMORTEM-frozen.md", "PREMORTEM")):
        h = sha(f)[:16]
        ok("frozen", f"{label} {h}" in tl, f"{f} sha256[:16]={h} {'is' if h in tl else 'NOT'} in TIMELINE")
    ok("frozen", sha("PREMORTEM.md") == sha("evidence/PREMORTEM-frozen.md"), "PREMORTEM.md unchanged since frozen")
    meta = json.load(open("seed/2026-11-17T06-16-31Z/sources.json"))
    bad = [s["source"] for s in meta["sources"] if s.get("sha256") and
           hashlib.sha256(gzip.open("seed/2026-11-17T06-16-31Z/" + s["source"].replace(":", "-") + ".json.gz").read()
                          ).hexdigest() != s["sha256"]]
    ok("seed", not bad, f"{len(meta['sources'])} boards; sha256 mismatches: {bad}")

    m = memory.Memory("state")
    v, doc = m.read()
    rows = [json.loads(l) for l in open("state/writes.jsonl")]
    acc = [r for r in rows if r["result"] == "accepted"]
    chain = all(m.read_version(n)["parent_version"] == n - 1 and m.read_version(n)["version"] == n for n in range(1, v + 1))
    ok("versions", [r["new_version"] for r in acc] == list(range(1, v + 1)) and chain,
       f"current v{v}; accepted rows {[r['new_version'] for r in acc]}; parent chain ok: {chain}")
    rej = [r for r in rows if r["result"] == "rejected_stale"]
    st = [m.load_proposal(r["proposal"])["status"] for r in rej]
    ok("rejected", rej and all(s in ("rebased", "rejected", "accepted") for s in st),
       f"{len(rej)} stale writes rejected; proposal statuses {st}")
    from .watcher import provenance_ok
    badp = [k for k, r in doc["records"].items() if not provenance_ok(r, doc["records"])]
    ok("provenance", not badp, f"{len(doc['records'])} records, {len(badp)} with a fact naming no observation")

    for rd in sorted(glob.glob("runs/2026-*")):
        if not os.path.exists(f"{rd}/counts.json"):
            continue
        saved = json.load(open(f"{rd}/counts.json"))
        r = runmod.Run.__new__(runmod.Run)
        r.out, r.base, r.state_dir, r.mem, r.id = rd, BASE, os.path.join(BASE, "state"), m, os.path.basename(rd)
        r.wres = {w: (json.load(open(f"{rd}/{w}/result.json")) if os.path.exists(f"{rd}/{w}/result.json") else {})
                  for w in runmod.WATCHERS}
        again = r.counts()
        again.pop("memory_version_after"), saved.pop("memory_version_after")
        ok("counts", again == saved, f"{os.path.basename(rd)}: {len(saved)} counts recomputed from the run's files "
           + ("equal" if again == saved else f"DIFFER: {[k for k in saved if saved[k] != again.get(k)]}"))
        nf = glob.glob(f"{rd}/claude/01-narrative.json")
        if nf and saved.get("postings_collected"):
            nar = json.loads(json.load(open(nf[0]))["reply"][json.load(open(nf[0]))["reply"].find("{"):])
            full = json.load(open(f"{rd}/counts.json"))
            real = checks.check_report_numbers(nar, full)["result"]
            planted = runmod.plant(nar, full)
            pres = checks.check_report_numbers(planted["narrative"], full)["result"]
            p2 = runmod.plant(nar, full, also_declared=True)
            r2 = checks.check_report_numbers(p2["narrative"], full)
            ok("c6", real == "verified" and pres == "contradicted" and r2["result"] == "contradicted",
               f"{os.path.basename(rd)}: real narrative {real}; planted in the prose only "
               f"({planted['changed']['from']}->{planted['changed']['to']}) {pres}; planted in prose AND declared "
               f"value {r2['result']} ({r2['why'][:70]})")
        for w in runmod.WATCHERS:
            f = f"{rd}/{w}/checks.jsonl"
            if os.path.exists(f):
                can = [json.loads(l) for l in open(f) if '"canary": true' in l]
                ok("canary", can and all(c["result"] == "contradicted" for c in can),
                   f"{os.path.basename(rd)}/{w}: {len(can)} canary rows, results {[c['result'] for c in can]}")

    k = "greenhouse:toast:8334794"
    d2, d4 = m.read_version(2), m.read_version(4)
    s2, s4 = d2["records"][k]["facts"]["status"], d4["records"][k]["facts"]["status"]
    o2, o4 = memory.source_of(d2, s2), memory.source_of(d4, s4)
    ok("fresh", s2["value"] == "listed" and o2["observed_utc"].startswith("2026-11-17") and o2["seeded"]
       and s4["value"] == "gone" and o4["http_status"] == 404,
       f"v2 (written {d2['written_utc']}): {s2['value']} observed {o2['observed_utc']} seeded={o2['seeded']}; "
       f"v4: {s4['value']} HTTP {o4['http_status']} at {o4['observed_utc']}")

    # docs: a few numbers the documents state, recomputed from the files (not a full proof that the docs are right)
    import collections
    n_tests = sum(len(re.findall(r"^    def test_", open(f).read(), re.M)) for f in glob.glob("tests/test_*.py"))
    d2 = json.load(open(sorted(glob.glob("runs/*day2-live/counts.json"))[-1]))
    v4 = collections.Counter(r["facts"]["status"]["value"] for r in m.read_version(4)["records"].values()
                             if r.get("kind") == "posting")
    claims = [("README.md", r"# (\d+) tests, ~\d+ s", n_tests, "tests in tests/"),
              ("MEMORY.md", r"lists \*\*(\d+)\*\* postings that memory v2 called listed", d2["gone_confirmed"], "day-2 gone_confirmed"),
              ("EVIDENCE.md", r"\*\*(\d+) returned 404\*\*", d2["gone_confirmed"], "day-2 gone_confirmed"),
              ("README.md", r"\| \*\*17:01:10\*\* \| \*\*Day 2, LIVE\*\* \| ([\d,]+) postings", d2["postings_collected"], "day-2 postings"),
              ("MEMORY.md", r"\*\*gone (\d+) · listed", v4["gone"], "v4 gone"),
              ("MEMORY.md", r"· listed ([\d,]+) · live \d+ · not_listed_unverified \d+\*\*", v4["listed"], "v4 listed"),
              ("MEMORY.md", r"not_listed_unverified (\d+)\*\*", v4["not_listed_unverified"], "v4 not_listed_unverified")]
    replies = [json.load(open(f)) for f in glob.glob("runs/**/claude/*.json", recursive=True)]
    n_calls, usd = len(replies), round(sum(r.get("cost_usd") or 0 for r in replies), 2)
    claims += [("README.md", r"\*\*2\.1\.292\*\* .*?(\d+) calls on 2026-11-28", n_calls, "saved Claude replies"),
               ("SOURCES.md", r"\*\*Cost of the run-time calls:\*\* (\d+) Claude calls", n_calls, "saved Claude replies"),
               ("WORKERS.md", r"\(\*\*(\d+) calls in total\*\*\)", n_calls, "saved Claude replies")]
    for f, rx, want, what in claims:
        mm = re.search(rx, open(f, encoding="utf-8").read())
        got = int(mm.group(1).replace(",", "")) if mm else None
        ok("docs", got == want, f"{f} says {got} ({what}); the files say {want}")
    ok("docs", f"${usd:.2f}" in open("README.md").read() and f"${usd:.2f}" in open("WORKERS.md").read(),
       f"README and WORKERS state the Claude cost ${usd:.2f} (sum of cost_usd in {n_calls} saved replies)")

    for name, good, detail in res:
        print(f"{'PASS' if good else 'FAIL'}  {name:<10} {detail}")
    n_bad = sum(1 for _, g, _ in res if not g)
    print(f"\n{len(res) - n_bad}/{len(res)} PASS")
    return 0 if n_bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
