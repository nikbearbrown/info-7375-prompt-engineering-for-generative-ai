"""JS5 step 1 (probe, not gate code): for each evaluation-set candidate, print
the filter's decision, the rules that fired, the location, and which
authorization phrases appear in the text. Reads raw files; writes nothing."""
import html
import json
import re

from js4.postings import parse_raw
from js4.workers import load_filter, worker_a

DEC6 = "out/raw/20261206T213058Z-live_scaleai.json"
NOV10 = "out/raw/20261110T183029Z_scaleai_a1.json"
IDS = ["4609736005", "4631848005", "4654382005", "4732798005", "4713597005",
       "4720050005", "4751149005", "4660340005", "4735665005", "4618046005",
       "4753798005", "4534631005", "4658162005", "4714527005", "4488520005"]
PHRASES = ["clearance", "u.s. citizen", "us citizen", "citizenship",
           "sponsor", "visa", "work authorization", "authorized to work"]


def load(path):
    ps = parse_raw(open(path, "rb").read())
    return {str(p["id"] if isinstance(p, dict) else p.id): p for p in ps}


dec6, nov10 = load(DEC6), load(NOV10)
filt = load_filter()
for pid in IDS:
    src = "dec6" if pid in dec6 else ("nov10-only" if pid in nov10 else "missing")
    pool = dec6 if pid in dec6 else nov10
    p = pool.get(pid)
    if p is None:
        print(pid, "| NOT FOUND IN EITHER FILE")
        continue
    e = worker_a({pid: p}, [pid], "js5-eval-probe", filt)
    e = (list(e.values()) if isinstance(e, dict) else list(e))[0]
    text = html.unescape(str(p.get("content", ""))).lower()
    text = re.sub(r"<[^>]+>", " ", text)
    hits = [ph for ph in PHRASES if ph in text]
    print(f"{pid} | in:{src} | {e['decision']} | score {e['score']} | "
          f"fired {e['fired']} | {e['reasons']}\n    title: {p.get('title')}"
          f"\n    location: {p.get('location')}\n    auth phrases: {hits}")
