"""PLAN v1 S7 and S8: the checks C1-C6 and the report.

    python3 -B -m agent.checks --diff v1-to-v2            # + live C1b GETs
    python3 -B -m agent.checks --diff v1-to-v2 --planted  # SEEDED planted errors

Every check is a lookup against a source (a raw file, a structured ATS field,
a fresh request, a recount), never a model re-reading its own output.
"""

import argparse
import gzip
import hashlib
import json
import pathlib
import random
import re
import sys

from agent import corpus, evidence, js4, net, workers
from agent.policy import Policy

ROOT = js4.ROOT
SPONSOR_WORDS = ("sponsor", "visa", "work authorization", "authorized to work",
                 "immigration")
NUM = re.compile(r"\$?\s*(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*([kK])?")


# ---------------- helpers ----------------

def raw_ids(run_dir):
    """{board_key: set(ids)} straight from a run's raw JSON (no parser)."""
    out = {}
    for f in sorted((ROOT / run_dir / "raw").glob("*-http200.body.gz")):
        ats, rest = f.name.split("-", 1)
        board = rest.split("-attempt")[0]
        out[f"{ats}/{board}"] = set(js4.raw_job_ids(
            ats, gzip.decompress(f.read_bytes())))
    return out


def numbers(text):
    """Every number in text, normalized: '$180K' = '180,000' = 180000."""
    vals = set()
    for m in NUM.finditer(text or ""):
        v = float(m.group(1).replace(",", ""))
        if m.group(2):
            v *= 1000
        vals.add(v)
    return vals


def v(claim, check, looked_up, verdict, detail):
    return dict(claim, check=check, looked_up=looked_up, verdict=verdict,
                detail=detail)


# ---------------- C1-C5 on one claim ----------------

def c1a(key, today_ids, board_status):
    board, pid = key.rsplit("/", 1)
    if board_status.get(board) != "ok":
        return "unchecked: no source to look up", f"board {board} not ok today"
    if pid in today_ids.get(board, set()):
        return "checked", "id is in today's raw listing"
    return "withdrawn", "id is NOT in today's raw listing"


def c2(key, day1_ids, gone_titles, posts):
    board, pid = key.rsplit("/", 1)
    if pid in day1_ids.get(board, set()):
        return "withdrawn", "id IS in the day-1 raw listing: not new"
    p = posts[key]
    sig = (p["title"].strip().lower(), tuple(sorted(p["locations"])))
    if sig in gone_titles.get(board, set()):
        return "checked", ("absent from day 1; POSSIBLE REPOST: a gone "
                           "posting had the same title and locations")
    return "checked", "id absent from the day-1 raw listing"


def c3(claim, p, raw_job):
    locs = [l.lower() for l in p["locations"]]
    if claim["field"] == "location":
        val = str(claim["value"] or "").lower()
        parts = [x.strip() for x in re.split(r"[;|()]", val) if x.strip()]
        hits = [x for x in parts if any(x in l or l in x for l in locs)]
        if hits and len(hits) == len([x for x in parts if len(x) > 3]):
            return "checked", f"every part matches a structured location {p['locations']}"
        if hits:
            return "checked", (f"partly: {hits} match structured locations "
                               f"{p['locations']}; the rest "
                               f"{[x for x in parts if x not in hits]} does not")
        return "withdrawn", f"no part matches structured locations {p['locations']}"
    # remote
    val = claim["value"]
    flag = None
    if p["ats"] == "ashby":
        flag = "remote" if p.get("is_remote") else None
    elif p["ats"] == "lever":
        flag = (raw_job or {}).get("workplaceType")
    # JS5: Ashby's structured workplaceType decides remote/hybrid/onsite, and
    # a "not_stated" claim is withdrawn when the board does state it.
    wpt = ((raw_job or {}).get("workplaceType") or "").lower().replace("-", "")
    if p["ats"] == "ashby" and wpt in ("remote", "hybrid", "onsite"):
        if val in ("remote", "hybrid", "onsite"):
            return (("checked" if val == wpt else "withdrawn"),
                    f"Ashby workplaceType = {raw_job['workplaceType']}")
        if val == "not_stated":
            return ("withdrawn", f"claim says not stated, but Ashby "
                    f"workplaceType = {raw_job['workplaceType']}")
    if any("remote" in l for l in locs):
        flag = flag or "remote (a structured location says Remote)"
    if val == "remote":
        return (("checked", f"structured: {flag}") if flag and "remote" in flag
                else ("withdrawn", "no structured remote flag or location"))
    if val in ("hybrid", "onsite"):
        if p["ats"] == "lever" and flag:
            return (("checked" if flag == val else "withdrawn"),
                    f"Lever workplaceType = {flag}")
        return ("unchecked: no source to look up",
                f"{p['ats']} has no structured hybrid/onsite field; "
                f"structured locations: {p['locations']}")
    return "unchecked: no source to look up", f"value {val!r}"


