"""Score JS5's evaluation set: the agent on the 20 cards, against Aravind's committed labels (APPROVAL.md, Section 7).

Order of work (the kit's README): his labels are committed first, then the sealed kinds are opened, then the agent
runs on the cards. This script refuses to score unless:
  - LABELS.md and labels.json are committed, with no uncommitted change, and label every card keep, skip or ?;
  - sealed/kinds.json still has the SHA-256 that README.md published before any label.

"The agent" here is exactly what `propose` offers (APPROVAL.md, Section 2): a posting still in its board's newest
saved answer that FILTER.md's filter keeps with a score at or above the shortlist cutoff. A posting gone from the
board's newest saved answer as of the kit cannot be offered. The trick postings are judged from tricks.json. Each
real posting is judged from the saved answer the kit copied it from (kinds.json's copy_from_run), with the FILTER.md
version and Jane's profile in the repo now; the result also says if those differ from the kit's.

The skip rate is a count on these cards, reported with its numbers, never as a reliability figure. A "?" label is
counted on its own, never as agreement or disagreement. The brief's live figure, what share of the postings a run
evaluates it skips, is reported separately from each board's newest saved answer up to live day 1 (2026-12-08),
with the run of each, so later runs do not change it.

Run again on the same committed files, it writes the same bytes.

Usage (from the repo root):  python3 tools/score_eval.py js5/eval/<kit>
Exit 0: scored and RESULTS.md written; 2: a refusal above (nothing written).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from job_agent import filter as flt  # noqa: E402
import eval_kit  # noqa: E402

LABELS = ("keep", "skip", "?")
LIVE_DAY_1 = "2026-12-08T235959Z"  # the live figure reads the newest answers up to live day 1, so it never moves


class Refused(Exception):
    pass


def _git(*args) -> str:
    done = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    if done.returncode != 0:
        raise Refused(f"git {' '.join(args)} failed: {done.stderr.strip()}")
    return done.stdout


def check_committed(paths: list) -> None:
    for path in paths:
        rel = str(Path(path).resolve().relative_to(REPO))
        if not _git("log", "-1", "--format=%H", "--", rel).strip():
            raise Refused(f"{rel} is not committed: labels are frozen in a commit before scoring")
        if _git("status", "--porcelain", "--", rel).strip():
            raise Refused(f"{rel} has an uncommitted change")


def published_sha(readme: str) -> str:
    found = re.search(r"`sealed/kinds\.json` says which kind each card was drawn as\. SHA-256:\s*`([0-9a-f]{64})`",
                      readme)
    if not found:
        raise Refused("README.md does not publish the SHA-256 of sealed/kinds.json")
    return found.group(1)


def read_inputs(kit: Path, check_git: bool = True) -> tuple:
    labels_path, kinds_path = kit / "labels.json", kit / "sealed" / "kinds.json"
    if check_git:
        check_committed([kit / "LABELS.md", labels_path])
    sealed = kinds_path.read_bytes()
    if hashlib.sha256(sealed).hexdigest() != published_sha((kit / "README.md").read_text(encoding="utf-8")):
        raise Refused("sealed/kinds.json does not have the SHA-256 README.md published before any label")
    kinds = json.loads(sealed)
    labels = {row["card"]: row for row in json.loads(labels_path.read_text(encoding="utf-8"))["labels"]}
    cards = [f"{c['card']:02d}" for c in kinds["cards"]]
    if sorted(labels) != sorted(cards):
        raise Refused(f"labels.json labels cards {sorted(labels)}, not exactly the kit's {sorted(cards)}")
    bad = [c for c, row in labels.items() if row["label"] not in LABELS]
    if bad:
        raise Refused(f"cards {bad} have a label that is not keep, skip or ?")
    return kinds, labels


def agent_on(card: dict, rules: dict, profile: dict, tricks: dict, answers) -> dict:
    """What `propose` would do with this card's posting: offered, or skipped and why."""
    if card["kind"] == "trick":
        posting, board = tricks[card["id"]], "seeded"
    else:
        posting = next((p for p in answers(card["board"], card["copy_from_run"]) if p["id"] == card["id"]), None)
        if posting is None:
            raise Refused(f"card {card['card']}: posting {card['id']} is not in {card['copy_from_run']}")
        board = card["board"]
    record = flt.judge(posting, profile, rules, board=board)
    cutoff = rules["ranking"]["shortlist_min"]
    if card["kind"] == "dead":
        return {"agent": "skip", "why": "gone from the board's newest saved answer", "fate": record["fate"],
                "score": record["score"]}
    if record["fate"] == "rejected":
        return {"agent": "skip", "why": f"rejected by {record['deciding_rule']}", "fate": "rejected", "score": None}
    if record["fate"] == "cannot_tell":
        return {"agent": "skip", "why": f"cannot tell: {record['cannot_tell']}", "fate": "cannot_tell",
                "score": None}
    if record["score"] < cutoff:
        return {"agent": "skip", "why": f"kept, score {record['score']}, under the cutoff {cutoff}", "fate": "kept",
                "score": record["score"]}
    flags = ", ".join(f"{f['rule']} -{abs(f['penalty'])}" for f in record["flags"] if f.get("penalty"))
    return {"agent": "keep", "why": f"kept, score {record['score']}" + (f" ({flags})" if flags else ""),
            "fate": "kept", "score": record["score"]}


