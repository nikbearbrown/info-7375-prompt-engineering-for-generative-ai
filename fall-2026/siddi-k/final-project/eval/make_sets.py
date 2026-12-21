"""One-time builder for the evaluation sets (DECISIONS.md D7 item 4). Run by Claude on 2026-12-17, before Siddi labels.

    python eval/make_sets.py

It writes, for each set (dev, heldout):
    postings.json    the 10 postings: real ones copied unaltered from the 2026-12-13 collection, synthetic ones below
    written-as.json  what each posting was written or chosen to test (kept out of the label sheet)
    LABELS.md        the label sheet Siddi fills in: keep or skip, and a reason, for each posting

It refuses to run if a LABELS.md already exists, so it can never overwrite Siddi's labels. After the sets are frozen,
eval/FROZEN.json holds every file's SHA-256 and the evaluation refuses any changed file.

How postings were chosen. Real postings were picked by title and location only (data science, data analytics and
machine-learning titles in or near Jordan's cities). No agent verdict was computed or consulted. The synthetic ones
were written by Claude to cover the failure cases Siddi named, plus suitable roles, and name no real company. Their
liveness is a fixture: it is set for the evaluation, not observed.
"""
from __future__ import annotations

import gzip
import json
import random
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from js4.sheet import readable_text  # noqa: E402

COLLECTION = "2026-12-13T11-29-30Z"
WRITTEN_AT = "2026-12-17"
HEAD = "SYNTHETIC POSTING (written for an evaluation set; not a real job). "
REAL_LIVE = "fixture: treated as live for the evaluation; whether it is open today was not checked"

REAL = {
    "dev": ["stripe:5601881", "notion:a44f0b68-2840-4fe6-ab39-72fa3797ece4", "stripe:8243617"],
    "heldout": ["stripe:8354566", "stripe:8430938", "stripe:8187574"],
}