CITIZENSHIP_WORDS = ("citizenship", "citizen", "clearance",
                     "permanent resident")


def c4(claim, p):
    text = evidence.posting_text(p).lower()
    present = [w for w in SPONSOR_WORDS if w in text]
    if claim["value"] == "not_stated":
        return (("checked", "none of the sponsorship words occur")
                if not present else
                ("withdrawn", f"posting does contain {present}"))
    q = evidence.norm(claim["quote"])
    if not q or q not in evidence.posting_text(p):
        return "withdrawn", "quote not found in the posting"
    if not any(w in q.lower() for w in SPONSOR_WORDS):
        # JS5 (review finding 4): a citizenship / clearance requirement
        # means no sponsorship, so it supports a "does_not_offer" claim.
        if claim["value"] == "does_not_offer" and any(
                w in q.lower() for w in CITIZENSHIP_WORDS):
            return ("checked", "quote found; it states a citizenship or "
                    "clearance requirement, which means no sponsorship")
        return "withdrawn", "quote has no sponsorship word"
    return "checked", "quote found and contains a sponsorship word"


def c5(claim, p):
    nums_in_posting = numbers(p["text"])
    if claim["value"] == "not_stated":
        money = [m for m in re.findall(r"\$\s?\d[\d,]*(?:\.\d+)?\s?[kK]?",
                                       p["text"])]
        return (("checked", "no $ amount anywhere in the posting")
                if not money else
                ("withdrawn", f"posting contains $ amounts {money[:4]}"))
    q = evidence.norm(claim["quote"])
    if not q or q not in evidence.posting_text(p):
        return "withdrawn", "quote not found in the posting"
    val = claim["value"] if isinstance(claim["value"], dict) else {}
    want = [val.get("min"), val.get("max")]
    missing = [x for x in want if x is None
               or float(x) not in nums_in_posting]
    if missing:
        return "withdrawn", f"numbers {missing} are not in the posting"
    return "checked", f"min and max {want} both appear in the posting"


# ---------------- C6: the summary's numbers ----------------

SUMMARY_LINE = re.compile(r"^- `(?P<board>[a-z]+/[a-z0-9-]+)`: (?P<live>\d+) "
                          r"live today, (?P<new>\d+) new, (?P<gone>\d+) absent "
                          r"from today's listing", re.M)


def c6(summary_md, day1_ids, today_ids):
    """Recompute every board line from the two days' raw files (not from
    memory) and compare."""
    out = []
    for m in SUMMARY_LINE.finditer(summary_md):
        b = m.group("board")
        t, d1 = today_ids.get(b, set()), day1_ids.get(b, set())
        truth = {"live": len(t), "new": len(t - d1), "gone": len(d1 - t)}
        for f in ("live", "new", "gone"):
            said = int(m.group(f))
            out.append({"key": b, "field": f"summary.{f}", "value": said,
                        "quote": m.group(0), "generated_by": "report writer",
                        "check": "C6", "looked_up": "raw JSON of both days",
                        "verdict": "checked" if said == truth[f] else
                        "withdrawn",
                        "detail": f"summary says {said}, raw recount "
                                  f"{truth[f]}"})
    return out


# ---------------- the run ----------------

def write_summary(diff, notes, claims, run):
    a = [n for v in notes["notes"].values() for n in v.get("A", [])
         if n["run"] == run]
    b = [n for v in notes["notes"].values() for n in v.get("B", [])
         if n["run"] == run]
    L = ["# Job-search summary (generated by the agent, before checks)", "",
         f"Day 2: `{diff['run']}` (LIVE, observed {diff['observed_at']}), "
         f"compared with memory v{diff['base_version']} (day 1, SEEDED "
         "replay of 2026-11-24).", ""]
    for bk, d in sorted(diff["boards"].items()):
        L.append(f"- `{bk}`: {d['live_after']} live today, {len(d['new'])} "
                 f"new, {len(d['gone'])} absent from today's listing")
    L += ["", f"Worker A kept {sum(n['verdict'] == 'keep' for n in a)} of "
          f"{len(a)} new postings. Worker B judged {len(b)} and said yes to "
          f"{sum(n['verdict'] == 'yes' for n in b)}.", "", "## Shortlist", ""]
    for c in claims:
        L.append(f"- `{c['key']}` **{c['field']}**: {c['value']!r} "
                 f"(quote: {workers_md(c['quote'])})")
    return "\n".join(L) + "\n"


