"""Select 60 employers (20 dev, 40 held-out) as SELECTION-RULE.md specifies.

Rules, applied in this order:

1. Input is pinned to ai-jobs commit 5c51503a. The CSV
   data/jobs/2026-10-24/entry-level.csv is read with
   `git -C ~/INFO7375/data/final-project/ai-jobs show 5c51503a:<path>`,
   never from the working tree, and its SHA-256 is printed.
2. Keep US rows only (us == "yes"). Drop rows whose company or title is
   blank after stripping whitespace.
3. Count each company's remaining US postings and put the company in one
   group: "1" (1 posting), "2-5", "6-20" or ">20". Take 24, 18, 13 and 5
   companies from those groups (60 in total).
4. Within each group: sort the companies alphabetically, shuffle them with
   a fresh random.Random(42), and take the first N companies that are not
   in the exclusions list. The exclusions list is an optional --exclude
   CSV with columns company,reason; every row needs a non-blank reason.
   A skipped company is replaced by the next eligible company in that
   group's seed-42 order.
5. One posting per selected company: go through all 60 selected companies
   alphabetically, sort each company's postings by url, and choose one
   with a single random.Random(42) shared across that pass.
6. Split within each group: sort the group's selected companies
   alphabetically, shuffle them with a fresh random.Random(43), and send
   the first 8, 6, 4 and 2 to dev; the rest (16, 12, 9 and 3) are held out.
7. Write dev.csv and heldout.csv (group, company, title, url), ordered by
   group then company, to ~/INFO7375/data/final-project/selection/ (outside
   the repository). Print counts per group and both files' SHA-256.

Standard library only; no network access and no DOL files.
"""

import argparse
import csv
import hashlib
import io
import random
import subprocess
import sys
from pathlib import Path

AI_JOBS = Path.home() / "INFO7375" / "data" / "final-project" / "ai-jobs"
COMMIT = "5c51503a"
CSV_PATH = "data/jobs/2026-10-24/entry-level.csv"
OUT_DIR = Path.home() / "INFO7375" / "data" / "final-project" / "selection"

SELECT_SEED = 42
SPLIT_SEED = 43
# group name, smallest count, largest count, companies to take, dev share
GROUPS = [
    ("1", 1, 1, 24, 8),
    ("2-5", 2, 5, 18, 6),
    ("6-20", 6, 20, 13, 4),
    (">20", 21, None, 5, 2),
]
FIELDS = ["group", "company", "title", "url"]


def read_pinned_csv():
    """Return the pinned CSV bytes from git and their SHA-256."""
    data = subprocess.run(
        ["git", "-C", str(AI_JOBS), "show", f"{COMMIT}:{CSV_PATH}"],
        check=True,
        capture_output=True,
    ).stdout
    return data, hashlib.sha256(data).hexdigest()


def us_postings(data):
    """Return {company: [row, ...]} for US rows with a company and title."""
    by_company = {}
    for row in csv.DictReader(io.StringIO(data.decode("utf-8"))):
        company = row["company"].strip()
        title = row["title"].strip()
        if row["us"] != "yes" or not company or not title:
            continue
        by_company.setdefault(company, []).append(row)
    return by_company


def group_of(count):
    for name, low, high, _, _ in GROUPS:
        if count >= low and (high is None or count <= high):
            return name
    raise ValueError(f"no group for count {count}")


def read_exclusions(path):
    """Return {company: reason} from a company,reason CSV."""
    if path is None:
        return {}
    exclusions = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            company = row["company"].strip()
            reason = row["reason"].strip()
            if not company or not reason:
                raise ValueError(f"exclusion needs company and reason: {row}")
            exclusions[company] = reason
    return exclusions


def select_companies(by_company, exclusions):
    """Return {group: [company, ...]} picked in seed-42 order."""
    members = {name: [] for name, *_ in GROUPS}
    for company, rows in by_company.items():
        members[group_of(len(rows))].append(company)

    selected = {}
    for name, _, _, take, _ in GROUPS:
        order = sorted(members[name])
        random.Random(SELECT_SEED).shuffle(order)
        chosen = []
        for company in order:
            if len(chosen) == take:
                break
            if company in exclusions:
                print(f"excluded [{name}] {company}: {exclusions[company]}")
                continue
            chosen.append(company)
        if len(chosen) < take:
            raise SystemExit(
                f"group {name}: only {len(chosen)} eligible companies, need {take}"
            )
        selected[name] = chosen
    return selected


def choose_postings(by_company, selected):
    """Return {company: row}, one posting each, from one seed-42 pass."""
    rng = random.Random(SELECT_SEED)
    chosen = {}
    for company in sorted(c for group in selected.values() for c in group):
        postings = sorted(by_company[company], key=lambda row: row["url"])
        chosen[company] = rng.choice(postings)
    return chosen


def split(selected):
    """Return (dev, heldout) as {group: [company, ...]} using seed 43."""
    dev, heldout = {}, {}
    for name, _, _, _, dev_share in GROUPS:
        order = sorted(selected[name])
        random.Random(SPLIT_SEED).shuffle(order)
        dev[name] = order[:dev_share]
        heldout[name] = order[dev_share:]
    return dev, heldout


def write_split(path, companies, postings):
    """Write one split file and return its SHA-256."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    for name, *_ in GROUPS:
        for company in sorted(companies[name]):
            row = postings[company]
            writer.writerow(
                {
                    "group": name,
                    "company": company,
                    "title": row["title"].strip(),
                    "url": row["url"],
                }
            )
    data = buffer.getvalue().encode("utf-8")
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--exclude", help="CSV of company,reason to skip")
    args = parser.parse_args(argv)

    data, input_sha = read_pinned_csv()
    print(f"input {COMMIT}:{CSV_PATH}")
    print(f"input sha256 {input_sha}")

    by_company = us_postings(data)
    print(f"US companies with company and title: {len(by_company)}")

    selected = select_companies(by_company, read_exclusions(args.exclude))
    postings = choose_postings(by_company, selected)
    dev, heldout = split(selected)

    print(f"{'group':<6} {'selected':>8} {'dev':>4} {'held-out':>8}")
    for name, *_ in GROUPS:
        print(
            f"{name:<6} {len(selected[name]):>8} {len(dev[name]):>4} "
            f"{len(heldout[name]):>8}"
        )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dev_sha = write_split(OUT_DIR / "dev.csv", dev, postings)
    heldout_sha = write_split(OUT_DIR / "heldout.csv", heldout, postings)
    print(f"dev.csv sha256 {dev_sha}")
    print(f"heldout.csv sha256 {heldout_sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