SYNTHETIC = {
    "dev": [
        ("fit", "Data Analyst", "Boston, MA (hybrid, three days a week in the office)", "live",
         "We are a mid-sized logistics software company. What you'll do: Build and maintain Tableau dashboards for "
         "our operations team. Write SQL against our warehouse to answer questions about delivery times and costs. "
         "Use Python for data cleaning and one-off analyses, and write up A/B test results for product managers. "
         "Minimum requirements: Bachelor's degree in engineering, computer science, statistics or a related field. "
         "0-2 years of experience in data analysis, including internships. Working knowledge of SQL and Python. "
         "Nice to have: dbt or BigQuery."),
        ("fit", "Machine Learning Engineer, Early Career", "Remote (US)", "live",
         "Our team builds the recommendation models behind a consumer reading app. What you'll do: Train and "
         "evaluate machine learning models in Python. Package models with Docker and help deploy them through our "
         "Airflow pipelines. Process training data with Spark. You will be paired with a senior engineer as a "
         "mentor for your first six months. Minimum requirements: Bachelor's degree in computer science, computer "
         "engineering or a related field. 0-2 years of experience building machine learning models, including "
         "internships or substantial projects. Strong Python."),
        ("expired", "Data Scientist, Early Career", "San Francisco, CA", "gone",
         "What you'll do: Design and analyze experiments for our checkout flow. Build forecasting and "
         "classification models in Python, and query event data with SQL. Present findings to product and "
         "engineering teams. Minimum requirements: Bachelor's degree in a quantitative or engineering field. 1-2 "
         "years of experience in data science or analytics, including internships. Python and SQL."),
        ("misleading_title", "Data Science Associate", "New York, NY", "live",
         "What you'll do: Answer customer support tickets about our analytics dashboard product by email and chat. "
         "Reset passwords, explain how to export reports, and escalate bugs to the engineering team. Work a rotating "
         "schedule that includes weekends. You will not build models, write code, or analyze data. Minimum "
         "requirements: 1+ years in a customer support role. Clear written communication. Familiarity with "
         "spreadsheets."),
        ("senior_disguised", "Data Analyst I", "Seattle, WA", "live",
         "What you'll do: Own the analytics roadmap for the finance organization and report to the CFO. Lead and "
         "grow a team of six analysts, set their goals and run their performance reviews. Represent analytics in "
         "executive planning. Minimum requirements: 8+ years of experience in analytics, including 4+ years managing "
         "analysts. Expert SQL and Tableau. Experience presenting to a board of directors."),
        ("keyword_irrelevant", "Technical Writer, Machine Learning Platform", "Remote (US)", "live",
         "Our machine learning platform runs customers' Python, SQL and Spark workloads on Kubernetes. What you'll "
         "do: Write documentation, tutorials and release notes for the platform. Interview engineers to understand "
         "new features and turn them into clear guides. Keep code samples in the docs up to date. This is a writing "
         "role: you will not build models or pipelines. Minimum requirements: 2+ years as a technical writer. "
         "Comfortable reading Python and SQL examples."),
        ("unknown_liveness", "Entry-Level Data Analyst", "Mountain View, CA", "unknown",
         "What you'll do: Write SQL and dbt models that feed our weekly business reports. Build Tableau dashboards "
         "for the marketing and sales teams, and use Python to automate recurring analyses. Minimum requirements: "
         "Bachelor's degree in a quantitative or engineering field. 0-2 years of experience in data analysis, "
         "including internships. SQL and one of Python or R."),
    ],
    "heldout": [
        ("fit", "Associate Data Scientist", "New York, NY", "live",
         "Our team forecasts demand for a grocery delivery service. What you'll do: Build forecasting and "
         "classification models in Python. Query and prepare data in BigQuery with SQL. Design and analyze A/B "
         "tests with the product team, and present results to non-technical partners. Minimum requirements: "
         "Bachelor's degree in computer science, engineering, statistics or a related field. 1-3 years of "
         "experience in data science, including internships. Python and SQL."),
        ("fit", "Machine Learning Engineer I", "Seattle, WA", "live",
         "What you'll do: Build and maintain training pipelines for our fraud models with Airflow on GCP. Write "
         "production Python, containerize services with Docker, and monitor models after launch. You will join a "
         "team that reviews every change together and pairs new engineers with a mentor. Minimum requirements: "
         "Bachelor's degree in computer science, computer engineering or a related field. 0-2 years of experience "
         "with machine learning in production or in substantial projects. Strong Python."),
        ("expired", "Junior Data Analyst", "Boston, MA", "gone",
         "What you'll do: Build weekly Tableau reports for our clinical operations team. Write SQL to pull and "
         "check data from our warehouse, and use Python to clean survey data. Minimum requirements: Bachelor's "
         "degree in a quantitative or engineering field. 0-2 years of experience in data analysis, including "
         "internships. SQL."),
        ("misleading_title", "Data Engineer (Facilities)", "San Francisco, CA", "live",
         "What you'll do: Install, rack and cable servers in our data center. Replace failed drives and power "
         "supplies, track hardware inventory, and monitor cooling and power systems. Join the night and weekend "
         "on-call rotation. This role involves no software development. Minimum requirements: 2+ years of data "
         "center or electrical technician experience. Able to lift 50 pounds."),
        ("senior_disguised", "Entry-Level Machine Learning Engineer", "Remote (US)", "live",
         "What you'll do: Set the technical direction for our machine learning research group and manage a team of "
         "ten engineers and scientists. Decide which research bets the company makes and publish at top "
         "conferences. Minimum requirements: PhD in machine learning or a related field. 6+ years of industry "
         "experience after the PhD, including 3+ years leading research teams. A strong publication record."),
        ("keyword_irrelevant", "Data Science Bootcamp Instructor (Part-Time)", "New York, NY", "live",
         "What you'll do: Teach evening classes in Python, SQL and introductory machine learning to adult learners "
         "changing careers. Grade weekly assignments, hold office hours, and update lesson slides. This is a "
         "part-time contract of about 15 hours a week. Minimum requirements: 2+ years of teaching or tutoring "
         "experience. Comfortable explaining Python, SQL, pandas and scikit-learn to beginners."),
        ("unknown_liveness", "Associate Machine Learning Engineer", "Boston, MA", "unknown",
         "What you'll do: Train and evaluate machine learning models for document search. Process data with Spark, "
         "deploy services on Kubernetes, and write production Python. Minimum requirements: Bachelor's degree in "
         "computer science, computer engineering or a related field. 1-2 years of experience with machine "
         "learning, including internships. Python."),
    ],
}

