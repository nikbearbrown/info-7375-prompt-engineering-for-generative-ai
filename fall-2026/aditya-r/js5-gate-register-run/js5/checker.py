"""Independent source checker for a proposal (APPROVAL.md section 8, G7; packet/pre-mortem.md PM-1).

What makes it independent of the generator (js5/screen.py, js5/proposal.py):
- It imports only the standard library: no js5, js3 or inherited module (tests/test_independence.py checks
  this by reading the import statements).
- It reads each raw capture file itself: gunzip, sha256 against the capture-time sidecar, then JSON.
- It finds each posting by id in the raw jobs array, not through the generator's parsed records.
- It renders HTML to text with its own parser, so a quoted sentence must survive a second rendering.
- It recomputes the proposal fingerprint with its own canonical encoder.
- It judges a workplace claim with its own, more conservative rule. A structured on-site/hybrid signal
  (Ashby workplaceType Hybrid/OnSite, #LI-Onsite, #LI-Hybrid, "on-site") CONTRADICTS any claim that
  says "remote". A weaker text cue needs a human read.
- It recomputes the partition of every posting in scope from the raw ids, and checks the counts.
- It never reads the proposal's `label` or `scope.plant`, so it cannot catch a planted run by its label.

What it still shares with the generator: the same author (Claude Code), the same saved captures, and
APPROVAL.md's definitions. It cannot tell whether a correct quote was read correctly, or whether a job is
worth Priya's time.

    python3 -m js5.checker out/runs/<run>/proposal.json [--root DIR]    (exit 0 PASS / PASS_WITH_FLAGS, 3 FAIL)
"""
import gzip
import hashlib
import html
import json
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

BLOCK = {"p", "br", "li", "ul", "ol", "div", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "td", "section", "table"}
STRONG_NONREMOTE_TEXT = re.compile(r"#LI-(?:Onsite|Hybrid)\b|\bon[\s\-‐-―]?site\b", re.I)
WEAK_NONREMOTE_TEXT = re.compile(r"\bhybrid\b(?!\s+cloud)|\bin[\s\-‐-―]office\b|\bwithin \d+ miles\b|"
                                 r"\boffice expectation\b|\bmetropolitan area\b", re.I)
REMOTE_TEXT = re.compile(r"\bremote(?:ly)?\b", re.I)
AUTH_WORDS = re.compile(r"sponsor|\bvisas?\b|citizen|clearance|authori[sz]ed to work|authori[sz]ation to work|green card|"
                        r"work permit|\bh-?1b\b|permanent resident", re.I)
EEO_WORDS = re.compile(r"regardless of|equal (?:employment )?opportunit|without regard to", re.I)


# ------------------------------------------------------------------ own reader and renderer

class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        elif tag in BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def own_text(job, provider):
    raw = job.get("descriptionHtml") if provider == "ashby" else html.unescape(job.get("content") or "")
    p = _Text()
    p.feed(raw or "")
    p.close()
    return "".join(p.out)


def squash(s):
    return " ".join(unicodedata.normalize("NFC", s or "").split())


def open_capture(root, rel):
    p = Path(root) / rel
    meta = json.loads(Path(str(p) + ".meta.json").read_text(encoding="utf-8"))
    raw = p.read_bytes()
    body = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    return meta, hashlib.sha256(body).hexdigest(), json.loads(body.decode("utf-8"))


