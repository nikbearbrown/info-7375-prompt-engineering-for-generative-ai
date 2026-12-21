"""The seeded held-out draw and the blind labeling kit (heldout/RULES.md "The draw" and "The kit").

    python -m heldout.kit build --c1 2026-12-17-heldout-c1 --c2 2026-12-17-heldout-c2
    python -m heldout.kit check          # checks the answer sheet; prints label counts only

build reads the two captures, the baseline memory (refused unless its sha256 is the frozen one) and
heldout/pool_c.json (likewise), draws with seed 20261217 and the group sizes in rules.json (no top-ups;
a shortfall is recorded), and writes into rules.json's "kit" paths (since the 2026-12-17 amendment:
heldout/kit-20/ and heldout/sealed/mapping-20.json):
  KIT.md       kit id, title, company, location and posting text, shuffled; nothing else
  answers.csv  the blank answer sheet: kit_id, label, note
  SEAL.json    sha256 of the sealed mapping, the kit, the blank sheet, the rules and captures
  sealed mapping  kit id -> posting key and group (git-ignored; opened after labels are committed)
No filter, evaluation or model call runs here.
"""
import argparse
import csv
import hashlib
import html
import io
import json
import random
import re
import sys
from pathlib import Path

from agent4.notes import EMAIL, EMAIL_REMOVED

ROOT = Path(__file__).resolve().parent.parent
HEADER = ["kit_id", "label", "note"]
LABELS = {"fit": "fit", "fit-sponsorship-not-stated": "fit, sponsorship not stated", "not-fit": "not fit",
          "unknown": "unknown", "fit, sponsorship not stated": "fit, sponsorship not stated", "not fit": "not fit"}


