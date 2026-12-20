"""The held-out set of eval/PLAN.md section 2: drawn from a fetch made after flag v4, labeled by a fresh Claude call.

    python3 -m final.heldout select RUN     # writes eval/heldout/items.json (commit it before labeling)
    python3 -m final.heldout supplement RUN # amendment 1: 6 from today's shortlist, NOT held out
    python3 -m final.heldout judge RUN      # one `claude -p` per item, no tools, empty folder; never re-asks
    python3 -m final.heldout judge-supplement RUN
    python3 -m final.heldout amend-s1 RUN   # amendment 2: S1 again, with the key bug fixed (FINDINGS.md F3)
    python3 -m final.heldout judge-s1 RUN

The draw never looks at the judge, and the judge never sees the system's verdict.
"""

import argparse
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261220
SIZES = (("S1", 6), ("S2", 5), ("S3", 5))
ENGINEERING = re.compile(r"(?i)\b(engineer|developer)\b")
AUTH_WORDS = re.compile(r"(?i)clearance|citizen|polygraph|secret|\bitar\b|export control|u\.?\s?s\.? persons?|sponsor")
LABELS = ("FIT", "AUTH", "SKIP")
SKIP_REASONS = ("location", "not_engineering", "seniority_years", "specialism", "active_clearance", "other")
TEMPLATE = ROOT / "prompts" / "heldout-label-v1.txt"
OUT = ROOT / "eval" / "heldout"


def norm(title):
    return re.sub(r"\s+", " ", (title or "").strip().lower())


def dev_titles(root=ROOT):
    """Every title seen while tuning (eval/PLAN.md section 1)."""
    root = Path(root)
    titles = {norm(i["title"]) for i in json.loads((root / "eval/dev/must-skip.json").read_text())["items"]}
    for name in ("proposal.json", "queue.json"):
        for path in (root / "data" / "js5-run").glob("*/" + name):
            titles |= {norm(i["title"]) for i in json.loads(path.read_text())["items"]}
    sample = json.loads((root / "data/js3-audit/sample.json").read_text())
    titles |= {norm(i["group"].split(" | ")[1]) for i in sample["items"]}
    return titles


def pool(postings, dev):
    return [p for p in postings if norm(p["title"]) not in dev]


def draw(postings, shown_keys, kept_keys, dev, seed=SEED, sizes=SIZES):
    """The fixed draw: {seed, sizes, shortfall, pool, items}. Same inputs, same items."""
    rng = random.Random(seed)
    candidates = sorted(pool(postings, dev), key=lambda p: p["key"])
    chosen, shortfall, picked = [], {}, set()

    def eligible(stratum, p):
        if p["key"] in picked:
            return False
        if stratum == "S1":
            return p["key"] in shown_keys
        if not ENGINEERING.search(p["title"] or ""):
            return False
        if stratum == "S2":
            return p["key"] not in kept_keys
        return bool(AUTH_WORDS.search(p.get("text") or ""))

    for stratum, size in sizes:
        group = [p for p in candidates if eligible(stratum, p)]
        take = rng.sample(group, min(size, len(group)))
        if len(group) < size:
            shortfall[stratum] = size - len(group)
        for p in take:
            picked.add(p["key"])
            chosen.append({"key": p["key"], "board": p["board"], "id": p["id"], "title": p["title"],
                           "location": (p.get("location") or {}).get("name"), "stratum": stratum,
                           "text_sha256": p.get("text_sha256")})
    rng.shuffle(chosen)
    return {"seed": seed, "sizes": dict(sizes), "shortfall": shortfall, "pool": len(candidates), "items": chosen}


def shortlist_keys(root, run_id):
    """{posting key: "batch" or "queue"} for today's shortlist. An item's `ids` already hold full keys
    ("lever/palantir/<id>"). FINDINGS.md F3: the first version added the board in front a second time, so S1 was empty."""
    from js5.common import read_json
    where = {}
    for name, label in (("proposal.json", "batch"), ("queue.json", "queue")):
        for item in read_json(Path(root) / "runs" / run_id / name)["items"]:
            for key in item["ids"]:
                where[key] = label
    return where