def workers_md(s):
    from agent.memory import md_quote
    return md_quote(s) if s else "none"


def run(diff_name, *, live_gets=True, out=print, get=None):
    """With live_gets=False (a re-check), outputs go to out/recheck/ so the
    committed day-2 results (with their C1b lookups) are not overwritten."""
    policy = Policy(ROOT)
    od = "out" if live_gets else "out/recheck"
    diff, posts, new = workers.load_day(diff_name)
    v1 = json.loads((ROOT / "memory/versions" /
                     f"v{diff['base_version']}.json").read_text())
    day1_run = next(iter(v1["boards"].values()))["last_run"]
    today_ids, day1_ids = raw_ids(diff["run"]), raw_ids(day1_run)
    status = {b: d["status"] for b, d in diff["boards"].items()}
    notes = js4.notes_store().read()
    cl = json.loads((ROOT / "out/claims/_claims.json").read_text())
    claims = [dict(c, generated_by="Claude (S6, claims-v1.md)")
              for c in cl["claims"]]
    raw_by_key = {}
    for f in (ROOT / diff["run"] / "raw").glob("lever-*.body.gz"):
        board = f.name.split("-")[1]
        for j in json.loads(gzip.decompress(f.read_bytes())):
            raw_by_key[f"lever/{board}/{j['id']}"] = j
    # JS5: Ashby jobs carry a structured workplaceType (Remote/Hybrid/OnSite)
    for f in (ROOT / diff["run"] / "raw").glob("ashby-*http200.body.gz"):
        board = f.name.split("-")[1]
        for j in json.loads(gzip.decompress(f.read_bytes())).get("jobs", []):
            raw_by_key[f"ashby/{board}/{j['id']}"] = j

    gone_sig = {}
    for bk, d in diff["boards"].items():
        for k in d["gone"]:
            p = v1["postings"][k]
            gone_sig.setdefault(bk, set())
    # titles/locations of gone postings come from the day-1 corpus
    day1_posts = {p["key"]: p for p in corpus.load(ROOT / day1_run)}
    for bk, d in diff["boards"].items():
        gone_sig[bk] = {(day1_posts[k]["title"].strip().lower(),
                         tuple(sorted(day1_posts[k]["locations"])))
                        for k in d["gone"]}

    results = []
    # Claude's claims: C3, C4, C5
    for c in claims:
        p = posts[c["key"]]
        if c["status"] != "ok":
            results.append(v(c, "-", "-", "withdrawn", "INVALID claim"))
            continue
        if c["field"] in ("location", "remote"):
            verdict, why = c3(c, p, raw_by_key.get(c["key"]))
            results.append(v(c, "C3", "ATS structured location fields",
                             verdict, why))
        elif c["field"] == "sponsorship":
            results.append(v(c, "C4", "posting text", *c4(c, p)))
        elif c["field"] == "pay":
            results.append(v(c, "C5", "posting text, numbers", *c5(c, p)))
    # memory's claims about each shortlisted posting: live (C1a), new (C2)
    for k in cl["shortlist"]:
        base = {"key": k, "quote": "", "generated_by": "memory v2"}
        results.append(v(dict(base, field="live", value=True), "C1a",
                         "today's raw listing", *c1a(k, today_ids, status)))
        results.append(v(dict(base, field="new", value=True), "C2",
                         "day-1 raw listing", *c2(k, day1_ids, gone_sig,
                                                  posts)))
    # fresh is not true: memory v1's "live" for every day-1 posting
    fresh = {"checked": 0, "withdrawn": []}
    for k, p in sorted(v1["postings"].items()):
        verdict, _ = c1a(k, today_ids, status)
        if verdict == "checked":
            fresh["checked"] += 1
        else:
            fresh["withdrawn"].append(k)
    # C2 on every new posting (memory's "new" vs the raw day-1 listing)
    c2_all = {"checked": 0, "withdrawn": [], "possible_repost": []}
    for k in new:
        verdict, why = c2(k, day1_ids, gone_sig, posts)
        if verdict == "withdrawn":
            c2_all["withdrawn"].append(k)
        else:
            c2_all["checked"] += 1
            if "REPOST" in why:
                c2_all["possible_repost"].append(
                    {"key": k, "title": posts[k]["title"],
                     "locations": posts[k]["locations"]})
    # C1b: direct per-posting GETs (Greenhouse/Lever), budget 10
    c1b = []
    if live_gets:
        c1b = liveness(policy, cl["shortlist"], fresh["withdrawn"],
                       today_ids, get=get)
        for r in c1b:
            if r["key"] in cl["shortlist"]:
                results.append(v({"key": r["key"], "field": "live",
                                  "value": True, "quote": "",
                                  "generated_by": "memory v2"}, "C1b",
                                 r["url"], r["verdict"], r["detail"]))
    summary = write_summary(diff, notes, claims, diff["run"])
    policy.write_bytes(f"{od}/summary.md", summary.encode())
    results += c6(summary, day1_ids, today_ids)
    report = {"diff": diff_name, "results": results,
              "fresh_is_not_true": {"memory_version": diff["base_version"],
                                    "live_in_memory": len(v1["postings"]),
                                    "still_in_listing": fresh["checked"],
                                    "absent_today": len(fresh["withdrawn"]),
                                    "absent_keys": fresh["withdrawn"]},
              "c2_all_new": c2_all, "c1b": c1b}
    policy.write_bytes(f"{od}/checks.json", (json.dumps(
        report, indent=1, ensure_ascii=False) + "\n").encode())
    policy.write_bytes(f"{od}/summary-checked.md", render(report, summary)
                       .encode())
    out(render(report, summary))
    return report


