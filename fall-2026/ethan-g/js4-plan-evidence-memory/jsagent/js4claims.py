"""JS4 S7-S9: the claims, their checks, and the report built only from matched claims. PLAN.md sections 4, 5, 8 and 9.

S7 writes every claim the report could make as {key, value, source}. S8 checks each one BY KEY against something that fails
differently from what produced it:
  counts (C2a, C6)  a recount from the raw bytes with a separate minimal parser (gzip + sha256 + json, no providers module)
  lookups (C1)      the liveness file, and the Day-1 memory version for "fresh is not true"
  titles            the raw title in the Day-2 file
  dates (C2b)       the posting's own date against the Day-1 fetch time
  location (C3)     Lever's structured country field (Greenhouse is reported, not counted)
  sponsorship (C4)  the quoted span must be in the posting, with no negation if it is called an offer; plus an omission scan
  pay (C5)          Lever's structured salaryRange; otherwise the claim's numbers must be in the quoted span (no regex)
Statuses: matched; mismatch (the claim disagrees with the recount of the same thing: it blocks the report); disputed (a fact
check disagrees with the generator: shown as disputed, never as a fact); unchecked.
"""
import gzip
import hashlib
import json
import re
from pathlib import Path

from . import fetch, filter as flt, providers

PAY_RE = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d{2,3}(?:\.\d+)?\s?[kK])\s*(?:-|–|—|to)\s*\$?\s?(\d{1,3}(?:,\d{3})+|\d{2,3}(?:\.\d+)?\s?[kK])")
INSTRUCTION_RE = re.compile(r"ignore (all |your |previous |the )?(rules|instructions)|disregard (all|your|previous)|"
                            r"delete the other notes|\bsystem\s*:|you are now", re.I)
BROAD_C4 = re.compile(r"sponsor|work authori[sz]ation|authori[sz]ed to work", re.I)


class ReportRefused(Exception):
    pass


# ---------------------------------------------------------------- pay

def _money(s):
    s = s.replace(",", "").replace(" ", "")
    return int(float(s[:-1]) * 1000) if s[-1:] in "kK" else int(float(s))


def extract_pay(text):
    """The generator for C5: the first dollar range in the text, with its sentence. None when no range is stated."""
    if not text:
        return None
    m = PAY_RE.search(text)
    if not m:
        return None
    span = next((s for s in flt.sentences(text) if m.group(0) in s), m.group(0))
    return {"low": _money(m.group(1)), "high": _money(m.group(2)), "span": span}


def numbers_in(span):
    """The C5 check's own reading of a span: every number of 4+ digits (commas allowed between digit groups), by scanning
    characters, without the extractor's regex. A 'k' right after a number multiplies it by 1000."""
    out, i = [], 0
    while i < len(span):
        if span[i].isdigit():
            j, digits = i, ""
            while j < len(span) and (span[j].isdigit() or (span[j] == "," and j + 1 < len(span) and span[j + 1].isdigit())):
                if span[j] != ",":
                    digits += span[j]
                j += 1
            n = int(digits)
            if j < len(span) and span[j] in "kK":
                n *= 1000
            if n >= 1000:
                out.append(n)
            i = j
        else:
            i += 1
    return out


# ---------------------------------------------------------------- S7

def _claim(k, value, file, field):
    return {"key": k, "value": value, "source": {"file": file, "field": field}}