def amend_s1(run_id, root=ROOT, seed=SEED):
    """eval/PLAN.md amendment 2: S1 drawn with the fixed keys. S1 is drawn first from a fresh Random(seed), so this is
    the S1 a bug-free draw would have given. Items already drawn are not drawn again."""
    from agent.resume import check_resume
    root = Path(root)
    postings = _today(run_id, root)
    shown = shortlist_keys(root, run_id)
    held = {i["key"] for i in json.loads((OUT / "items.json").read_text())["items"]}
    result = draw(postings, set(shown), set(), dev_titles(root), seed=seed, sizes=(("S1", 6),))
    result["items"] = [i for i in result["items"] if i["key"] not in held]
    result.update(run_id=run_id, about="eval/PLAN.md amendment 2: stratum S1 drawn again with the key bug fixed "
                  "(FINDINGS.md F3). Held out: its titles were not seen while tuning. Committed before its label.")
    return result


def _today(run_id, root=ROOT):
    from js4.days import load_day2
    usable, _, _ = load_day2(run_id, root=root)
    return [p for view in usable.values() for p in view["postings"]]


def select(run_id, root=ROOT):
    from agent.resume import check_resume
    from js3.filter import evaluate
    from js5.common import PERSONA, read_json
    root = Path(root)
    postings = _today(run_id, root)
    resume = check_resume((root / PERSONA).read_text(encoding="utf-8"))
    kept = {p["key"] for p in postings if evaluate(p, resume)["outcome"] == "keep"}
    shown = set(shortlist_keys(root, run_id))
    result = draw(postings, shown, kept, dev_titles(root))
    result.update(run_id=run_id, about="Held-out items (eval/PLAN.md section 2). Drawn by final/heldout.py with "
                  "seed %d from live run %s, after flag v4 was committed. Committed before any label." % (SEED, run_id))
    return result


def supplement(run_id, root=ROOT, size=6, seed=SEED):
    """eval/PLAN.md amendment 1: postings from today's shortlist, titles seen while tuning. NOT held out."""
    from js5.common import read_json
    root = Path(root)
    by_key = {p["key"]: p for p in _today(run_id, root)}
    held = {i["key"] for i in json.loads((OUT / "items.json").read_text())["items"]}
    shown = []
    for name in ("proposal.json", "queue.json"):
        shown += [item for item in read_json(root / "runs" / run_id / name)["items"]]
    keys = sorted("%s/%s" % (i["board"], i["id"]) for i in shown if "%s/%s" % (i["board"], i["id"]) not in held)
    take = random.Random(seed).sample(keys, min(size, len(keys)))
    items = [{"key": k, "board": by_key[k]["board"], "id": by_key[k]["id"], "title": by_key[k]["title"],
              "location": by_key[k]["location"]["name"], "stratum": "S1-seen", "text_sha256": by_key[k]["text_sha256"]}
             for k in take]
    return {"run_id": run_id, "seed": seed, "about": "Supplementary set (eval/PLAN.md amendment 1): drawn from today's "
            "shortlist; titles seen while tuning, so NOT held out. Committed before any label.", "items": items}


def _clean(text):
    return re.sub(r"\s+", " ", re.sub(r"[\"'“”‘’…]|\.\.\.", "", text or "")).strip().lower()


def validate(reply, posting_text):
    """(True, value) for exactly one valid label object; (False, why) otherwise. Never repaired."""
    try:
        value = json.loads((reply or "").strip())
    except ValueError as error:
        return False, "not one JSON object: %s" % error
    if not isinstance(value, dict) or set(value) != {"label", "skip_reason", "quote", "reason"}:
        return False, "keys must be exactly label, skip_reason, quote, reason"
    if value["label"] not in LABELS:
        return False, "label must be FIT, AUTH or SKIP"
    if value["label"] == "SKIP" and value["skip_reason"] not in SKIP_REASONS:
        return False, "a SKIP needs one of the six reasons"
    if value["label"] != "SKIP" and value["skip_reason"] is not None:
        return False, "skip_reason must be null unless SKIP"
    if not isinstance(value["quote"], str) or not value["quote"].strip():
        return False, "quote must be non-empty text"
    value["quote_found_in_posting"] = _clean(value["quote"]) in _clean(posting_text)
    return True, value