def liveness(policy, shortlist, gone, today_ids, get=None, budget=None):
    """C1b. Shortlisted postings first, then 2 still-live controls, then
    gone postings drawn with the committed seed; Greenhouse/Lever only."""
    budget = budget or json.loads((ROOT / "config/budgets-js4.json")
                                  .read_text())["liveness_gets"]
    get = get or net.make_get(policy)
    seed = int((ROOT / "config/seed-js4.txt").read_text().split()[0])
    rng = random.Random(seed)
    ok_ats = ("greenhouse/", "lever/")
    live_pool = sorted(f"{b}/{i}" for b, ids in today_ids.items()
                       if b.startswith(ok_ats) for i in ids)
    gone_pool = sorted(k for k in gone if k.startswith(ok_ats))
    picks = [k for k in shortlist if k.startswith(ok_ats)]
    picks += [k for k in rng.sample(live_pool, 2) if k not in picks]
    picks += rng.sample(gone_pool, min(budget - len(picks), len(gone_pool)))
    out = []
    for k in picks[:budget]:
        ats, board, pid = k.split("/")
        url = (f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{pid}"
               if ats == "greenhouse" else
               f"https://api.lever.co/v0/postings/{board}/{pid}")
        try:
            r = get(url, 20)
            status, body = r.status, r.body
        except net.Timeout as e:
            status, body = None, str(e).encode()
        sha = hashlib.sha256(body).hexdigest()
        name = k.replace("/", "__")
        policy.write_bytes(f"out/liveness/{name}.body.gz",
                           gzip.compress(body, mtime=0))
        in_listing = pid in today_ids.get(f"{ats}/{board}", set())
        same_id = False
        if status == 200:
            try:
                same_id = str(json.loads(body).get("id")) == pid
            except (ValueError, AttributeError):
                pass
        direct = ("live" if status == 200 and same_id else
                  "gone" if status == 404 else "unknown")
        listing = "live" if in_listing else "gone"
        verdict = ("checked" if direct == listing else
                   "unchecked: sources disagree" if direct == "unknown"
                   else "withdrawn")
        out.append({"key": k, "url": url, "http_status": status,
                    "sha256": sha, "saved": f"out/liveness/{name}.body.gz",
                    "direct": direct, "listing": listing, "verdict": verdict,
                    "detail": f"listing says {listing}, direct GET {status} "
                              f"-> {direct}"})
    policy.write_bytes("out/liveness/_index.json",
                       (json.dumps(out, indent=1) + "\n").encode())
    return out