class KitRefused(Exception):
    pass


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def readable_text(content):
    """HTML removed, keeping paragraph and list breaks (the same steps as experiment/make_split.py)."""
    text = html.unescape(content or "")
    text = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|ul|ol|tr)>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    lines = (re.sub(r"[ \t\xa0]+", " ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def _scrub(text, job_id):
    """Addresses and the posting's own id removed from shown text."""
    text = EMAIL.sub(EMAIL_REMOVED, text or "")
    jid = str(job_id)
    if jid.isdigit():
        return re.sub(rf"(?<!\d){jid}(?!\d)", "[id removed]", text)
    for token in (jid, jid[:8]):
        text = re.sub(re.escape(token), "[id removed]", text, flags=re.I)
    return text


def _load_capture(root, run_id, expected):
    run = root / "runs" / run_id
    record = json.loads((run / "capture.json").read_text(encoding="utf-8"))
    if record.get("capture") != expected:
        raise KitRefused(f"refused: {run_id} is capture {record.get('capture')!r}, expected {expected!r}")
    listed = {}
    for board in record["boards"]:
        if not board.get("parsed"):
            continue
        body = (run / board["body"]).read_bytes()
        meta = json.loads((run / board["body"].replace(".body", ".meta.json")).read_text(encoding="utf-8"))
        if not (sha256(body) == board["sha256"] == meta["sha256"]):
            raise KitRefused(f"refused: {run_id}/{board['body']} does not match its recorded sha256")
        for job in json.loads(body)["jobs"]:
            listed[f"{board['system']}:{board['board']}:{job['id']}"] = (board["system"], board["board"], job)
    return listed, sha256((run / "capture.json").read_bytes())


def _check_frozen(root, rules):
    mem_bytes = (root / rules["memory_baseline"]["path"]).read_bytes()
    if sha256(mem_bytes) != rules["memory_baseline"]["sha256"]:
        raise KitRefused("refused: memory/memory.json is not the frozen baseline (heldout/RULES.md)")
    pool_spec = rules["groups"]["C"]["pool"]
    pool_bytes = (root / pool_spec["path"]).read_bytes()
    if sha256(pool_bytes) != pool_spec["sha256"]:
        raise KitRefused("refused: heldout/pool_c.json is not the frozen pool (heldout/RULES.md)")
    return json.loads(mem_bytes)["postings"], json.loads(pool_bytes)


def draw(rules, c1, c2, memory, pool_c):
    """[(key, group)] in kit order, the pool sizes and the shortfall {group: missing}. Exactly the
    procedure in RULES.md; a short group is never topped up from another."""
    g = rules["groups"]
    pool_a = sorted(c2)
    pool_b = sorted(k for k in c1 if k not in memory)
    pool_cc = sorted(k for k in pool_c if k in c1)
    rng = random.Random(rules["seed"])
    a = rng.sample(pool_a, min(g["A"]["size"], len(pool_a)))
    b = pool_b if len(pool_b) <= g["B"]["size"] else rng.sample(pool_b, g["B"]["size"])
    c = rng.sample(pool_cc, min(g["C"]["size"], len(pool_cc)))
    kit = [(k, "A") for k in a] + [(k, "B") for k in b] + [(k, "C") for k in c]
    rng.shuffle(kit)
    drawn = {"A": len(a), "B": len(b), "C": len(c)}
    shortfall = {k: g[k]["size"] - n for k, n in drawn.items() if n < g[k]["size"]}
    return kit, {"A": len(pool_a), "B": len(pool_b), "C": len(pool_cc)}, shortfall


def _shown(rules, system, board, job):
    jid = job["id"]
    if system == "greenhouse":
        location = (job.get("location") or {}).get("name") or ""
        text = readable_text(job.get("content"))
    else:
        parts = [job.get("location") or ""] + [s.get("location") or "" for s in job.get("secondaryLocations") or []]
        location = "; ".join(p for p in parts if p)
        if job.get("isRemote"):
            location += " (remote)"
        text = job.get("descriptionPlain") or readable_text(job.get("descriptionHtml"))
    return {"title": _scrub(job.get("title"), jid), "company": rules["company_names"][board],
            "location": _scrub(location, jid), "text": _scrub(text, jid)}


def build(root, c1_run, c2_run):
    root = Path(root)
    rules_bytes = (root / "heldout" / "rules.json").read_bytes()
    rules = json.loads(rules_bytes)
    kit_dir, sealed_file = root / rules["kit"]["dir"], root / rules["kit"]["sealed"]
    if kit_dir.exists() or sealed_file.exists():
        raise KitRefused(f"refused: {rules['kit']['dir']} or {rules['kit']['sealed']} already exists; the kit is built once")
    memory, pool_c = _check_frozen(root, rules)
    c1, c1_sha = _load_capture(root, c1_run, "C1")
    c2, c2_sha = _load_capture(root, c2_run, "C2")
    kit, pools, shortfall = draw(rules, c1, c2, memory, pool_c)
    listed = c1 | c2

    lines = ["# Blind labeling kit", "",
             f"{len(kit)} postings. Label each one with RUBRIC.md and write your answers in answers.csv "
             "(how: HOW-TO.md).", ""]
    for n, (key, _) in enumerate(kit, 1):
        s = _shown(rules, *listed[key])
        fence = "````"
        lines += [f"## K{n:02d}", "", f"- **Title:** {s['title']}", f"- **Company:** {s['company']}",
                  f"- **Location:** {s['location'] or '(not given)'}", "", f"{fence}text", s["text"], fence, ""]
    kit_bytes = "\n".join(lines).encode("utf-8")

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADER)
    w.writerows([f"K{n:02d}", "", ""] for n in range(1, len(kit) + 1))
    answers_bytes = buf.getvalue().encode("utf-8")

    mapping = {"seed": rules["seed"], "pools": pools, "shortfall": shortfall, "c1_run": c1_run, "c2_run": c2_run,
               "kit": {f"K{n:02d}": {"key": key, "group": group} for n, (key, group) in enumerate(kit, 1)}}
    mapping_bytes = (json.dumps(mapping, indent=1, sort_keys=True) + "\n").encode("utf-8")
    seal = {"sealed_mapping_path": rules["kit"]["sealed"], "sealed_mapping_sha256": sha256(mapping_bytes),
            "kit_sha256": sha256(kit_bytes), "answers_blank_sha256": sha256(answers_bytes),
            "rules_sha256": sha256(rules_bytes), "postings": len(kit), "shortfall_total": sum(shortfall.values()),
            "captures": {"C1": {"run_id": c1_run, "capture_json_sha256": c1_sha},
                         "C2": {"run_id": c2_run, "capture_json_sha256": c2_sha}}}

    kit_dir.mkdir(parents=True)
    sealed_file.parent.mkdir(parents=True, exist_ok=True)
    sealed_file.write_bytes(mapping_bytes)
    (kit_dir / "KIT.md").write_bytes(kit_bytes)
    (kit_dir / "answers.csv").write_bytes(answers_bytes)
    (kit_dir / "SEAL.json").write_bytes((json.dumps(seal, indent=1) + "\n").encode("utf-8"))
    return seal


def check(root):
    """Checks the answer sheet against the kit ids in KIT.md. Never opens heldout/sealed/."""
    root = Path(root)
    kit_dir = root / json.loads((root / "heldout" / "rules.json").read_text(encoding="utf-8"))["kit"]["dir"]
    ids = re.findall(r"(?m)^## (K\d{2})$", (kit_dir / "KIT.md").read_text(encoding="utf-8"))
    with (kit_dir / "answers.csv").open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != HEADER:
            raise KitRefused(f"refused: answers.csv header must be {HEADER}, found {header}")
        rows = [r for r in reader if any(cell.strip() for cell in r)]
    seen, counts = set(), {}
    for row in rows:
        kit_id, label = row[0].strip(), (row[1].strip().lower() if len(row) > 1 else "")
        if kit_id not in ids:
            raise KitRefused(f"refused: {kit_id!r} is not a kit id")
        if kit_id in seen:
            raise KitRefused(f"refused: {kit_id} appears twice")
        seen.add(kit_id)
        if label:
            if label not in LABELS:
                raise KitRefused(f"refused: {kit_id} label {row[1]!r}; use one of fit, fit-sponsorship-not-stated, "
                                 "not-fit, unknown")
            counts[LABELS[label]] = counts.get(LABELS[label], 0) + 1
    labeled = sum(counts.values())
    return {"postings": len(ids), "labeled": labeled, "blank": len(ids) - labeled, "counts": counts,
            "complete": labeled == len(ids)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", default=str(ROOT))
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--c1", required=True)
    b.add_argument("--c2", required=True)
    sub.add_parser("check")
    args = p.parse_args(argv)
    if args.cmd == "build":
        seal = build(args.root, args.c1, args.c2)
        print(f"kit built: {seal['postings']} postings (shortfall {seal['shortfall_total']}); "
              f"sealed mapping sha256 {seal['sealed_mapping_sha256']}")
    else:
        r = check(args.root)
        print(f"{r['labeled']} of {r['postings']} labeled, {r['blank']} blank; counts {r['counts']}")


if __name__ == "__main__":
    sys.exit(main())
