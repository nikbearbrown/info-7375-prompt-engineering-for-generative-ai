"""A BLIND hand check of the checker, done by Omkar: the only check in this folder that is not Claude.

    python3 -m js4.handcheck cards     # -> runs/handcheck/cards.md + omkar-verdicts.csv (blank)
    python3 -m js4.handcheck report    # after Omkar fills the CSV -> runs/handcheck/RESULTS.md

The cards show one claim each (Claude's words and quote), the posting's structured fields and the posting
sentences around the quote, and NO verdict from js4/checks.py. Omkar writes, for each card, whether the claim
agrees with the posting: agree / disagree / cannot tell, and a few words why. `report` then compares his answers
with the checker's verdicts (checks as of now, recomputed from the saved replies) and lists every disagreement.
Order is fixed by a seed so the cards are the same for anyone who rebuilds them.
"""
import csv
import glob
import gzip
import json
import os
import random
import sys

from js3 import textutil as tu
from js3.js2 import ats

from . import checks, claude, store

BASE = store.BASE
OUT = os.path.join("runs", "handcheck")
SEED = 7375004
RUN = "*day2-live"


def _cards():
    rd = [d for d in sorted(glob.glob(os.path.join(BASE, "runs", "2026-*" + RUN[1:]))) if os.path.exists(d + "/counts.json")
          and json.load(open(d + "/counts.json"))["postings_collected"]][-1]
    cards = []
    for w in ("G", "AL"):
        for f in sorted(glob.glob(os.path.join(rd, w, "claude", "*-summary-*.json"))):
            rec = json.load(open(f))
            try:
                summ = claude.parse_json(rec["reply"])
            except (ValueError, TypeError):
                continue
            pid = os.path.basename(f).split("-summary-", 1)[1][:-5]
            chk = [json.loads(l) for l in open(os.path.join(rd, w, "checks.jsonl"))]
            key = next(c["key"] for c in chk if c.get("key", "").endswith(":" + pid))
            board = key.rsplit(":", 1)[0]
            body = gzip.open(os.path.join(rd, w, "raw", board.replace(":", "-") + ".json.gz")).read()
            data = json.loads(body)
            raw = next(j for j in (data if isinstance(data, list) else data["jobs"]) if str(j["id"]) == pid)
            post = next(p for p in ats.parse(board.split(":")[0], body) if p["id"] == pid)
            text = tu.clean(post["content"])
            loc, wt = checks.structured_location(board.split(":")[0], raw)
            for name in ("location", "sponsorship", "pay"):
                c = summ[name]
                q = c.get("quote") or ""
                i = checks.norm(text).find(checks.norm(q)[:40]) if q else -1
                ctx = checks.norm(text)[max(0, i - 300): i + len(q) + 300] if i >= 0 else ""
                if not ctx:  # a "not stated" claim: show nothing the checker computed, so the card stays blind
                    ctx = ("(Claude gives no quote. Open the full-text file above and look for the topic "
                           "yourself: for sponsorship try 'sponsor', 'visa', 'authoriz', 'citizenship'; for pay try '$', 'USD'.)")
                cards.append({"key": key, "title": post["title"], "url": post.get("absolute_url"), "claim": name,
                              "claude_says": c, "structured_location": loc, "structured_workplace": wt, "context": ctx,
                              "text": text, "raw": raw, "ats": board.split(":")[0], "run": os.path.basename(rd),
                              "reply_file": os.path.relpath(f, BASE), "asked_utc": rec.get("asked_utc")})
    random.Random(SEED).shuffle(cards)
    return cards


def verdict_now(card):
    s = card["claude_says"]
    if card["claim"] == "location":
        return checks.check_location(s, card["ats"], card["raw"], card["text"])
    if card["claim"] == "sponsorship":
        return checks.check_sponsorship(s, card["text"])
    return checks.check_pay(s, card["text"])


def cards_cmd():
    cards = _cards()
    L = ["# Hand check — blind cards (day 2, LIVE)\n",
         f"{len(cards)} cards, one claim each, from `{cards[0]['run']}`. Built by `python3 -m js4.handcheck cards` "
         f"(seed {SEED}). **The checker's verdict is not shown.** For each card, read Claude's claim against the posting "
         "(the context below, or open the URL) and write in `omkar-verdicts.csv`: `agree` / `disagree` / `cannot tell` and "
         "a few words why. Do not open `checks.jsonl`, the REPORT, `recheck-*.md` or EVIDENCE.md §4 first (they discuss "
         "some of these verdicts), or the check is not blind.\n"]
    seen = set()
    for c in cards:  # the full posting text, as saved on day 2, so a card can be checked even if the URL is gone
        if c["key"] not in seen:
            seen.add(c["key"])
            store.write_text(os.path.join(OUT, "postings", c["key"].replace(":", "_") + ".txt"),
                             f"{c['title']}\n{c['url']}\n(saved board bytes of {c['run']}; text only)\n\n{c['text']}\n")
    for n, c in enumerate(cards, 1):
        L += [f"## Card {n} — {c['claim']} · {c['title']}\n", f"- posting: `{c['key']}` · {c['url']}",
              f"- full text: `runs/handcheck/postings/{c['key'].replace(':', '_')}.txt`",
              f"- Claude says: `{json.dumps(c['claude_says'], ensure_ascii=False)}`",
              f"- structured fields (the employer's form): location `{c['structured_location']}`, workplace `{c['structured_workplace']}`",
              f"- the posting around the quote: …{c['context'][:900]}…\n"]
    store.write_text(os.path.join(OUT, "cards.md"), "\n".join(L) + "\n")
    p = store.check(os.path.join(OUT, "omkar-verdicts.csv"))
    if not os.path.exists(p):
        with open(p, "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f)
            wr.writerow(["card", "posting", "claim", "omkar_verdict", "omkar_why", "date"])
            for n, c in enumerate(cards, 1):
                wr.writerow([n, c["key"], c["claim"], "", "", ""])
    print(f"{len(cards)} cards -> {OUT}/cards.md ; fill {OUT}/omkar-verdicts.csv by hand")


def report_cmd():
    cards = _cards()
    rows = list(csv.DictReader(open(store.check(os.path.join(OUT, "omkar-verdicts.csv")), encoding="utf-8")))
    filled = [r for r in rows if (r.get("omkar_verdict") or "").strip()]
    L = ["# Hand check — results\n", f"{len(filled)} of {len(rows)} cards answered by Omkar. Checker: checks "
         f"{checks.CHECKS_VERSION}, recomputed now from the saved Claude replies.\n",
         "| card | posting | claim | Omkar | checker now | match? | Omkar's why | checker's why |", "|---|---|---|---|---|---|---|---|"]
    m = {"agree": "verified", "disagree": "contradicted", "cannot tell": "not_checkable"}
    agree = 0
    for r in filled:
        c = cards[int(r["card"]) - 1]
        v = verdict_now(c)
        same = m.get(r["omkar_verdict"].strip().lower()) == v["result"]
        agree += same
        L.append(f"| {r['card']} | `{c['key']}` | {c['claim']} | {r['omkar_verdict']} | {v['result']} | {'yes' if same else '**no**'} | "
                 f"{r['omkar_why']} | {v['why'][:120]} |")
    L.append(f"\nOmkar and the checker agree on {agree} of {len(filled)}.")
    store.write_text(os.path.join(OUT, "RESULTS.md"), "\n".join(L) + "\n")
    print(f"{agree}/{len(filled)} agree -> {OUT}/RESULTS.md")


if __name__ == "__main__":
    {"cards": cards_cmd, "report": report_cmd}[sys.argv[1]]()