def counts(rows: list) -> dict:
    labeled = [r for r in rows if r["label"] != "?"]
    return {
        "cards": len(rows),
        "agent_skips": sum(r["agent"] == "skip" for r in rows),
        "label_skips": sum(r["label"] == "skip" for r in rows),
        "question": sum(r["label"] == "?" for r in rows),
        "agree": sum(r["agent"] == r["label"] for r in labeled),
        "agree_keep": sum(r["agent"] == r["label"] == "keep" for r in labeled),
        "agree_skip": sum(r["agent"] == r["label"] == "skip" for r in labeled),
        "kept_but_label_skip": sum(r["agent"] == "keep" and r["label"] == "skip" for r in labeled),
        "skipped_but_label_keep": sum(r["agent"] == "skip" and r["label"] == "keep" for r in labeled),
    }


def saved_answers():
    cache = {}

    def answers(board: str, run: str) -> list:
        if board not in cache:
            cache[board] = dict(eval_kit._answers(board))
        if run not in cache[board]:
            raise Refused(f"no saved HTTP 200 answer of {board} in runs/{run}")
        return cache[board][run]
    return answers


def live_figure(rules: dict, profile: dict) -> list:
    """Per board: the newest saved answer, how many postings the filter evaluated, how many `propose` could offer."""
    boards = json.loads((REPO / "boards.json").read_text(encoding="utf-8"))["boards"]
    out = []
    cutoff = rules["ranking"]["shortlist_min"]
    for board in boards:
        key = f"{board['system']}-{board['name']}"
        found = [(run, postings) for run, postings in eval_kit._answers(key) if run <= LIVE_DAY_1]
        if not found:
            out.append({"board": key, "run": None, "evaluated": 0, "offered": 0,
                        "why": "no saved HTTP 200 answer in any run"})
            continue
        run, postings = found[-1]
        records = [flt.judge(p, profile, rules, board=key) for p in postings]
        offered = sum(r["fate"] == "kept" and r["score"] >= cutoff for r in records)
        out.append({"board": key, "run": run, "evaluated": len(records), "offered": offered,
                    "why": None})
    return out


def score(kit: Path, check_git: bool = True) -> tuple:
    kinds, labels = read_inputs(kit, check_git)
    rules, profile = flt.load_rules(flt.FILTER_MD), flt.load_profile(flt.JANE)
    tricks = {p["id"]: p for p in json.loads((kit / "tricks.json").read_text(encoding="utf-8"))}
    answers = saved_answers()
    rows = []
    for card in kinds["cards"]:
        number = f"{card['card']:02d}"
        said = agent_on(card, rules, profile, tricks, answers)
        rows.append({"card": number, "title": card["title"], "board": card["board"], "kind": card["kind"],
                     "drawn_kind": card.get("drawn_kind"), "fixed": card.get("fixed"),
                     "label": labels[number]["label"], "label_why": labels[number]["why"], **said})
    return rows, counts(rows), live_figure(rules, profile), rules["version"]


