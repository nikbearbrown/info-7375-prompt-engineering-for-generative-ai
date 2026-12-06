#!/usr/bin/env python3
"""Build labels/hand-check-sheet.md: ten saved claims, each shown with Claude's answer, the S7 checker's verdict, and the
posting's own words around the quote, for Mayank to judge BY HAND: who is right, Claude (C), the checker (K), neither (N), unsure (?).

Selection (fixed, written before Mayank answers): the six kinds of disagreement seen on days 1-2, plus four agreements,
so the sheet does not only test the cases where the machine already looks wrong.
"""
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))
from jsa import boards  # noqa: E402
from js4.textnorm import norm  # noqa: E402

D1 = "runs/2026-11-30T10-26-58Z-day1-replay"
D2 = "runs/2026-11-30T10-28-55Z-day2-live-p1"


def rows(run, w):
    return [json.loads(x) for x in (HERE / run / w / "checks.jsonl").read_text().splitlines() if x.strip()]


def pick(run, w, pred):
    return next((run, w, r) for r in rows(run, w) if pred(r))


def text_of(run, w, key):
    trace = [json.loads(x) for x in (HERE / run / w / "trace.jsonl").read_text().splitlines()]
    board, pid = key.rsplit("/", 1)
    obs = [t for t in trace if t["event"] == "observation" and t["board"] == board][-1]
    p = (HERE / run / w / obs["raw"]) if not obs["raw"].startswith("../") else (HERE / obs["raw"])
    b = p.read_bytes()
    b = gzip.decompress(b) if p.suffix == ".gz" else b
    ats = board.split("/")[0]
    j = next(x for x in boards.parse(ats, b) if x["id"] == pid)
    return j


def excerpt(text, quote, width=420):
    t, q = norm(text), norm(quote)[:60]
    at = t.find(q) if q else -1
    if at < 0:
        return "(quote not found in the normalized text)"
    raw = " ".join((text or "").split())
    lo = max(0, at - 120)
    return "…" + raw[lo:lo + width] + "…"


def main():
    items = [
        pick(D1, "W-GH", lambda r: r["key"].endswith("5183051008") and r["field"] == "sponsorship"),
        pick(D1, "W-GH", lambda r: r["key"].endswith("5183051008") and r["field"] == "pay"),
        pick(D1, "W-GH", lambda r: r["key"].endswith("hubspotjobs/5986425") and r["field"] == "pay"),
        pick(D1, "W-GH", lambda r: r["key"].endswith("5436826008") and r["field"] == "remote"),
        pick(D1, "W-AS", lambda r: r["field"] == "remote" and r["verdict"] == "conflicting-source"),
        pick(D2, "W-GH", lambda r: r["key"].endswith("7774493") and r["field"] == "pay"),
        pick(D1, "W-GH", lambda r: "anthropic" in r["key"] and r["field"] == "sponsorship" and r["verdict"] == "supported"),
        pick(D1, "W-AS", lambda r: r["field"] == "sponsorship" and r["claim"]["value"] == "does-not-sponsor" and r["verdict"] == "supported"),
        pick(D1, "W-GH", lambda r: "hubspot" in r["key"] and r["field"] == "sponsorship" and r["verdict"] == "supported"),
        pick(D2, "W-GH", lambda r: "anthropic" in r["key"] and r["field"] == "pay" and r["verdict"] == "supported"),
    ]
    out = ["# Hand-check sheet: who is right, Claude or the checker?", "",
           "For each row, read **the posting's own words** and answer one letter:",
           "- **C**: Claude is right",
           "- **K**: the checker is right",
           "- **B**: both are right (they agree, and the posting says so)",
           "- **N**: neither is right",
           "- **?**: I can't tell", "",
           "Claude Code chose these ten before you answered: the six kinds of disagreement seen on days 1–2, plus four agreements. "
           "Your answers are copied verbatim into the last column.", "",
           "| # | Run | Posting | Field | Claude said | Checker said | My answer |", "|---|---|---|---|---|---|---|"]
    detail = ["", "## The posting's own words", ""]
    for n, (run, w, r) in enumerate(items, 1):
        j = text_of(run, w, r["key"])
        c = r["claim"]
        cs = (f"{c.get('min')}–{c.get('max')} {c.get('currency')}/{c.get('period')}" if r["field"] == "pay" else c["value"])
        ev = r["evidence"]
        why = {"sponsorship": f"rules read: {ev.get('rules_reading')}",
               "pay": f"amounts it found: {ev.get('amounts_near_pay_words') or ev.get('amounts_in_text')}",
               "remote": f"structured fields: {(ev.get('structured') or {}).get('fields')}"}.get(r["field"], "")
        out.append(f"| H{n} | {'day 1' if run == D1 else 'day 2'} | {j['title']} ({r['key'].split('/')[1]}) | {r['field']} | {cs} | **{r['verdict']}** ({why}) | |")
        detail += [f"**H{n}.** `{r['key']}`, {r['field']}.", f"- Claude's quote: \"{(c.get('quote') or '')[:300]}\"",
                   f"- In context: {excerpt(j['text'], c.get('quote') or '')}", ""]
    p = HERE / "labels/hand-check-sheet.md"
    p.parent.mkdir(exist_ok=True)
    p.write_text("\n".join(out + detail) + "\n", encoding="utf-8")
    print(p.read_text())


if __name__ == "__main__":
    main()