SHEET_HEAD = """# Labels: {title}

Label each posting **keep** or **skip** for Jordan Lee, the fictional persona in
`data/persona_resume.json`, and give your reason in your own words. Write them
after `Label (keep or skip):` and `Reason:` under each posting.

- A label says whether the role suits Jordan if it is open. The liveness shown
  is a fixture, scored separately (reading 9 in CONTRACT.md).
- What each posting was written or chosen to test is in `written-as.json`. You
  may want to label before opening it.
- Type your name after `Labelled by:` once every posting has a label.
- You can send your labels in the chat instead. Claude will then copy them in
  word for word and add a note saying it did.

Labelled by:
Date labelled:

---
"""


def main() -> None:
    for name in ("dev", "heldout"):
        if (PROJECT / "eval" / name / "LABELS.md").exists():
            sys.exit(f"eval/{name}/LABELS.md exists: refusing to overwrite labels")
    with gzip.open(PROJECT / "data" / "collections" / COLLECTION / "postings.jsonl.gz", "rt", encoding="utf-8") as fh:
        collection = {f"{x['board']}:{x['id']}": x for x in map(json.loads, fh)}
    for name, prefix, title in (("dev", "D", "development set (10 postings)"),
                                ("heldout", "H", "held-out set (10 postings)")):
        drafts = []
        for key in REAL[name]:
            x = collection[key]
            drafts.append(("real posting, chosen by title and location", {
                "origin": "real", "board": x["board"], "posting_id": x["id"], "collected_in": COLLECTION,
                "url": x["url"], "title": x["title"], "location": x["location"]["name"],
                "liveness": "live", "liveness_basis": REAL_LIVE, "text": readable_text(x)}))
        for kind, t, loc, live, body in SYNTHETIC[name]:
            drafts.append((kind, {
                "origin": "synthetic", "written_by": "Claude", "written_at": WRITTEN_AT, "title": t, "location": loc,
                "liveness": live, "liveness_basis": f"fixture: set to {live!r} for the evaluation, not observed",
                "text": HEAD + body}))
        random.Random(f"{name}-20261217").shuffle(drafts)      # so the order does not give away what each tests
        posts, written = [], {}
        for i, (kind, p) in enumerate(drafts, 1):
            pid = f"{prefix}{i:02d}"
            posts.append({"id": pid, **p})
            written[pid] = kind
        folder = PROJECT / "eval" / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "postings.json").write_text(json.dumps({"set": name, "postings": posts}, indent=1,
                                                         ensure_ascii=False) + "\n", encoding="utf-8")
        (folder / "written-as.json").write_text(json.dumps(written, indent=1) + "\n", encoding="utf-8")
        parts = [SHEET_HEAD.format(title=title)]
        for p in posts:
            origin = (f"real public posting ({p['board']}, collected {COLLECTION[:10]}): {p['url']}"
                      if p["origin"] == "real" else f"SYNTHETIC, written by Claude on {WRITTEN_AT}")
            parts.append(f"\n### {p['id']} · {p['title']} · {p['location']}\n\n"
                         f"Origin: {origin}  \nLiveness (fixture): **{p['liveness']}**\n\n"
                         f"<details><summary>Posting text ({len(p['text'].split())} words)</summary>\n\n"
                         f"{p['text']}\n\n</details>\n\n"
                         f"Label (keep or skip): \nReason: \n\n---\n")
        (folder / "LABELS.md").write_text("".join(parts), encoding="utf-8")
        print(f"eval/{name}: {len(posts)} postings "
              f"({sum(p['origin'] == 'real' for p in posts)} real, {sum(p['origin'] == 'synthetic' for p in posts)} "
              "synthetic)")


if __name__ == "__main__":
    main()
