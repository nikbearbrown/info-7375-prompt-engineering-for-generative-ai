"""Picks the 40 real postings Isaac hand-labels for the final-project evaluation (D12, R29).

Why this exists: the evaluation needs labels made under the D9 rule (JS1's 20 labels used the old
rule), and the sample must be picked by a fixed rule and seed, never by looking at answers. The
agent's own verdicts are not computed here, so Isaac's labels cannot be steered by them.

Why stdlib only: this folder must run from a fresh clone of the course repository on its own
(R27), before the agent package exists.

Run once:  python3 labels/select_postings.py           (live fetch, saves raw responses)
Re-run:    python3 labels/select_postings.py --raw evidence/raw/<stamp>   (no network, same pick)
"""

import argparse
import html
import json
import random
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# The allow-list: the only URLs this script may fetch. Public job-board APIs, read-only, the same
# boards the agent watched in JS2–JS5 (terms of use noted in the data-boundary document).
BOARDS = {
    "stripe": ("greenhouse", "https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true"),
    "cloudflare": ("greenhouse", "https://boards-api.greenhouse.io/v1/boards/cloudflare/jobs?content=true"),
    # includeCompensation=true: without it Ashby leaves out the pay range, and rule step 4 needs it.
    "openai": ("ashby", "https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true"),
}
SEED = 20261219
# Mix of difficulty, picked by title words only (not by the agent): most postings on these boards
# are clear non-matches (sales, senior), which cannot tell a good filter from a bad one.
N_ENG_ENTRY = 24    # engineering title without a seniority word: decided by location / visa / years / skills
N_ENG_SENIOR = 8    # engineering title with a seniority word: tests the years step
N_OTHER = 8         # anything else: tests the title step, incl. engineer-sounding non-engineering titles
ENG = re.compile(r"\b(engineer|engineering|developer|sre|devops)\b", re.I)
SENIOR = re.compile(r"\b(senior|sr\.?|staff|principal|lead|manager|director|head)\b", re.I)


def fetch(url: str) -> bytes:
    if url not in {u for _, u in BOARDS.values()}:
        raise PermissionError(f"not on the allow-list: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "job-search-agent-course-project"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def postings(board: str, ats: str, body: bytes) -> list[dict]:
    data = json.loads(body)
    out = []
    for j in data["jobs"]:
        if ats == "greenhouse":
            loc = (j.get("location") or {}).get("name", "")
            out.append({"board": board, "id": str(j["id"]), "title": j["title"].strip(),
                        "location": loc, "url": j.get("absolute_url", ""),
                        "text": readable(html.unescape(j.get("content") or ""))})
        else:
            # The country is added because Ashby's location is a bare city ("San Francisco"), and
            # rule step 2 is about the country (JS2 D7). isRemote is left out: it is True on Hybrid jobs.
            locs = [_place(j)] + [_place(x) for x in j.get("secondaryLocations") or []]
            pay = ((j.get("compensation") or {}).get("compensationTierSummary") or "")
            out.append({"board": board, "id": j["id"], "title": j["title"].strip(),
                        "location": " / ".join(l for l in locs if l) + f" ({j.get('workplaceType') or 'workplace not given'})",
                        "url": j.get("jobUrl", ""),
                        "text": (f"Pay (from the board's compensation field): {pay}\n\n" if pay else "")
                                + readable(j.get("descriptionHtml") or "")})
    return out


def _place(entry: dict) -> str:
    country = (((entry.get("address") or {}).get("postalAddress") or {}).get("addressCountry") or "")
    city = entry.get("location") or ""
    return f"{city}, {country}" if country and country not in city else city


def readable(h: str) -> str:
    """Keeps headings and bullets, so Isaac can jump to the Requirements section (rule step 6)."""
    h = re.sub(r"(?i)<li[^>]*>", "\n- ", h)
    h = re.sub(r"(?i)<h[1-6][^>]*>", "\n\n### ", h)
    h = re.sub(r"(?i)<(br|/p|/h[1-6]|/ul|/div)[^>]*>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", "", h))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", t).strip()


