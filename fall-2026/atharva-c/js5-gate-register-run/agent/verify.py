"""S8: check every claim against the source, not against the code that made it.

    python3 -m agent.verify out/<run>                      # re-run the checks on a saved run
    python3 -m agent.verify out/<run> --plant count:new=99  # planted error (writes out/<run>/planted-*/)

What each check reads (see EVIDENCE_MATRIX.md for what it catches and why it
fails differently from the generator):

  count:listed:*   len(jobs) counted straight from this run's raw response bodies
  count:new / not_listed / unobserved
                   set differences of ids read straight from this run's raw files and
                   the previous run's raw files (named in the memory version S1 read)
  count:liveness:* HTTP status codes in liveness.jsonl (200 -> live, 404 -> gone, else unknown)
  listed / new     the uid's presence in those raw id sets
  live             the liveness row for the uid: 'live' needs HTTP 200, 'gone' needs HTTP 404,
                   'not checked' needs no row
  location/remote  the location field read straight from the raw JSON
  sponsorship      quote must be a verbatim substring of the raw text and mention
                   sponsorship/authorization; 'not stated' fails if the raw text mentions it
  pay              quote must be a verbatim substring of the raw text, and the two numbers
                   parsed from the quote (separate parser) must equal the claim.
                   v1.3 (check_pay_tiers): the claim must list as many tiers as there are
                   $ ranges in the raw text (counted with this module's own regex), and each
                   tier's label must be the nearest label before its quote. Applied to every
                   claim that has tiers, and to old claims with --strict-pay.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from agent import postings as P

SPONSOR_WORDS = re.compile(r"sponsor|visa|work authori[sz]ation|authori[sz]ed to work", re.I)
ANY_RANGE = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s?[kK]?(?:\s*USD)?\s*(?:-|–|—|to)\s*\$?\s?\d")
NUM = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s?([kK])?")


def row(claim, result, rederived, why=""):
    return {"id": claim["id"], "kind": claim["kind"], "value": claim.get("value"),
            "rederived": rederived, "result": result, "why": why}


# ---- single checks (unit-tested) ------------------------------------------------

def check_count(claim, recount: dict):
    name = claim["name"]
    if name not in recount:
        return row(claim, "fail", None, "cannot recount this number from the source")
    got = recount[name]
    return row(claim, "pass" if got == claim["value"] else "fail", got,
               "" if got == claim["value"] else "claim differs from the recount")


def _quote_nums(q: str):
    out = []
    for s, k in NUM.findall(q):
        v = float(s.replace(",", ""))
        out.append(int(round(v * 1000 if k else v)))
    return out[:2]


def check_pay(claim, source_text: str):
    if claim["value"] is None:
        m = ANY_RANGE.search(source_text or "")
        return row(claim, "fail" if m else "pass", m.group(0) if m else None,
                   "text states a $ range but the claim says none" if m else "no $ range in source")
    q = claim.get("quote") or ""
    if not q or q not in (source_text or ""):
        return row(claim, "fail", None, "quote is not a verbatim substring of the source")
    nums = _quote_nums(q)
    want = [claim["value"]["min"], claim["value"]["max"]]
    return row(claim, "pass" if nums == want else "fail", {"min": nums[0] if nums else None,
               "max": nums[1] if len(nums) > 1 else None},
               "" if nums == want else "numbers in the claim differ from the numbers in the quote")


def check_pay_tiers(claim, source_text: str):
    """v1.3: does the claim account for every $ range in the source, each under its own label?"""
    src = source_text or ""
    found = ANY_RANGE.findall(src)
    m = len(found)
    v = claim.get("value")
    if v is None:
        return row(claim, "fail" if m else "pass", {"ranges_in_source": m, "tiers_claimed": 0},
                   f"source has {m} $ ranges but the claim says none" if m else "")
    tiers = v.get("tiers")
    if tiers is None:      # a v1.2 claim: first range only
        return row(claim, "fail" if m > 1 else "pass", {"ranges_in_source": m, "tiers_claimed": 1},
                   f"claim lists 1 of {m} pay ranges in the source" if m > 1 else "")
    rd = {"ranges_in_source": m, "tiers_claimed": len(tiers)}
    if len(tiers) != m:
        return row(claim, "fail", rd, f"claim lists {len(tiers)} of {m} pay ranges in the source")
    pos = 0
    for i, t in enumerate(tiers):
        q = src.find(t.get("quote") or "\0", pos)
        if q < 0:
            return row(claim, "fail", rd, f"tier {i + 1}: quote not found in the source (in order)")
        if _quote_nums(t["quote"]) != [t["min"], t["max"]]:
            return row(claim, "fail", rd, f"tier {i + 1}: numbers differ from its quote")
        lab = src.rfind(t.get("label") or "\0", 0, q)
        if lab < 0 or ANY_RANGE.search(src, lab, q):
            return row(claim, "fail", rd, f"tier {i + 1}: label is not the nearest label before its range")
        pos = q + len(t["quote"])
    return row(claim, "pass", rd, "")


def check_sponsorship(claim, source_text: str):
    if claim["value"] == "not stated":
        m = SPONSOR_WORDS.search(source_text or "")
        return row(claim, "fail" if m else "pass", m.group(0) if m else "no mention",
                   "source mentions sponsorship/authorization" if m else "")
    q = claim.get("quote") or ""
    if not q or q not in (source_text or ""):
        return row(claim, "fail", None, "quote is not a verbatim substring of the source")
    if not SPONSOR_WORDS.search(q):
        return row(claim, "fail", q, "quote does not mention sponsorship or authorization")
    return row(claim, "pass", "quote found in source", "reading of the quote is NOT checked here")


def check_live(claim, liveness_rows):
    r = next((x for x in liveness_rows if x["uid"] == claim["uid"]), None)
    v = claim["value"]
    if v == "not checked":
        return row(claim, "pass" if r is None else "fail", None if r is None else r["http"])
    if r is None:
        return row(claim, "fail", None, "no liveness request was made for this posting")
    expect = {"live": 200, "gone": 404}.get(v)
    if expect is not None:
        ok = r["http"] == expect and r["result"] == v
    else:
        ok = r["http"] not in (200, 404) or r["result"] == "unknown"
    return row(claim, "pass" if ok else "fail", r["http"], "" if ok else f"HTTP {r['http']} does not support '{v}'")


def check_location(claim, raw_location):
    ok = claim["value"] == raw_location
    return row(claim, "pass" if ok else "fail", raw_location)


def check_remote(claim, raw_location):
    want = "remote" in (raw_location or "").lower()
    return row(claim, "pass" if claim["value"] == want else "fail", want)


# ---- reading the source straight from raw files -------------------------------

def raw_boards(run_dir: Path) -> dict:
    """{board: {"ats", "jobs": {id: job}}} from the last 2xx raw file per board."""
    out = {}
    for f in sorted((run_dir / "raw").glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))
        if not (200 <= int(rec.get("status") or 0) <= 299):
            continue
        body = rec["body"] if not isinstance(rec["body"], str) else json.loads(rec["body"])
        if isinstance(body, list):
            out[rec["board"]] = {"ats": "lever", "file": str(f), "jobs": {str(j["id"]): j for j in body}}
        else:
            out[rec["board"]] = {"ats": "greenhouse", "file": str(f),
                                 "jobs": {str(j["id"]): j for j in body.get("jobs", [])}}
    return out


def raw_location(ats, job):
    return (job.get("location") or {}).get("name") if ats == "greenhouse" else (job.get("categories") or {}).get("location")


def raw_text(board, ats, job):
    rows = P._greenhouse(board, {"jobs": [job]}) if ats == "greenhouse" else P._lever(board, [job])
    return rows[0]["text"]


def earlier_ids(earlier) -> set[str]:
    """uids listed in any run before the previous one. earlier: [(raw_dir, ok_boards)]."""
    ids = set()
    for d, ok in earlier or ():
        rb = raw_boards(Path(d))
        ids |= {f"{b}:{i}" for b in ok for i in rb.get(b, {}).get("jobs", {})}
    return ids


def recount(run_dir: Path, ok_today: list[str], prev_raw_dir, prev_ok: list[str], liveness_rows,
            earlier=()) -> dict:
    today = raw_boards(run_dir)
    rc = {}
    for b in ok_today:
        rc[f"listed:{b}"] = len(today[b]["jobs"])
    rc["listed:total"] = sum(rc[f"listed:{b}"] for b in ok_today)
    t_ids = {f"{b}:{i}" for b in ok_today for i in today[b]["jobs"]}
    prev = raw_boards(Path(prev_raw_dir)) if prev_raw_dir else {}
    p_ids = {f"{b}:{i}" for b in prev_ok for i in prev.get(b, {}).get("jobs", {})}
    e_ids = earlier_ids(earlier) - p_ids      # v1.4 (JS5): seen before the previous run, not in it
    rc["new"] = len(t_ids - p_ids - e_ids)
    rc["not_listed"] = len({u for u in p_ids - t_ids if u.split(":", 1)[0] in ok_today})
    rc["unobserved"] = len({u for u in p_ids if u.split(":", 1)[0] not in ok_today})
    # v1.4 (JS5, 2026-12-07): v1.3 set this to 0 ("only possible with 2+ earlier runs; a nonzero claim
    # fails here on purpose"). Day 3 was the first run with 2 earlier runs and a real relisting.
    rc["relisted"] = len(t_ids & e_ids)
    rc["liveness:live"] = sum(1 for r in liveness_rows if r["http"] == 200 and r["result"] == "live")
    rc["liveness:gone"] = sum(1 for r in liveness_rows if r["http"] == 404)
    rc["liveness:unknown"] = len(liveness_rows) - rc["liveness:live"] - rc["liveness:gone"]
    return rc, t_ids, p_ids | e_ids, today


def verify(run_dir: Path, claims, liveness_rows, prev_raw_dir, prev_ok, ok_today, root: Path,
           strict_pay: bool = False, earlier=()):
    rc, t_ids, p_ids, today = recount(run_dir, ok_today, prev_raw_dir, prev_ok, liveness_rows, earlier)
    rows = []
    for c in claims:
        ev = c.get("evidence") or {}
        if not ev.get("file") or not (root / ev["file"]).exists():
            rows.append(row(c, "fail", None, "evidence pointer does not resolve"))
            continue
        k = c["kind"]
        if k == "count":
            rows.append(check_count(c, rc))
            continue
        board, pid = c["uid"].split(":", 1)
        src = today.get(board, {})
        job = src.get("jobs", {}).get(pid)
        if k == "listed":
            rows.append(row(c, "pass" if (c["uid"] in t_ids) == c["value"] else "fail", c["uid"] in t_ids))
        elif k == "new":
            rows.append(row(c, "pass" if (c["uid"] not in p_ids) == c["value"] else "fail", c["uid"] not in p_ids))
        elif k == "live":
            rows.append(check_live(c, liveness_rows))
        elif job is None:
            rows.append(row(c, "fail", None, "posting not in this run's raw files"))
        elif k == "location":
            rows.append(check_location(c, raw_location(src["ats"], job)))
        elif k == "remote":
            rows.append(check_remote(c, raw_location(src["ats"], job)))
        elif k == "sponsorship":
            rows.append(check_sponsorship(c, raw_text(board, src["ats"], job)))
        elif k == "pay":
            text = raw_text(board, src["ats"], job)
            r = check_pay(c, text)
            if strict_pay or (isinstance(c.get("value"), dict) and "tiers" in c["value"]):
                r2 = check_pay_tiers(c, text)
                if r2["result"] == "fail":
                    r = dict(r2, why=r2["why"] if r["result"] == "pass" else f"{r['why']}; {r2['why']}")
            rows.append(r)
        else:
            rows.append(row(c, "fail", None, f"no check for kind {k}"))
    return rows, rc


def plant(claims, spec: str):
    """spec 'claim_id=value' or 'claim_id.min=value' (pay). Returns (claims, what)."""
    cid, val = spec.split("=", 1)
    field = None
    if cid.endswith((".min", ".max")):
        cid, field = cid.rsplit(".", 1)
    out = json.loads(json.dumps(claims))
    for c in out:
        if c["id"] == cid:
            old = c["value"][field] if field else c["value"]
            new = json.loads(val)
            if field:
                c["value"][field] = new
            else:
                c["value"] = new
            return out, {"claim": cid, "field": field, "true_value": old, "planted_value": new}
    raise SystemExit(f"no claim {cid}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agent.verify")
    ap.add_argument("run_dir")
    ap.add_argument("--plant", action="append", default=[], help="claim_id=value, planted error (labeled)")
    ap.add_argument("--reverify", action="store_true",
                    help="v1.4: recount new/relisted against every earlier run in memory; writes reverify-v1.4.json "
                         "next to (never over) the run's own verify.json")
    ap.add_argument("--strict-pay", action="store_true",
                    help="v1.3: also require every pay claim to list every $ range in the source")
    args = ap.parse_args(argv)
    root = Path.cwd()
    rd = Path(args.run_dir)
    meta = json.loads((rd / "run.json").read_text())
    claims = json.loads((rd / "claims.json").read_text())
    lv = [json.loads(l) for l in (rd / "liveness.jsonl").read_text().splitlines() if l.strip()]
    lv = [r for r in lv if "uid" in r]
    planted = []
    for spec in args.plant:
        claims, what = plant(claims, spec)
        planted.append(what)
    earlier = []
    if args.reverify:
        hist = root / "state" / "history" / f"seen-v{meta['base_version']:04d}.json"
        runs = json.loads(hist.read_text())["data"].get("runs", []) if meta.get("base_version") else []
        earlier = [(r["raw_dir"], r["ok_boards"]) for r in runs if r["raw_dir"] != meta["prev_raw_dir"]]
    rows, rc = verify(rd, claims, lv, meta["prev_raw_dir"], meta["prev_ok"], meta["ok_boards"], root,
                      strict_pay=args.strict_pay, earlier=earlier)
    fails = [r for r in rows if r["result"] == "fail"]
    status = "verified" if not fails else "WITHHELD"
    print(f"{rd}{' (--strict-pay)' if args.strict_pay else ''}: {len(rows)} claims, {len(rows) - len(fails)} pass, {len(fails)} fail -> summary {status}")
    for r in fails:
        print(f"  FAIL {r['id']}: claim {r['value']!r}, re-derived {r['rederived']!r} ({r['why']})")
    if args.reverify and not planted:
        (rd / "reverify-v1.4.json").write_text(json.dumps(
            {"label": "re-verification with verify v1.4 (relisted recount); the run's own verify.json is unchanged",
             "earlier_runs": earlier, "status": status, "recount": rc, "rows": rows}, indent=2) + "\n")
        print(f"  -> {rd}/reverify-v1.4.json (earlier runs: {[e[0] for e in earlier]})")
    if planted:
        tag = "planted-" + "-".join(re.sub(r"[^A-Za-z0-9]+", "_", p["claim"]) for p in planted)
        out = rd / tag
        out.mkdir(exist_ok=True)
        (out / "planted.json").write_text(json.dumps({"label": "PLANTED ERROR, not a real claim", "planted": planted},
                                                     indent=2) + "\n")
        (out / "verify.json").write_text(json.dumps({"status": status, "rows": rows}, indent=2) + "\n")
        print(f"  (planted: {planted}) -> {out}/")
    return 0 if status == "verified" or planted else 1


if __name__ == "__main__":
    raise SystemExit(main())