def render(report, summary):
    from agent.memory import md_quote
    L = [summary, "---", "", "# Checked (PLAN v1 §4b)", "",
         "| claim | field | value | generated by | check | verdict | detail |",
         "|---|---|---|---|---|---|---|"]
    for r in report["results"]:
        L.append(f"| `{r['key']}` | {r['field']} | "
                 f"{md_quote(json.dumps(r['value'], ensure_ascii=False))} | "
                 f"{r['generated_by']} | {r['check']} | **{r['verdict']}** | "
                 f"{md_quote(r['detail'], 300)} |")
    w = [r for r in report["results"] if r["verdict"] == "withdrawn"]
    u = [r for r in report["results"] if r["verdict"].startswith("unchecked")]
    L += ["", f"**{len(report['results'])} claims: "
          f"{len(report['results']) - len(w) - len(u)} checked, {len(w)} "
          f"withdrawn, {len(u)} unchecked.** "
          + ("This summary is NOT fully checked." if w or u else
             "Every claim was checked."), ""]
    f = report["fresh_is_not_true"]
    L += ["## Fresh is not true", "",
          f"Memory v{f['memory_version']} listed {f['live_in_memory']} "
          f"postings as live. C1a against today's raw listings: "
          f"{f['still_in_listing']} still listed, **{f['absent_today']} "
          "absent**. Memory's 'live' was not true for those.", ""]
    c = report["c2_all_new"]
    L += [f"C2 on all new postings: {c['checked']} confirmed absent from day "
          f"1, {len(c['withdrawn'])} withdrawn, {len(c['possible_repost'])} "
          "possible reposts.", ""]
    if report["c1b"]:
        L += ["## C1b direct lookups", "", "| posting | HTTP | direct | "
              "listing | verdict |", "|---|---|---|---|---|"]
        L += [f"| `{r['key']}` | {r['http_status']} | {r['direct']} | "
              f"{r['listing']} | {r['verdict']} |" for r in report["c1b"]]
    return "\n".join(L) + "\n"


def planted(diff_name, out=print):
    """SEEDED planted errors: copies of the real summary and one real claim,
    each with one fact changed, run through the same checks."""
    policy = Policy(ROOT)
    diff, posts, _ = workers.load_day(diff_name)
    v1 = json.loads((ROOT / "memory/versions" /
                     f"v{diff['base_version']}.json").read_text())
    day1_run = next(iter(v1["boards"].values()))["last_run"]
    today_ids, day1_ids = raw_ids(diff["run"]), raw_ids(day1_run)
    real = (ROOT / "out/summary.md").read_text()
    m = SUMMARY_LINE.search(real)
    line = m.group(0)
    bad_line = line.replace(f"{m.group('new')} new", "99 new")
    fake = ("<!-- SEEDED PLANTED ERROR: copy of out/summary.md with one "
            f"number changed ({m.group('new')} -> 99 new) -->\n"
            + real.replace(line, bad_line))
    policy.write_bytes("out/planted/summary-planted.md", fake.encode())
    res = [r for r in c6(fake, day1_ids, today_ids) if r["verdict"] !=
           "checked"]
    cl = json.loads((ROOT / "out/claims/_claims.json").read_text())
    pay = next(c for c in cl["claims"] if c["field"] == "pay")
    p = posts[pay["key"]]
    fake_pay = dict(pay, value={"min": 42000, "max": 99000,
                                "currency": "USD", "period": "year"},
                    quote="$42,000 - $99,000")
    res.append(v(dict(fake_pay, generated_by="SEEDED planted"), "C5",
                 "posting text, numbers", *c5(fake_pay, p)))
    loc = next(c for c in cl["claims"] if c["field"] == "location")
    fake_loc = dict(loc, value="Austin, Texas")
    res.append(v(dict(fake_loc, generated_by="SEEDED planted"), "C3",
                 "ATS structured location fields", *c3(fake_loc, p, None)))
    policy.write_bytes("out/planted/planted-results.json", (json.dumps(
        res, indent=1, ensure_ascii=False) + "\n").encode())
    for r in res:
        out(f"PLANTED {r['check']} {r['field']}: {r['verdict']} — "
            f"{r['detail']}")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--diff", required=True)
    ap.add_argument("--no-gets", action="store_true")
    ap.add_argument("--planted", action="store_true")
    a = ap.parse_args(argv)
    if a.planted:
        planted(a.diff)
    else:
        run(a.diff, live_gets=not a.no_gets)
    return 0


if __name__ == "__main__":
    sys.exit(main())
