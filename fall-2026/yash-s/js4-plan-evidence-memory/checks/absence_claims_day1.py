"""Audit of Day 1's "not stated" claims, the ones S12 does not check (they have no evidence items).

    python3 checks/absence_claims_day1.py > checks/absence-claims-day1.txt

Imports none of the agent's code (not claims.py). For each absence claim in
runs/day1-2026-12-05/<worker>/claims.json, it finds the posting in that run's committed raw
listing and searches again with WIDER rules than S7 used:
  pay          any currency amount in the posting text, and any other compensation field
  remote       "remote" anywhere in the location fields, title or text
  sponsorship  visa, sponsor*, immigration, H-1B, green card, work permit, right to work,
               authorized/eligible to work, citizen*, permanent resident, U.S. person, export control,
               ITAR, security clearance
A hit does not mean S7 was wrong. It means a person must read that context. No hit means the
absence also holds under the wider rule; it is still not a proof of absence.
Reads only. Writes checks/absence-claims-day1.json, create-only.
"""
import collections
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
RUN = HERE / "runs" / "day1-2026-12-05"
RAW = {"anthropic": "raw-greenhouse-anthropic-attempt1-http200.json", "openai": "raw-ashby-openai-attempt1-http200.json"}
MONEY = re.compile(r"(?:[$£€]\s?\d[\d,.]*\s?[kKmM]?\b(?:\s?(?:-|–|—|to)\s?[$£€]?\s?\d[\d,.]*\s?[kKmM]?)?)|\b\d[\d,.]*\s?(?:USD|GBP|EUR|CAD|SGD|JPY|INR|AUD|KRW)\b")
REMOTE = re.compile(r"\bremote\b", re.I)
WORK_AUTH = re.compile(r"\bvisas?\b|\bsponsor\w*|\bimmigration\b|\bH-?1B\b|green card|work permit|right to work"
                       r"|(?:authori[sz]ed|eligible) to work|\bcitizen\w*|permanent resident|U\.S\. person|export control|\bITAR\b"
                       r"|security clearance", re.I)


def text_of(html_text):
    t = html.unescape(html.unescape(html_text or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()


def contexts(rx, text, width=70):
    return [{"match": m.group(0), "context": text[max(0, m.start() - width):m.end() + width]} for m in rx.finditer(text)]


def main():
    out = HERE / "checks" / "absence-claims-day1.json"
    if out.exists():
        print(f"REFUSED: {out.name} exists (create-only)", file=sys.stderr)
        return 2
    report, per_group = {"label": "AUDIT of LIVE Day 1 data: wider re-search of S7's absence claims", "claims": []}, collections.Counter()
    for worker, raw_name in RAW.items():
        jobs = {str(j["id"]): j for j in json.loads((RUN / worker / raw_name).read_bytes())["jobs"]}
        claims = json.loads((RUN / worker / "claims.json").read_bytes())["claims"]
        for c in claims:
            if c["status"] != "not stated" or (c.get("evidence") or {}).get("items"):
                continue
            j = jobs[c["posting_id"]]
            body = text_of(j.get("content") or j.get("descriptionHtml") or j.get("descriptionPlain"))
            title = j.get("title") or ""
            loc = (j.get("location") or {}).get("name", "") if worker == "anthropic" else \
                " | ".join([j.get("location") or ""] + [(s or {}).get("location") or "" for s in j.get("secondaryLocations") or []])
            hits = []
            if c["type"] == "pay":
                hits = contexts(MONEY, body)
                comp = j.get("compensation") or {}
                other = {k: v for k, v in comp.items() if k != "compensationTierSummary" and v not in (None, "", [], {})}
                if other:
                    hits.append({"match": "other compensation fields are non-empty", "context": json.dumps(other)[:300]})
            elif c["type"] == "remote":
                hits = contexts(REMOTE, f"LOCATION: {loc} TITLE: {title} TEXT: {body}")
                hits += [{"match": f"{k} present", "context": repr(j.get(k))} for k in ("isRemote", "workplaceType") if k in j]
            elif c["type"] == "sponsorship":
                hits = contexts(WORK_AUTH, body)
            group = f"{worker} {c['type']}"
            per_group[(group, "hits" if hits else "no hit")] += 1
            report["claims"].append({"posting_key": c["posting_key"], "type": c["type"], "s7_value": c["value"],
                                     "title": title, "location": loc, "wider_search_hits": hits})
    report["summary"] = {f"{g} — {k}": n for (g, k), n in sorted(per_group.items())}
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(report['claims'])} absence claims re-searched (posting text from the committed Day 1 raw listings)")
    for k, n in report["summary"].items():
        print(f"  {n:4}  {k}")
    def term(m):
        m = m.lower()
        return "sponsor*" if m.startswith("sponsor") else "citizen*" if m.startswith("citizen") else m
    terms = collections.Counter(term(h["match"]) for x in report["claims"] if x["type"] == "sponsorship" for h in x["wider_search_hits"])
    print("  sponsorship: terms found (count of matches):", dict(terms.most_common()))
    for t in ("pay", "remote", "sponsorship"):
        ex = [x for x in report["claims"] if x["type"] == t and x["wider_search_hits"]][:4]
        for x in ex:
            print(f"  e.g. {x['posting_key']} [{t}] {x['title'][:50]!r}: " + " || ".join(h["context"][:160] for h in x["wider_search_hits"][:2]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
