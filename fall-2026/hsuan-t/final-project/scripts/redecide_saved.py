"""Proof that a change to the decide path did not change any evaluation result (D29).

Why it exists: after held-out, the code that decides apply / skip is frozen (D29). A fix there
(audit F7, F17 duplicate skills) is allowed only if it changes no verdict. This script checks
that without calling Claude:
1. plain_text: the current agent/quote_check.plain_text against a copy of the version that ran
   the held-out evaluation, on every posting in the saved full board captures (about 2,200) and
   the 60 labeled ones. A different text in a labeled posting counts as a change; one in an
   unlabeled posting is printed as information (it is what the fix is for, and no evaluation
   number reads it).
2. re-decide: every row of every saved eval run (runs/eval-*/decisions.jsonl) is decided again
   with the current code, from the saved Claude extraction (agent) and the rules extractor
   (baseline), and compared with the verdict saved at the time, field by field.

Usage, from final-project/:  python scripts/redecide_saved.py
Exit 0 = nothing changed; 1 = something changed (listed).
"""

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.baseline import extract_by_rules  # noqa: E402
from agent.boards import ashby, greenhouse  # noqa: E402
from agent.decide import decide  # noqa: E402
from agent.quote_check import bad_quotes, plain_text  # noqa: E402
from eval import data  # noqa: E402

# The plain_text that ran the held-out evaluation (commit 6c70a98), copied here unchanged so the
# comparison does not depend on git history.
_BLOCK = re.compile(r"(?i)<(br|/p|/li|/h[1-6]|/ul|/ol|/div|/tr|/td|/th|/blockquote)[^>]*>")
_TAG = re.compile(r"<[^>]+>")


def old_plain_text(content: str) -> str:
    t = html.unescape(content)
    return html.unescape(_TAG.sub("", _BLOCK.sub("\n", t)))


def all_raw_postings():
    parsers = {"greenhouse": greenhouse, "ashby": ashby}
    for board, ats in data.ATS.items():
        path = data.RAW / f"{board}.json"
        if not path.exists():
            print(f"note: {path.name} not on this machine (gitignored); only the 60 labeled postings are checked")
            continue
        for p in parsers[ats].parse(path.read_bytes()):
            yield f"raw:{board}:{p.id}", p


def _v(v) -> dict:
    return {"label": v.label, "step": v.step, "missing": list(v.missing), "reason": v.reason}


def main() -> int:
    changed = []
    labeled = data.postings(list(data.labels()))
    n_text = 0
    for k, p in list(all_raw_postings()) + list(labeled.items()):
        n_text += 1
        if plain_text(p.content) != old_plain_text(p.content):
            if k.startswith("raw:"):
                print(f"info: plain_text differs in an unlabeled posting: {k} ({p.title})")
            else:
                changed.append(f"plain_text differs in a labeled posting: {k} ({p.title})")
    print(f"plain_text compared on {n_text} postings")

    profile = json.loads((ROOT / "personas" / "aarav-patel.profile.json").read_text())
    resume = json.loads((ROOT / "personas" / "aarav-patel.resume.json").read_text())
    aliases = json.loads((ROOT / "data" / "skill_aliases.json").read_text())
    skills = [k for s in resume["skills"] for k in s["keywords"]]
    n_rows = 0
    for run in sorted((ROOT / "runs").glob("eval-*")):
        for line in (run / "decisions.jsonl").read_text().splitlines():
            row = json.loads(line)
            p = labeled[row["key"]]
            n_rows += 1
            base = _v(decide(p, extract_by_rules(p), profile, skills, aliases))
            if base != row["baseline"]:
                changed.append(f"{run.name} {row['key']} baseline: saved {row['baseline']} now {base}")
            if "extraction" in row:
                agent = _v(decide(p, row["extraction"], profile, skills, aliases))
                if agent != row["agent"]:
                    changed.append(f"{run.name} {row['key']} agent: saved {row['agent']} now {agent}")
                if bad_quotes(row["extraction"], p.content) != row["bad_quotes"]:
                    changed.append(f"{run.name} {row['key']} bad_quotes changed")
    print(f"re-decided {n_rows} saved rows from {len(list((ROOT / 'runs').glob('eval-*')))} eval runs")
    for c in changed:
        print("CHANGED:", c)
    print("result:", "nothing changed" if not changed else f"{len(changed)} changes")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