def own_fingerprint(obj):
    def nfc(o):
        if isinstance(o, str):
            return unicodedata.normalize("NFC", o)
        if isinstance(o, list):
            return [nfc(x) for x in o]
        if isinstance(o, dict):
            return {unicodedata.normalize("NFC", k): nfc(v) for k, v in o.items()}
        if isinstance(o, float):
            raise ValueError("float in proposal")
        return o
    return hashlib.sha256(json.dumps(nfc(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ the checks

def check(proposal_path, root):
    root = Path(root)
    proposal_path = Path(proposal_path)
    P = json.loads(proposal_path.read_text(encoding="utf-8"))
    rows = []

    def row(item, claim, verdict, detail, raw=None):
        rows.append({"item": item, "claim": claim, "verdict": verdict, "detail": detail, "raw": raw})

    fp = own_fingerprint(P)
    fp_file = proposal_path.parent / "fingerprint.txt"
    if fp_file.exists():
        same = fp_file.read_text().strip() == fp
        row("proposal", "fingerprint", "OK" if same else "FAIL",
            "fingerprint.txt equals the checker's own recomputation" if same else "fingerprint.txt differs from the checker's recomputation")

    allowed = {(b["provider"], b["board"]) for ws in json.loads((root / "config/boards.json").read_text())["watchers"].values() for b in ws}
    caps, ids_in_scope = {}, set()
    for b in P["scope"]["boards"]:
        rel = b["file"]
        meta, sha, data = open_capture(root, rel)
        ok = sha == meta["body_sha256"] == b["body_sha256"]
        row(rel, "capture bytes", "OK" if ok else "FAIL", f"body sha256 {sha[:16]}… (sidecar {meta['body_sha256'][:16]}…, proposal {b['body_sha256'][:16]}…)")
        if (b["provider"], b["board"]) not in allowed:
            row(rel, "allow-list", "FAIL", f"{b['provider']}:{b['board']} is not on config/boards.json")
        jobs = data["jobs"]
        total = (data.get("meta") or {}).get("total")
        complete = isinstance(total, int) and total == len(jobs)
        caps[rel] = {"meta": meta, "jobs": jobs, "provider": b["provider"], "board": b["board"], "complete": complete}
        for j in jobs:
            ids_in_scope.add(f"{b['provider']}:{b['board']}:{j['id']}")
        if b["jobs"] != len(jobs):
            row(rel, "job count", "FAIL", f"proposal says {b['jobs']}, raw has {len(jobs)}")

    def lookup(item):
        src = item.get("source") or {}
        cap = caps.get(src.get("file"))
        if cap is None:
            row(item["key"], "source", "FAIL", f"source file {src.get('file')} is not a scoped capture")
            return None, None
        jid = item["key"].rsplit(":", 1)[1]
        hits = [(i, j) for i, j in enumerate(cap["jobs"]) if str(j.get("id")) == jid]
        if not hits:
            row(item["key"], "observation", "FAIL", f"id {jid} is not in {src['file']}")
            return cap, None
        i, job = hits[0]
        if src.get("pointer") != f"/jobs/{i}":
            row(item["key"], "pointer", "FAIL", f"pointer {src.get('pointer')} but the id is at /jobs/{i}")
        if src.get("observed_utc") != cap["meta"]["observed_utc"]:
            row(item["key"], "observation", "FAIL", f"observed_utc {src.get('observed_utc')} != sidecar {cap['meta']['observed_utc']}")
        return cap, job

    def check_item(item):
        cap, job = lookup(item)
        if job is None:
            return
        prov = cap["provider"]
        text = own_text(job, prov)
        flat = squash(text)
        raw_loc = job.get("location") if prov == "ashby" else (job.get("location") or {}).get("name")
        for c in item["claims"]:
            f, v = c["field"], c["value"]
            for e in c.get("evidence", []):
                if e.get("kind") == "quote" and squash(e["text"]) not in flat:
                    if re.sub(r"\s+", "", e["text"]) in re.sub(r"\s+", "", text):
                        # evidence/first_checker_run/README.md: matches only if whitespace is ignored -> a human looks
                        row(item["key"], f, "NEEDS_HUMAN_READ",
                            f"quote matches the raw text only when whitespace is ignored (the generator's rendering added spaces): {e['text'][:100]}")
                    else:
                        row(item["key"], f, "FAIL", f"quote not found in the raw text by the checker's renderer: {e['text'][:100]}")
                if e.get("kind") == "field" and e["field"] in ("isRemote", "workplaceType"):
                    if job.get(e["field"]) != e["value"]:
                        row(item["key"], f, "FAIL", f"{e['field']} claimed {e['value']!r}, raw {job.get(e['field'])!r}")
            if f == "title":
                row(item["key"], f, "OK" if squash(v) == squash(job.get("title")) else "FAIL", f"raw {job.get('title')!r}")
            elif f == "location":
                row(item["key"], f, "OK" if squash(v) == squash(raw_loc) else "FAIL", f"raw {raw_loc!r}")
            elif f == "observation":
                row(item["key"], f, "OK", f"id present in {item['source']['file']} observed {cap['meta']['observed_utc']}")
            elif f == "workplace":
                strong = []
                if prov == "ashby" and job.get("workplaceType") in ("Hybrid", "OnSite", "Onsite"):
                    strong.append(f"workplaceType={job.get('workplaceType')}")
                strong += [m.group(0) for m in STRONG_NONREMOTE_TEXT.finditer(text)]
                weak = [m.group(0) for m in WEAK_NONREMOTE_TEXT.finditer(text)]
                remote = (prov == "ashby" and (job.get("isRemote") is True or job.get("workplaceType") == "Remote")) or \
                    bool(REMOTE_TEXT.search(text)) or "remote" in (raw_loc or "").lower()
                raw = {"isRemote": job.get("isRemote"), "workplaceType": job.get("workplaceType"), "location": raw_loc,
                       "strong_non_remote": strong[:6], "weak_non_remote": weak[:6]}
                lv = v.lower()
                if "conflict" in lv:
                    verdict = "OK" if remote and (strong or weak) else "FAIL"
                    row(item["key"], f, verdict, "both remote and non-remote signals are in the raw record" if verdict == "OK"
                        else "claimed conflicting, but the raw record does not show both kinds of signal", raw)
                elif "remote" in lv:
                    if strong:
                        row(item["key"], f, "CONTRADICTED", f"claimed {v!r}, but the raw record says {', '.join(strong[:4])}", raw)
                    elif weak:
                        row(item["key"], f, "NEEDS_HUMAN_READ", f"claimed {v!r}; weaker non-remote cues in the text: {', '.join(weak[:4])}", raw)
                    elif not remote:
                        row(item["key"], f, "FAIL", f"claimed {v!r}, but no remote cue is in the raw record", raw)
                    else:
                        row(item["key"], f, "OK", "a remote cue and no non-remote cue in the raw record", raw)
                elif "boston" in lv:
                    ok = re.search(r"boston|massachusetts|,\s*MA\b", raw_loc or "", re.I)
                    row(item["key"], f, "OK" if ok else "FAIL", f"raw location {raw_loc!r}", raw)
                else:
                    row(item["key"], f, "NEEDS_HUMAN_READ", f"workplace claim {v!r} is not one the checker can judge", raw)
            elif f == "authorization":
                sents = [s for s in re.split(r"(?<=[.!?])\s+|\n+", text) if AUTH_WORDS.search(s) and not EEO_WORDS.search(s)]
                if v.startswith("no statement found"):
                    row(item["key"], f, "NEEDS_HUMAN_READ" if sents else "OK",
                        ("the checker's broader scan found: " + " | ".join(squash(s)[:120] for s in sents[:3])) if sents
                        else "the checker's broader scan also found no authorization sentence")
                else:
                    row(item["key"], f, "OK" if c.get("evidence") else "FAIL", "quotes verified above" if c.get("evidence") else "no quote cited")
            elif f in ("level", "pay"):
                row(item["key"], f, "OK", "every quote verified verbatim (any failure is listed separately)")

    for it in P.get("covered", []) + P.get("needs_a_person", []):
        check_item(it)

    # skipped items: a DEAD claim must rest on a 404 or on absence from a verified-complete board
    per_job = {pj["key"]: pj for pj in P["scope"].get("per_job", [])}
    for s in P.get("skipped_after_filter", []):
        if "DEAD" in s["reasons"]:
            provider, board, jid = s["key"].split(":", 2)
            cap = next((c for c in caps.values() if c["provider"] == provider and c["board"] == board), None)
            present = cap is not None and any(str(j["id"]) == jid for j in cap["jobs"])
            pj = per_job.get(s["key"])
            st = None
            if pj:
                m, _, _ = open_capture(root, pj["file"])
                st = m["status"]
            ok = (not present) and (st == 404 or (cap is not None and cap["complete"]))
            row(s["key"], "DEAD", "OK" if ok else "FAIL",
                f"present in scope: {present}; per-job status: {st}; board verified complete: {cap and cap['complete']}")

    # the partition of every posting in scope, recomputed from raw ids
    rej_file = proposal_path.parent / P["filter_rejected"]["keys_file"]
    rej = rej_file.read_text().split() if rej_file.exists() else None
    if rej is None or hashlib.sha256(("\n".join(rej) + "\n").encode()).hexdigest() != P["filter_rejected"]["keys_sha256"]:
        row("filter_rejected", "keys file", "FAIL", "the keys file is missing or its sha256 differs from the proposal")
        rej = []
    groups = {"covered": [i["key"] for i in P["covered"]], "overflow": [o["key"] for o in P["overflow"]],
              "earlier_batches": list(P["scope"].get("earlier_batches", [])), "needs_a_person": [i["key"] for i in P["needs_a_person"]],
              "skipped_in_scope": [s["key"] for s in P["skipped_after_filter"] if s["key"] in ids_in_scope],
              "filter_rejected": rej}
    allk = [k for g in groups.values() for k in g]
    dup = len(allk) - len(set(allk))
    missing = ids_in_scope - set(allk)
    extra = set(allk) - ids_in_scope
    ok = not dup and not missing and not extra and P["filter_rejected"]["count"] == len(rej) and P["counts"]["postings_in_scoped_captures"] == len(ids_in_scope)
    row("proposal", "partition of the postings in scope", "OK" if ok else "FAIL",
        {"in_scope_raw": len(ids_in_scope), **{g: len(v) for g, v in groups.items()}, "duplicates": dup,
         "missing": sorted(missing)[:5], "not_in_scope": sorted(extra)[:5]})
    if P["decision_covers"] != groups["covered"]:
        row("proposal", "decision_covers", "FAIL", "decision_covers does not list exactly the covered keys in order")

    verdicts = [r["verdict"] for r in rows]
    status = "FAIL" if any(v in ("FAIL", "CONTRADICTED") for v in verdicts) else (
        "PASS_WITH_FLAGS" if "NEEDS_HUMAN_READ" in verdicts else "PASS")
    return {"checker": "js5/checker.py (standard library only; shares no code with the generator)",
            "proposal_fingerprint": fp, "status": status,
            "summary": {v: verdicts.count(v) for v in sorted(set(verdicts))}, "results": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    root = Path(__file__).resolve().parent.parent
    if "--root" in argv:
        i = argv.index("--root")
        root = Path(argv[i + 1])
        del argv[i:i + 2]
    rep = check(argv[0], root)
    out = Path(argv[0]).parent / "check.json"
    out.write_text(json.dumps(rep, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{rep['status']}  {rep['summary']}  fingerprint {rep['proposal_fingerprint'][:16]}…  -> {out}")
    for r in rep["results"]:
        if r["verdict"] not in ("OK",):
            print(f"  {r['verdict']:16} {r['item']} · {r['claim']}: {r['detail']}")
    return 0 if rep["status"] != "FAIL" else 3


if __name__ == "__main__":
    sys.exit(main())