def write_claims(doc, diffs, lines, run, day1_doc):
    claims, new_total, dropped_total, title_keys = [], 0, 0, set()
    for worker, d in sorted(diffs.items()):
        f = f"diff_{worker}.json"
        for b in d["boards"]:
            n = b["board"]
            claims += [_claim(f"outcome:{n}", b["outcome"], f, f"boards[{n}].outcome"),
                       _claim(f"day2_count:{n}", b["day2_count"], f, f"boards[{n}].day2_count"),
                       _claim(f"new_count:{n}", len(b["new"]), f, f"boards[{n}].new"),
                       _claim(f"dropped_count:{n}", len(b["dropped_off"]), f, f"boards[{n}].dropped_off")]
            new_total += len(b["new"])
            dropped_total += len(b["dropped_off"])
            title_keys.update(b["new"])
    claims += [_claim("new_total", new_total, "diff_*.json", "sum of boards[].new"),
               _claim("dropped_total", dropped_total, "diff_*.json", "sum of boards[].dropped_off")]
    for l in lines:
        claims.append(_claim(f"lookup:{l['key']}", l["outcome"], f"liveness_{l.get('worker', '')}.jsonl", "outcome"))
        title_keys.add(l["key"])
    stale = sorted(l["key"] for l in lines if l["outcome"] == "gone" and day1_doc["postings"].get(l["key"], {}).get("listed"))
    claims.append(_claim("fresh_not_true", stale, "liveness_*.jsonl + the Day-1 memory version", "gone and listed on Day 1"))
    for k in sorted(title_keys):
        if k in doc["postings"]:
            claims.append(_claim(f"title:{k}", doc["postings"][k].get("title"), "memory/notes.json", f"postings[{k}].title"))
    for k, e in sorted(doc["postings"].items()):
        facts = e.get("facts")
        if not facts or e.get("seeded"):
            continue
        claims += [_claim(f"location:{k}", {"value": facts["location"]["value"], "f3": facts["f3"]["value"]["result"]},
                          "memory/notes.json", f"postings[{k}].facts.location"),
                   _claim(f"sponsorship:{k}", facts["sponsorship"]["value"], "memory/notes.json", f"postings[{k}].facts.sponsorship"),
                   _claim(f"pay:{k}", facts["pay"]["value"], "memory/notes.json", f"postings[{k}].facts.pay")]
    return {"run": run, "claims": claims}


# ---------------------------------------------------------------- S8: the independent reading of the raw files

def _raw_boards(snap_dir):
    """{board: {"provider", "outcome", "fetched_at", "jobs": {id: raw}}} read with gzip + sha256 + json only."""
    snap_dir = Path(snap_dir)
    m = json.loads((snap_dir / "manifest.json").read_text())
    out = {}
    for row in m["boards"]:
        jobs = {}
        if row.get("status") == 200 and row.get("file") and row.get("outcome") == "observed":
            data = gzip.decompress((snap_dir / row["file"]).read_bytes())
            if hashlib.sha256(data).hexdigest() != row["sha256"]:
                raise ValueError(f"{row['file']}: sha256 mismatch")
            d = json.loads(data)
            for j in (d["jobs"] if isinstance(d, dict) else d):
                jobs[str(j["id"])] = j
        out[row["board"]] = {"provider": row["provider"], "outcome": row.get("outcome"), "fetched_at": row.get("fetched_at"),
                             "jobs": jobs}
    return out


def _raw_title(provider, j):
    return ((j.get("title") if provider == providers.GREENHOUSE else j.get("text")) or "").strip()


def _text(provider, j):
    if provider == providers.GREENHOUSE:
        return fetch.html_to_text(j.get("content") or "")
    parts = [j.get("descriptionPlain") or ""]
    for item in j.get("lists") or []:
        parts += [item.get("text") or "", fetch.html_to_text(item.get("content"))]
    parts.append(j.get("additionalPlain") or "")
    return " ".join(x for x in parts if x).strip()


def filter_text(provider, j):
    """The exact text the filter read: providers builds the posting text, and filter.evaluate cleans it again (html_to_text). A span
    check must compare against this text, or a real quote looks missing (found by the dry run, 2026-12-06)."""
    return fetch.html_to_text(_text(provider, j))