def pick(all_posts: list[dict]) -> list[dict]:
    all_posts = sorted(all_posts, key=lambda p: (p["board"], p["id"]))  # same order every run
    entry = [p for p in all_posts if ENG.search(p["title"]) and not SENIOR.search(p["title"])]
    senior = [p for p in all_posts if ENG.search(p["title"]) and SENIOR.search(p["title"])]
    other = [p for p in all_posts if not ENG.search(p["title"])]
    rng = random.Random(SEED)
    chosen = rng.sample(entry, N_ENG_ENTRY) + rng.sample(senior, N_ENG_SENIOR) + rng.sample(other, N_OTHER)
    rng.shuffle(chosen)  # the order must not reveal the group
    return chosen


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", help="re-use a saved raw folder instead of fetching")
    a = ap.parse_args()
    if a.raw:
        raw = ROOT / a.raw
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
        raw = ROOT / "evidence" / "raw" / stamp
        raw.mkdir(parents=True)
        for board, (_, url) in BOARDS.items():
            (raw / f"{board}.json").write_bytes(fetch(url))
    posts = []
    for board, (ats, _) in BOARDS.items():
        posts += postings(board, ats, (raw / f"{board}.json").read_bytes())
    chosen = pick(posts)
    # Isaac's labels must never be wiped by a re-run: stop if any label is already filled in.
    csv_path = HERE / "labels.csv"
    if csv_path.exists():
        import csv
        with open(csv_path, newline="") as f:
            if any(r.get("label") for r in csv.DictReader(f)):
                raise SystemExit("labels.csv already has labels; not overwriting it")

    rel = raw.relative_to(ROOT)
    lines = ["# 40 postings to label (final project)", "",
             f"Source: `{rel}/` (live fetch, public board APIs). Picked by `labels/select_postings.py`, seed {SEED}.",
             f"Pool: {len(posts)} postings. Label each one in `labels/labels.csv` with `labels/LABELING_RULE.md`.",
             "The agent's verdicts are not shown on purpose.", ""]
    for i, p in enumerate(chosen, 1):
        lines += [f"## {i}. {p['title']}  ({p['board']}, id {p['id']})", "",
                  f"- **location:** {p['location'] or '(none written)'}", f"- **link:** {p['url']}", "",
                  p["text"], "", "---", ""]
    (HERE / "postings_to_label.md").write_text("\n".join(lines))
    rows = ["n,board,posting_id,title,label,step,missing_required,reason"]
    for i, p in enumerate(chosen, 1):
        title = p["title"].replace('"', '""')
        rows.append(f'{i},{p["board"]},{p["id"]},"{title}",,,,')
    (HERE / "labels.csv").write_text("\n".join(rows) + "\n")
    write_manifest(raw, chosen)
    print(f"raw: {rel}  pool: {len(posts)}  picked: {len(chosen)}")


def write_manifest(raw: Path, chosen: list[dict]) -> None:
    """The full responses are about 30 MB, too big for the course repository, so they stay on this
    machine (.gitignore). What is committed: the 40 picked job objects unchanged (picked.json) and the
    SHA-256 of each full file (MANIFEST.txt), so the pick can be checked against the originals."""
    import hashlib
    keep = {(p["board"], p["id"]) for p in chosen}
    picked = {}
    lines = ["file  bytes  sha256  jobs"]
    for board in BOARDS:
        body = (raw / f"{board}.json").read_bytes()
        jobs = json.loads(body)["jobs"]
        picked[board] = [j for j in jobs if (board, str(j["id"])) in keep]
        lines.append(f"{board}.json  {len(body)}  {hashlib.sha256(body).hexdigest()}  {len(jobs)}")
    (raw / "picked.json").write_text(json.dumps(picked, indent=1, ensure_ascii=False))
    (raw / "MANIFEST.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
