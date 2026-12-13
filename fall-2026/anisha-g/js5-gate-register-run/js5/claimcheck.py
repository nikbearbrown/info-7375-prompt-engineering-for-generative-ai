"""The claim-to-evidence check (separate code from js5/report.py; it imports nothing from it). For each claim it opens the
record the claim names, recomputes the value from that record, and says SUPPORTED, CONTRADICTED or UNSUPPORTED (no record).
Usage: python3 -m js5.claimcheck [--report out/report/report.json] [--out out/claims]  ->  graph.json, graph.md (with a Mermaid graph)"""
import argparse, gzip, hashlib, json, re, sys
from datetime import datetime
from pathlib import Path
from js5 import io


def J(p): return json.loads(Path(p).read_text())


LIVE_MAX_AGE_H = 2      # my APPROVAL.md §2b; review finding #3


def check(c, now=None):
    now = now or datetime.now().astimezone()
    k = c.get("kind")
    if not k: return "UNSUPPORTED", None, "no record names this claim"
    if k == "eval_count":
        got = J("out/eval/result.json")[c["field"]]; return ok(got == c["value"]), "out/eval/result.json", f"{c['field']} = {got}"
    if k == "my_labels_skip":
        md = Path("eval/candidates.md"); h = hashlib.sha256(md.read_bytes()).hexdigest()
        frozen = Path("eval/candidates.frozen.sha256").read_text().split()[0]
        n = sum(1 for l in md.read_text().splitlines() if re.match(r"^\|\s*\d+\s*\|", l) and l.split("|")[7].strip().lower() == "yes")
        return ok(n == c["value"] and h == frozen), "eval/candidates.md", f"{n} rows marked yes; file hash {'matches' if h == frozen else 'DIFFERS from'} the frozen one"
    if k == "eval_fooled":
        got = len(J("out/eval/result.json")["agent_kept_but_I_must_skip"]); return ok(got == c["value"]), "out/eval/result.json", f"{got} kept-but-must-skip"
    if k == "gate_decision":
        d = J(c["file"]); good = d["decision"] == c["value"] and (c.get("approver") in (None, d["approval"]["approver"]))
        return ok(good), c["file"], f"decision {d['decision']}, approver {d['approval']['approver']}"
    if k == "all_live":
        prop = J(c["proposal"]); rec = {x["id"]: x for x in J(c["live_records"])}
        ids = [p["id"] for p in prop["postings"]]
        bad = [i for i in ids if (rec.get(i) or {}).get("result") != "live"]
        if bad: return "CONTRADICTED", c["live_records"], f"NOT live in the records: {[(b, (rec.get(b) or {}).get('result'), (rec.get(b) or {}).get('http')) for b in bad]}"
        times = [datetime.fromisoformat(rec[i]["at"]) for i in ids]
        oldest = min(times)
        if (now - oldest).total_seconds() > LIVE_MAX_AGE_H * 3600:      # review finding #3
            return "CONTRADICTED", c["live_records"], f"the oldest live record ({oldest.isoformat()}) is older than {LIVE_MAX_AGE_H} hours at {now.isoformat(timespec='seconds')}"
        if not c.get("as_of"):                                          # review finding #4
            return "CONTRADICTED", c["live_records"], "the claim says 'live' but states no time"
        if datetime.fromisoformat(c["as_of"]) != oldest:
            return "CONTRADICTED", c["live_records"], f"the claim says live as of {c['as_of']}, the oldest record is {oldest.isoformat()}"
        return "SUPPORTED", c["live_records"], f"every shortlisted id has a live record; oldest {oldest.isoformat()}, within {LIVE_MAX_AGE_H} h at {now.isoformat(timespec='seconds')}"
    if k == "expiry_hours":
        a = J(c["file"])["approval"]; h = (datetime.fromisoformat(a["expires_at"]) - datetime.fromisoformat(a["approved_at"])).total_seconds() / 3600
        return ok(h == c["value"]), c["file"], f"expires_at - approved_at = {h:g} h"
    if k == "change_cases":
        cs = {x["case"]: x["decision"] for x in J("out/dec13/change_one_posting.json")["cases"]}
        loc = next(v for kk, v in cs.items() if kk.startswith("location")); sp = next(v for kk, v in cs.items() if kk.startswith("only extra spaces"))
        return ok(loc == c["value"]["location"] and sp == c["value"]["spaces"]), "out/dec13/change_one_posting.json", f"location -> {loc}, spaces -> {sp}"
    if k == "log_contains":
        t = Path(c["file"]).read_text(); miss = [s for s in c["value"] if s not in t]
        return ok(not miss), c["file"], ("all expected lines present" if not miss else f"missing: {miss}")
    if k == "collection":
        n = 0; boards = {}
        for w in "AB":
            with gzip.open(f"data/{c['run']}/corpus_{w}.jsonl.gz", "rt") as f: n += sum(1 for _ in f)
            boards.update(J(f"data/{c['run']}/summary_{w}.json")["boards"])
        oks = sum(1 for b in boards.values() if b["status"] == "ok")
        return ok(n == c["value"]["postings"] and oks == c["value"]["boards_ok"]), f"data/{c['run']}/corpus_*.jsonl.gz, summary_*.json", f"{n} postings, {oks}/{len(boards)} boards ok"
    return "UNSUPPORTED", None, f"unknown evidence kind {k!r}"


def ok(b): return "SUPPORTED" if b else "CONTRADICTED"


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--report", default="out/report/report.json"); ap.add_argument("--out", default="out/claims")
    a = ap.parse_args(argv); cs = J(a.report); res = []
    for c in cs:
        v, rec, why = check(c); res.append({"id": c["id"], "claim": c["text"], "verdict": v, "record": rec, "recomputed": why})
    Path(a.out).mkdir(parents=True, exist_ok=True); io.write(Path(a.out, "graph.json"), json.dumps(res, indent=1, ensure_ascii=False))
    lines = [f"# Claim-to-evidence graph (`{a.report}`)", "", "| Claim | Verdict | Record | Recomputed from the record |", "|---|---|---|---|"]
    lines += [f"| **{r['id']}** {r['claim']} | **{r['verdict']}** | {('`' + r['record'] + '`') if r['record'] else '—'} | {r['recomputed']} |" for r in res]
    lines += ["", "```mermaid", "graph LR"]
    for r in res:
        node = f"{r['id']}[\"{r['id']}: {r['claim'][:40].replace(chr(34), '')}…\"]"
        lines.append(f"  {node} -->|{r['verdict']}| R{r['id']}[\"{(r['record'] or 'NO RECORD').replace(chr(34), '')}\"]")
    lines += ["```"]
    io.write(Path(a.out, "graph.md"), "\n".join(lines) + "\n")
    for r in res: print(f"{r['id']:4s} {r['verdict']:13s} {r['claim'][:70]:70s} <- {r['record'] or 'NO RECORD'}: {r['recomputed']}")
    bad = [r for r in res if r["verdict"] != "SUPPORTED"]
    print(f"\n{len(res) - len(bad)} supported, {sum(r['verdict'] == 'CONTRADICTED' for r in res)} contradicted, {sum(r['verdict'] == 'UNSUPPORTED' for r in res)} unsupported")
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