def judge(run_id, root=ROOT, ask=None, workers=4, which="items"):
    from agent.resume import check_resume
    from js3 import claude_judge
    from js5.common import PERSONA, iso, now_utc, sha256
    root = Path(root)
    items = json.loads((OUT / ("%s.json" % which)).read_text(encoding="utf-8"))
    if items["run_id"] != run_id:
        raise SystemExit("items.json was drawn from %s, not %s" % (items["run_id"], run_id))
    by_key = {p["key"]: p for p in _today(run_id, root)}
    resume = check_resume((root / PERSONA).read_text(encoding="utf-8"))
    ask = ask or claude_judge.ask_claude_cli
    labels = OUT / {"items": "labels", "supplement": "labels-supplement",
                    "items-s1-amendment2": "labels-s1-amendment2"}[which]
    labels.mkdir(parents=True, exist_ok=True)

    def one(numbered):
        n, item = numbered
        path = labels / ("%02d-%s.json" % (n, item["id"]))
        if path.exists():
            return "kept %s (never re-asked)" % path.name
        posting = by_key[item["key"]]
        prompt = claude_judge.build_prompt(posting, resume, TEMPLATE)
        record = {"label_source": "Claude judge (claude -p, no tools, empty folder): model output, not a human label",
                  "item": n, "key": item["key"], "asked_at": iso(now_utc()), "prompt_file": TEMPLATE.name,
                  "prompt_sha256": sha256(prompt.encode("utf-8")), "status": None}
        try:
            reply, meta = ask(prompt)
        except Exception as error:
            record.update(status="error", rejected_because="%s: %s" % (type(error).__name__, error))
        else:
            ok, value = validate(reply, posting["text"])
            record.update(meta, raw_reply=reply, status="accepted" if ok else "rejected")
            record.update(value if ok else {"rejected_because": value})
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return "%s %s" % (path.name, record.get("label") or record["status"])

    with ThreadPoolExecutor(workers) as pool_:
        for line in pool_.map(one, enumerate(items["items"], 1)):
            print(line)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("select", "supplement", "amend-s1", "judge", "judge-supplement",
                                            "judge-s1"))
    parser.add_argument("run_id")
    args = parser.parse_args(argv)
    if args.command == "select":
        if (OUT / "items.json").exists():
            print("refused: eval/heldout/items.json exists; the draw is never redone", file=sys.stderr)
            return 2
        result = select(args.run_id)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "items.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("held-out: %d items from a pool of %d; shortfall %s" % (len(result["items"]), result["pool"],
                                                                   result["shortfall"] or "none"))
        return 0
    if args.command == "supplement":
        if (OUT / "supplement.json").exists():
            print("refused: eval/heldout/supplement.json exists; the draw is never redone", file=sys.stderr)
            return 2
        result = supplement(args.run_id)
        (OUT / "supplement.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("supplement (NOT held out): %d items" % len(result["items"]))
        return 0
    if args.command == "amend-s1":
        target = OUT / "items-s1-amendment2.json"
        if target.exists():
            print("refused: %s exists; the draw is never redone" % target.name, file=sys.stderr)
            return 2
        result = amend_s1(args.run_id)
        target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("S1 (amendment 2): %d items; shortfall %s" % (len(result["items"]), result["shortfall"] or "none"))
        return 0
    judge(args.run_id, which={"judge": "items", "judge-supplement": "supplement",
                              "judge-s1": "items-s1-amendment2"}[args.command])
    return 0


if __name__ == "__main__":
    sys.exit(main())