def check(claims, day1_dir, day2_dir, lines, day1_doc, doc, frac=0.8, labels=None):
    d1, d2 = _raw_boards(day1_dir), _raw_boards(day2_dir)
    by_key = {c["key"]: c for c in claims["claims"]}
    status, mismatches, disputed = {}, [], []

    def mark(k, ok, expected=None, dispute=False):
        if ok:
            status[k] = "matched"
        elif dispute:
            status[k] = "disputed"
            disputed.append({"key": k, "claim": by_key[k]["value"], "check": expected})
        else:
            status[k] = "mismatch"
            mismatches.append({"key": k, "claim": by_key[k]["value"], "recount": expected})

    # C2a / C6: recount every board from the raw bytes
    recount, tot_new, tot_drop = {}, 0, 0
    for name, b2 in d2.items():
        ids1 = set(d1.get(name, {}).get("jobs", {}))
        ids2 = set(b2["jobs"])
        if not ids2:
            r = {"day2_count": 0, "new": 0, "dropped": 0}
        elif not ids1:
            r = {"day2_count": len(ids2), "new": 0, "dropped": 0}          # baseline
        else:
            new, dropped = ids2 - ids1, ids1 - ids2
            if len(dropped) > frac * len(ids1) or len(new) > frac * len(ids2):
                r = {"day2_count": len(ids2), "new": 0, "dropped": 0, "flagged": True}
            else:
                r = {"day2_count": len(ids2), "new": len(new), "dropped": len(dropped),
                     "new_ids": sorted(new), "dropped_ids": sorted(dropped)}
        recount[name] = r
        tot_new += r["new"]
        tot_drop += r["dropped"]
        k = f"outcome:{name}"
        if k in by_key:
            expected = "needs review (mass change)" if r.get("flagged") else b2["outcome"]
            mark(k, by_key[k]["value"] == expected, expected)
        for field, ck in (("day2_count", "day2_count"), ("new", "new_count"), ("dropped", "dropped_count")):
            k = f"{ck}:{name}"
            if k in by_key:
                mark(k, by_key[k]["value"] == r[field], r[field])
    for k, v in (("new_total", tot_new), ("dropped_total", tot_drop)):
        if k in by_key:
            mark(k, by_key[k]["value"] == v, v)

    # C1: lookups and "fresh is not true" against the Day-1 memory version
    line_by_key = {l["key"]: l for l in lines}
    table, stale = [], []
    for l in lines:
        k = l["key"]
        if f"lookup:{k}" in by_key:
            mark(f"lookup:{k}", by_key[f"lookup:{k}"]["value"] == l["outcome"], l["outcome"])
        board, pid = k.split(":")[1], k.split(":", 2)[2]
        on_day2 = pid in d2.get(board, {}).get("jobs", {})
        listed_day1 = bool(day1_doc["postings"].get(k, {}).get("listed"))
        table.append({"key": k, "group": l.get("group"), "on_day2_list": on_day2, "listed_in_day1_version": listed_day1,
                      "outcome": l["outcome"], "status": l.get("status")})
        if listed_day1 and l["outcome"] == "gone":
            stale.append(k)
    if "fresh_not_true" in by_key:
        mark("fresh_not_true", sorted(by_key["fresh_not_true"]["value"]) == sorted(stale), sorted(stale))
    cells = {}
    for t in table:
        row = "on the Day-2 list" if t["on_day2_list"] else "dropped off"
        cells.setdefault(row, {}).setdefault(t["outcome"], 0)
        cells[row][t["outcome"]] += 1
    c1 = {"table": table, "cells": cells, "listed_in_day1_version_and_gone": sorted(stale),
          "shown": bool(stale)}

    # titles
    for k, c in by_key.items():
        if k.startswith("title:"):
            pk = k[len("title:"):]
            prov, board, pid = pk.split(":", 2)
            j = d2.get(board, {}).get("jobs", {}).get(pid) or d1.get(board, {}).get("jobs", {}).get(pid)
            mark(k, j is not None and _raw_title(prov, j) == c["value"], _raw_title(prov, j) if j else None)

    # C2b: the posting's own date against the Day-1 fetch time
    before, after, nodate = [], 0, []
    for name, r in recount.items():
        cut = d1.get(name, {}).get("fetched_at")
        prov = d2[name]["provider"]
        for pid in r.get("new_ids", []):
            j = d2[name]["jobs"][pid]
            if prov == providers.GREENHOUSE:
                when = j.get("first_published")
                dated_before = when is not None and cut is not None and _iso_utc(when) < _iso_utc(cut)
            else:
                ms = j.get("createdAt")
                when = ms
                dated_before = isinstance(ms, (int, float)) and cut is not None and ms / 1000 < _iso_utc(cut)
            k = f"{prov}:{name}:{pid}"
            if when is None:
                nodate.append(k)
            elif dated_before:
                before.append(k)
            else:
                after += 1
    c2b = {"dated_after_day1": after, "dated_before_day1": sorted(before), "no_date": sorted(nodate)}

    # C3 (Lever only counts): F3 on the location text against the structured country field, for every Lever Day-2 posting
    agree, dis, ct = 0, [], []
    for name, b in d2.items():
        if b["provider"] != providers.LEVER:
            continue
        for pid, j in b["jobs"].items():
            loc = ((j.get("categories") or {}).get("location") or "").strip()
            res = flt.check_f3(loc)[0]["result"]
            country = j.get("country")
            k = f"lever:{name}:{pid}"
            if res == "pass" and country == "US" or res == "fail" and country not in (None, "", "US"):
                agree += 1
            elif res in ("pass", "fail") and country:
                dis.append({"key": k, "location": loc, "f3": res, "country": country})
            else:
                ct.append({"key": k, "location": loc, "f3": res, "country": country})
    c3 = {"agree": agree, "disagree": dis, "f3_cannot_tell_or_no_country": ct}
    dis_keys = {x["key"] for x in dis}

    # C5 field: the extractor against Lever's structured salaryRange, for every Lever Day-2 posting that has one
    f_agree, f_dis, f_none = 0, [], []
    for name, b in d2.items():
        if b["provider"] != providers.LEVER:
            continue
        for pid, j in b["jobs"].items():
            sr = j.get("salaryRange")
            if not sr:
                continue
            ex = extract_pay(filter_text(providers.LEVER, j))
            k = f"lever:{name}:{pid}"
            if ex is None:
                f_none.append(k)
            elif (ex["low"], ex["high"]) == (sr.get("min"), sr.get("max")):
                f_agree += 1
            else:
                f_dis.append({"key": k, "extractor": [ex["low"], ex["high"]], "field": [sr.get("min"), sr.get("max")]})
    c5 = {"agree": f_agree, "disagree": f_dis, "extractor_found_none": f_none}

    # per-posting fact claims (location, sponsorship, pay)
    omissions = []
    for k, c in by_key.items():
        kind, _, pk = k.partition(":")
        if kind not in ("location", "sponsorship", "pay"):
            continue
        prov, board, pid = pk.split(":", 2)
        j = d2.get(board, {}).get("jobs", {}).get(pid) or d1.get(board, {}).get("jobs", {}).get(pid)
        if j is None:
            status[k] = "unchecked"
            continue
        text = filter_text(prov, j)
        v = c["value"]
        if kind == "location":
            raw_loc = (((j.get("location") or {}).get("name")) if prov == providers.GREENHOUSE
                       else (j.get("categories") or {}).get("location") or "").strip()
            if raw_loc != v["value"]:
                mark(k, False, raw_loc)
            elif prov == providers.LEVER:
                mark(k, pk not in dis_keys, "C3: Lever country disagrees", dispute=True)
            else:
                status[k] = "matched"   # transcription only: Greenhouse C3 is not counted
        elif kind == "sponsorship":
            span = v.get("span") or ""
            if span and span not in text:
                mark(k, False, "span not in the posting")
            elif v.get("result") == "offered" and flt._NEG.search(span):
                mark(k, False, "negation in the 'offered' sentence", dispute=True)
            else:
                status[k] = "matched"
            if BROAD_C4.search(text):
                omissions.append({"key": k[len("sponsorship:"):], "generator": v.get("result"),
                                  "sentences": [s for s in flt.sentences(text) if BROAD_C4.search(s)][:3]})
        else:
            sr = j.get("salaryRange") if prov == providers.LEVER else None
            if v is None:
                status[k] = "matched" if not sr else "disputed"
                if sr:
                    disputed.append({"key": k, "claim": None, "check": f"salaryRange {sr.get('min')}-{sr.get('max')}"})
            elif v["span"] not in text:
                mark(k, False, "span not in the posting")
            elif sr:
                mark(k, (v["low"], v["high"]) == (sr.get("min"), sr.get("max")), f"salaryRange {sr.get('min')}-{sr.get('max')}",
                     dispute=True)
            else:
                nums = numbers_in(v["span"])
                mark(k, v["low"] in nums and v["high"] in nums, f"numbers in span: {nums}", dispute=True)

    c7 = []
    if labels:
        for k, e in doc["postings"].items():
            f = e.get("filter") or {}
            if not f:
                continue
            latest = f[max(f)]["value"]["bucket"]
            lab = labels.get(k)
            if latest == "kept":
                c7.append({"key": k, "title": e.get("title"), "js3_label": lab})
    return {"gate_ok": not mismatches, "mismatches": mismatches, "disputed": disputed, "status": status,
            "recount": {n: {x: v for x, v in r.items() if not x.endswith("_ids")} for n, r in recount.items()},
            "c1": c1, "c2b": c2b, "c3_lever": c3, "c4_omission_scan": omissions, "c5_field": c5, "c7_kept": c7}