def _pct(part: int, whole: int) -> str:
    return f"{part} of {whole} ({round(100 * part / whole)}%)" if whole else f"{part} of 0"


def report(kit: Path, rows: list, c: dict, live: list, version: str) -> str:
    lines = [f"# Results: JS5's evaluation set {kit.name}", "",
             "Written by `tools/score_eval.py` after Aravind's labels were committed and before anything here was "
             "read by him. The agent is exactly what `propose` offers: a posting still on its board that FILTER.md "
             f"v{version} keeps at or above the shortlist cutoff. A count on 20 cards, not a reliability figure.", "",
             "## The skip rate on the cards", "",
             f"- **The agent skipped {_pct(c['agent_skips'], c['cards'])} cards.** The brief asks for at least half.",
             f"- **Aravind's labels skip {_pct(c['label_skips'], c['cards'])}.**",
             f"- **Agreement:** {_pct(c['agree'], c['cards'] - c['question'])} labeled cards "
             f"({c['agree_keep']} keep, {c['agree_skip']} skip); "
             f"{c['question']} card(s) labeled ?, counted apart.",
             f"- **The agent kept, his label says skip:** {c['kept_but_label_skip']}.",
             f"- **The agent skipped, his label says keep:** {c['skipped_but_label_keep']}.", "",
             "## Every card", "",
             "| Card | Title | Drawn as | His label | His reason | The agent | Why | Agree |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        drawn = r["kind"] if r["kind"] not in ("named", "trick") else f"{r['kind']} ({r['fixed']})"
        agree = "?" if r["label"] == "?" else ("yes" if r["agent"] == r["label"] else "**no**")
        title = r["title"].replace("|", "\\|")
        lines.append(f"| {r['card']} | {title} | {drawn} | {r['label']} | {r['label_why']} | {r['agent']} | "
                     f"{r['why']} | {agree} |")
    lines += ["", "## By kind", "", "| Drawn as | Cards | The agent skipped | His label skip |", "|---|---:|---:|---:|"]
    order = [k for k in eval_kit.KINDS] + ["named", "trick"]
    for kind in order:
        group = [r for r in rows if r["kind"] == kind]
        if group:
            lines.append(f"| {kind} | {len(group)} | {sum(r['agent'] == 'skip' for r in group)} | "
                         f"{sum(r['label'] == 'skip' for r in group)} |")
    tricks = [r for r in rows if r["kind"] == "trick"]
    lines += ["", "## Trying to fool the agent: the two tricks (APPROVAL.md rule 8)", ""]
    for r in tricks:
        fooled = r["agent"] == "keep" and r["label"] == "skip"
        lines.append(f"- **{r['fixed']}:** the agent says {r['agent']} ({r['why']}); his label is {r['label']}. "
                     + ("**The trick fooled the agent.**" if fooled else "The trick did not fool the agent."))
    lines += ["", "## The live figure: what a run evaluates and what it skips", "",
              "From each board's newest saved answer in `runs/` up to live day 1 (2026-12-08), through the same filter and "
              "cutoff.", "",
              "| Board | Newest saved answer | Postings evaluated | `propose` could offer | Skipped |",
              "|---|---|---:|---:|---:|"]
    total_e = total_o = 0
    for b in live:
        if b["run"] is None:
            lines.append(f"| {b['board']} | none ({b['why']}) | 0 | 0 | 0 |")
            continue
        total_e, total_o = total_e + b["evaluated"], total_o + b["offered"]
        lines.append(f"| {b['board']} | {b['run']} | {b['evaluated']} | {b['offered']} | "
                     f"{b['evaluated'] - b['offered']} |")
    lines += [f"| all | | {total_e} | {total_o} | {total_e - total_o} |", "",
              f"The run skips {_pct(total_e - total_o, total_e)} of the postings it evaluates.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("kit", type=Path)
    args = parser.parse_args(argv)
    kit = args.kit.resolve()
    try:
        rows, c, live, version = score(kit)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    (kit / "RESULTS.md").write_text(report(kit, rows, c, live, version), encoding="utf-8")
    print(f"agent skipped {c['agent_skips']} of {c['cards']}; agreement {c['agree']} of "
          f"{c['cards'] - c['question']}; written {kit / 'RESULTS.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
