"""Build the held-out labeling worksheet (CONTRACT §8-§9: I label from the same saved responses, before stage 3).

    python -B scripts/labeling_worksheet.py --run live-3

Writes, under out/labeling/ (scripts write only under out/, CONTRACT §6):
  postings.csv        every posting on an approved held-out board: company, title, location, link, and empty
                      columns pass1 (no / check), pass2 (yes / no) and reason for me to fill in
  postings_text/      the saved text of every posting, contact details masked, one file per company, for pass 2
  companies.csv       the 30 held-out companies with the facts from the saved files (recent H-1B filings, the
                      80 Days sponsored titles, the board and my G1 decision) and empty columns verdict and reason
  HOW-TO-LABEL.md     the instructions

No code decision appears anywhere: no rule result, no score, no ordering by relevance (premortem row 16).
"""
import argparse
import csv
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sponsorscout import ats, gates, lca, mask, util  # noqa: E402
from sponsorscout.run import Run  # noqa: E402

HOWTO = """# How to label the held-out set

Label from the posting text and what Jack needs, without running any code. Nothing here shows what SponsorScout
decided. Jack (fictional): F-1 student, graduating 2026-12, needs H-1B sponsorship, wants an entry-level data job.

## Pass 1 — every posting, by title (postings.csv, column `pass1`)
- `no`: the title is clearly not an entry-level data job for Jack (Account Executive, Recruiter, Senior ..., ...).
- `check`: it might be. Anything you're unsure about is `check`.

## Pass 2 — only the `check` rows (column `pass2`, and `reason`)
Open `postings_text/<company>.md`, find the posting by its `posting_id`, and read it. Write:
- `yes` if it qualifies for Jack: an entry-level data role, 2 years of experience or fewer (or none stated), a
  location Jack can work in (not on his excluded list: {excluded}), and no "we don't sponsor" or citizenship /
  clearance requirement;
- `no` otherwise, with the reason in `reason` (title, years, location, sponsorship, other).
Leave `pass2` empty on `no` rows.

## Companies (companies.csv, columns `verdict` and `reason`)
For each of the 30 companies, the verdict it should get, judged by you from the facts on the row and your posting
labels: APPLY-TAILOR, SKIP, NETWORK or MANUAL-CHECK (CONTRACT §3.1).

## When you're done
Save both CSV files (keep them as CSV) and run:
    python -B scripts/build_labels.py --run {run}
It checks every row is filled in and writes heldout_labels.json and its SHA-256.
"""


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args(argv)
    out = ROOT / "out"
    run = Run(out / "runs" / a.run, out, util.Clock())
    proposals = run.read_json("proposals.json")["proposals"]
    companies = [c for c in run.read_json("companies.json")["companies"] if c.get("set") == "heldout"]
    persona = util.read_json(run.path("persona.json"))
    snap = run.read_json("lca_rows.json")
    decisions = gates.valid_decisions(run, proposals)
    dest = out / "labeling"

    post_rows, company_rows, texts = [], [], {}
    for c in companies:
        name = c["company_name"]
        boards = [p for p in proposals if p["company"] == name]
        filings = lca.recent_filings(snap["rows"].get(name, []), snap["newest_decision_date"])
        n_posts = 0
        for p in boards:
            if decisions[gates.board_key(p)]["decision"] != "approve" or not p.get("fetch_ok"):
                continue
            for item in ats.postings(p["ats"], run.read_bytes(p["postings_file"])):
                pid = f"{p['ats']}:{p['slug']}:{item['id']}"
                post_rows.append({"posting_id": pid, "company": name, "title": mask.mask(item["title"]),
                                  "location": item["location"], "posting_url": item["url"],
                                  "pass1": "", "pass2": "", "reason": ""})
                texts.setdefault(name, []).append(
                    f"## {pid}\n\n**{mask.mask(item['title'])}** | {item['location']} | {item['url']}\n\n"
                    f"{mask.mask(item['text'])}\n")
                n_posts += 1
        company_rows.append({
            "company": name, "website": c.get("website", ""),
            "recent_h1b_filings": len(filings), "latest_filing": filings[0]["DECISION_DATE"] if filings else "",
            "80days_sponsored_titles": c.get("top_job_titles_sponsored", ""),
            "boards_and_my_g1": "; ".join(f"{p['board_url']} = {decisions[gates.board_key(p)]['decision']}"
                                          for p in boards) or "no board found",
            "postings_on_approved_boards": n_posts, "verdict": "", "reason": ""})

    def to_csv(rows):
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        return ("\ufeff" + buf.getvalue()).encode("utf-8")       # BOM so Excel opens it as UTF-8

    util.write_bytes(dest / "postings.csv", to_csv(post_rows), out)
    util.write_bytes(dest / "companies.csv", to_csv(company_rows), out)
    for name, parts in texts.items():
        util.write_bytes(dest / "postings_text" / f"{util.company_key(name)}.md",
                         (f"# {name}\n\n" + "\n---\n\n".join(parts)).encode("utf-8"), out)
    util.write_bytes(dest / "HOW-TO-LABEL.md", HOWTO.format(
        excluded=", ".join(persona.get("exclude_posting_location_patterns", [])), run=a.run).encode("utf-8"), out)
    leaks = mask.scan_paths([dest])
    if leaks:
        print(f"contact details found in the worksheet: {leaks[:3]}")
        return 1
    print(f"{len(post_rows)} postings from {len(texts)} companies; {len(company_rows)} companies to give a verdict")
    print(f"worksheet: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
