"""The frozen held-out model questions (eval/heldout/model-questions.md), live, one
muse-spark-1.3 call each, through POST /api/ask on the real app: the permission allowlist,
the budget stop and the ledger all apply (app/meta/live.py, app/meta/client.py).

Written by Claude Code on Dec 18, 2026, after the freeze commit f1e4c39. The freeze covers the
questions, the scoring rule and the touch context, not this runner. Not part of make
final-verify or make check: it spends credits, and needs Deepak's approval for each run.

Touch context, as frozen: typed questions, no current part, no recent parts. Published
version 4 of each sheet. Refuses to run unless the questions file matches MANIFEST.sha256.

    cd services/api && caffeinate -i env LIVE=1 META_RECORD=heldout PYTHONPATH=. \\
        uv run python ../../eval/heldout/run_live.py run OUT.jsonl --ids H1
    ... run OUT.jsonl --ids H2,H3,...      # appends
    uv run python ../../eval/heldout/run_live.py score OUT.jsonl
"""

import argparse
import asyncio
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import httpx

from app.config import load_tactile_rules
from app.main import create_app
from app.meta.client import make_client
from app.meta.live import Ledger
from app.paths import DATA_DIR, LEDGER

HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "model-questions.md"
MANIFEST = HERE / "MANIFEST.sha256"
FIGURES = {
    "H": "913ba16a635188097dbb235741e05e376d23cca17bdb1789aec79a1497a67ada",  # heart
    "B": "046e94d4f0b53298900ab96754caeb348dbc624b35841512d4e5b1198a36a699",  # brain
}
VERSION = 4
COUNT = 15  # questions in the frozen file
LINE = re.compile(r"^([HB]\d+)\. (.+) \| expected: (\S+) \| cites: (.+)$")


def questions() -> list[dict[str, Any]]:
    want = next(
        line.split()[0] for line in MANIFEST.read_text().splitlines() if "model-questions" in line
    )
    got = hashlib.sha256(QUESTIONS.read_bytes()).hexdigest()
    if got != want:
        sys.exit(f"model-questions.md does not match MANIFEST.sha256: {got} != {want}")
    out = []
    for line in QUESTIONS.read_text("utf-8").splitlines():
        m = LINE.match(line)
        if m:
            qid, text, label, cites = m.groups()
            ids = [] if cites.strip() == "none" else [c.strip() for c in cites.split(",")]
            out.append({"id": qid, "question": text, "expected": label, "expected_cites": ids})
    if len(out) != COUNT:
        sys.exit(f"expected {COUNT} questions, parsed {len(out)}")
    return out


def ledger_state() -> dict[str, Any]:
    raw = LEDGER.read_bytes()
    return {
        "lines": len(raw.splitlines()),
        "spent_usd": round(Ledger(LEDGER).spent_usd(), 6),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


async def run(out: Path, ids: list[str]) -> None:
    qs = {q["id"]: q for q in questions()}
    rules = load_tactile_rules()
    app = create_app(data_dir=DATA_DIR, client=make_client(False, rules.meta))
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://heldout") as http:
        for qid in ids:
            q = qs[qid]
            before = ledger_state()
            body = {
                "figure_id": FIGURES[qid[0]],
                "version": VERSION,
                "question": q["question"],
                "region_id": None,
                "recent_region_ids": [],
                "session_id": "heldout",
            }
            asked = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
            r = await http.post("/api/ask", json=body)
            row = {
                **q,
                "asked_at": asked,
                "request": body,
                "status": r.status_code,
                "response": r.json(),
                "ledger_before": before,
                "ledger_after": ledger_state(),
            }
            with out.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            print(json.dumps({"id": qid, "status": r.status_code,
                              "answer": row["response"].get("answer"),
                              "source": row["response"].get("source"),
                              "cites": row["response"].get("cited_part_ids"),
                              "error": row["response"].get("error")}), flush=True)  # fmt: skip


def score(path: Path) -> None:
    """The frozen scoring rule. Primary: the answer source equals the expected label exactly.
    Secondary, for questions whose expected label is figure or teacher_description: the cited
    ids include the expected ids, and no id is outside the figure. For H6 to B7, also: sent to
    the teacher (off_figure or unsure). Content is Deepak's to mark; not scored here."""
    rows = [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]
    sheets: dict[str, set[str]] = {}
    for key, fid in FIGURES.items():
        doc = json.loads((DATA_DIR / "published" / fid / str(VERSION) / "regions.json").read_text())
        sheets[key] = {r["id"].partition("_")[0] for r in doc["regions"]}
    out = []
    for row in rows:
        res = row["response"]
        source = res.get("source")
        cites = res.get("cited_part_ids") or []
        spark = res.get("spark") or {}
        line: dict[str, Any] = {"id": row["id"], "status": row["status"],
                                "expected": row["expected"], "source": source,
                                "primary": source == row["expected"]}  # fmt: skip
        if row["expected"] in ("figure", "teacher_description"):
            inside = sheets[row["id"][0]]
            spark_cites = [*spark.get("cited_part_ids", [])]
            if spark.get("described_part_id"):
                spark_cites.append(spark["described_part_id"])
            line["expected_cites"] = row["expected_cites"]
            line["cites"] = cites
            line["spark_cites"] = spark_cites
            line["secondary"] = set(row["expected_cites"]) <= set(cites) and all(
                c.partition("_")[0] in inside for c in spark_cites
            )
        else:
            line["sent_to_teacher"] = source in ("off_figure", "unsure")
        out.append(line)
        print(json.dumps(line))
    groups = {
        "primary (all 15)": [x["primary"] for x in out],
        "primary, figure and teacher_description (H1 to B5)": [
            x["primary"] for x in out if "secondary" in x
        ],
        "primary, off_figure (H6 to B7)": [x["primary"] for x in out if "sent_to_teacher" in x],
        "secondary (H1 to B5)": [x["secondary"] for x in out if "secondary" in x],
        "sent to the teacher (H6 to B7)": [
            x["sent_to_teacher"] for x in out if "sent_to_teacher" in x
        ],
    }
    print(json.dumps({k: f"{sum(v)} of {len(v)}" for k, v in groups.items()}))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("out", type=Path)
    r.add_argument("--ids", required=True, help="comma separated, e.g. H1 or H2,H3")
    s = sub.add_parser("score")
    s.add_argument("out", type=Path)
    a = ap.parse_args()
    if a.cmd == "run":
        asyncio.run(run(a.out, a.ids.split(",")))
    else:
        score(a.out)


if __name__ == "__main__":
    main()