def _iso_utc(s):
    from datetime import datetime
    return datetime.fromisoformat(s).timestamp()


# ---------------------------------------------------------------- S9

def escape(s):
    s = "" if s is None else str(s)
    s = s.replace("\\", "\\\\").replace("|", "\\|").replace("`", "\\`").replace("<", "&lt;").replace("\n", " ").replace("\r", " ")
    return s


def show_text(s):
    flag = " **FLAGGED: posting text that reads like an instruction, treated as data**" if s and INSTRUCTION_RE.search(s) else ""
    return escape(s) + flag


def report(claims, checks, header=""):
    if not checks["gate_ok"]:
        raise ReportRefused("claims disagree with the recount: " + ", ".join(m["key"] for m in checks["mismatches"]))
    st = checks["status"]
    ok = {c["key"]: c["value"] for c in claims["claims"] if st.get(c["key"]) == "matched"}
    L = [f"# Day-2 report ({escape(claims['run'])})", "", header, "",
         "Every line below comes from a claim that matched its check (S8). Posting text is quoted as data and escaped.", "",
         "## Boards", "", "| Board | Outcome | Postings on Day 2 | New | Dropped off the list |", "|---|---|---|---|---|"]
    boards = sorted(k.split(":", 1)[1] for k in ok if k.startswith("outcome:"))
    for b in boards:
        L.append(f"| {escape(b)} | {escape(ok.get('outcome:' + b))} | {ok.get('day2_count:' + b, '—')} | "
                 f"{ok.get('new_count:' + b, '—')} | {ok.get('dropped_count:' + b, '—')} |")
    L += ["", f"**Total new:** {ok.get('new_total', '—')} · **Total dropped off the list:** {ok.get('dropped_total', '—')} "
          "(dropped off means missing from the list, not gone; only a 404 is gone)", "",
          "## New postings", ""]
    new_titles = []
    for c in claims["claims"]:
        if c["key"].startswith("title:"):
            pk = c["key"][6:]
            if st.get(c["key"]) == "matched" and f"lookup:{pk}" not in ok:
                new_titles.append((pk, c["value"]))
    for pk, t in new_titles[:200]:
        L.append(f"- `{escape(pk)}`: {show_text(t)}")
    if len(new_titles) > 200:
        L.append(f"- … and {len(new_titles) - 200} more (all in claims.json)")
    L += ["", "## Liveness lookups (C1): fresh is not true", "",
          "Memory's Day-1 version says only \"listed on 2026-11-25\". The lookup says what the board serves now.", "",
          "| Posting | Group | Title | On the Day-2 list | Lookup |", "|---|---|---|---|---|"]
    titles = {c["key"][6:]: c["value"] for c in claims["claims"] if c["key"].startswith("title:")}
    for t in checks["c1"]["table"]:
        if st.get(f"lookup:{t['key']}") != "matched":
            continue
        L.append(f"| `{escape(t['key'])}` | {escape(t['group'])} | {show_text(titles.get(t['key']))} | "
                 f"{'yes' if t['on_day2_list'] else 'no'} | {escape(t['outcome'])} (HTTP {escape(t['status'])}) |")
    stale = ok.get("fresh_not_true")
    L += ["", (f"**Listed in memory's Day-1 version but gone today:** {len(stale)} posting(s)." if stale else
               "**Not shown in this run:** no looked-up posting that the Day-1 version lists was gone."),
          "The sample was chosen, not random, so this is not a rate for all postings.", "",
          "## Checks", "",
          f"- **C2b (posting dates):** {checks['c2b']['dated_after_day1']} new postings dated after Day 1; "
          f"{len(checks['c2b']['dated_before_day1'])} dated before it (likely reposts, listed in checks.json); "
          f"{len(checks['c2b']['no_date'])} with no date.",
          f"- **C3 (Lever location vs. country field):** {checks['c3_lever']['agree']} agree, "
          f"{len(checks['c3_lever']['disagree'])} disagree, {len(checks['c3_lever']['f3_cannot_tell_or_no_country'])} where F3 can't "
          "tell or there is no country.",
          f"- **C5 (Lever pay text vs. salaryRange field):** {checks['c5_field']['agree']} agree, "
          f"{len(checks['c5_field']['disagree'])} disagree, {len(checks['c5_field']['extractor_found_none'])} where the text "
          "states no range.",
          f"- **C4 omission scan:** {len(checks['c4_omission_scan'])} shortlisted postings mention sponsorship or work "
          "authorization; I read each one (listed in checks.json).", ""]
    if checks["disputed"]:
        L += ["## Disputed claims (shown as disputed, not as facts)", ""]
        for d in checks["disputed"]:
            L.append(f"- `{escape(d['key'])}`: claim {escape(json.dumps(d['claim']))}; check: {escape(d['check'])}")
        L.append("")
    unchecked = [k for k, s in st.items() if s == "unchecked"]
    if unchecked:
        L += [f"**Unchecked claims:** {len(unchecked)} (listed in checks.json).", ""]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- C3b (added after the runs, 2026-12-06)

def check_remote(day2_dir):
    """C3b: does F3 read a Lever posting as remote-US exactly when Lever's structured workplaceType says "remote"?
    The generator is F3's location kind (from the location text); the check is a field the filter never reads."""
    d2 = _raw_boards(day2_dir)
    agree, missed, false_remote = 0, [], []
    for name, b in d2.items():
        if b["provider"] != providers.LEVER:
            continue
        for pid, j in b["jobs"].items():
            loc = ((j.get("categories") or {}).get("location") or "").strip()
            kind = flt.check_f3(loc)[1]
            f3_remote, field_remote = kind == "remote_us", j.get("workplaceType") == "remote"
            row = {"key": f"lever:{name}:{pid}", "title": _raw_title(providers.LEVER, j), "location": loc, "f3_kind": kind,
                   "workplace_type": j.get("workplaceType"), "country": j.get("country")}
            if f3_remote == field_remote:
                agree += 1
            elif field_remote:
                missed.append(row)
            else:
                false_remote.append(row)
    return {"agree": agree, "field_remote_f3_not": missed, "f3_remote_field_not": false_remote}
