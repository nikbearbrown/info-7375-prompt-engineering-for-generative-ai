"""Print the proposal as something a person can actually judge.

APPROVAL.md section 6 says an honest judgement needs the title, the stated location,
the job family, at least one quoted evidence span, and enough of the body to see
whether the span means what it appears to mean. A list of four links is not that, so
this prints the whole thing, including the two facts the reviewer most needs and would
not otherwise see:

* whether the location gate was ever evaluated for this posting, and
* what the location gate would answer if it were asked.

Run:  python3 -m tools.review_sheet
Writes: out/review_sheet.md (and prints it)
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import js3path  # noqa: F401,E402

from approval import fingerprint as fp  # noqa: E402
from inherited import rule as inherited_rule  # noqa: E402
from jobfilter.corpus import Posting  # noqa: E402

PERSONA = json.loads(
    (ROOT.parent / "js3-filter-tool-score" / "data" / "resume.persona.json").read_text()
)
JS4 = ROOT.parent / "js4-plan-evidence-memory" / "evidence"


def main() -> int:
    proposal_path = ROOT / "proposal" / "proposal.json"
    proposal = json.loads(proposal_path.read_text())
    items = proposal["items"]
    corpus = {p["id"]: p for p in json.loads((JS4 / "corpus.json").read_text())["postings"]}
    decisions = {d["identity"]: d for d in
                 json.loads((JS4 / "decisions.json").read_text())["decisions"]}

    out = [
        "# Review sheet",
        "",
        f"Proposal fingerprint (v1.0 field list): `{fp.fingerprint(items)}`",
        f"Proposal byte digest:                   `{fp.bytes_digest(proposal_path)}`",
        f"Items: **{len(items)}**, attention budget 10 (APPROVAL.md §6)",
        f"Corpus observed at: {proposal['corpus_observed_at']}  —  this is a proposal "
        "about postings as they were on that date, not a claim that they are live now.",
        "",
        "Your four answers, as APPROVAL.md §4 defines them: **approve**, **refuse** "
        "(no), **defer** (not yet), **escalate** (someone else should decide).",
        "",
    ]

    for n, item in enumerate(sorted(items, key=lambda i: -(i["score_total"] or 0)), 1):
        ident = item["identity"]
        d = decisions.get(ident, {})
        posting = corpus.get(ident, {})
        verdict = None
        if posting:
            p = Posting(identity=ident, board=posting["board"],
                        provider=posting["provider"],
                        posting_id=posting["posting_id"], title=posting["title"],
                        location=posting["location"],
                        job_family=posting["job_family"], url=posting["url"],
                        body=posting.get("body"), body_fields=(), raw={})
            verdict = inherited_rule.judge(p.for_rule(), PERSONA)

        loc = (item["location"] or "").casefold()
        would_pass = any(ph in loc for ph in PERSONA["locations_ok"])
        g4_ran = bool(verdict) and verdict.get("gate_failed") in (None, "G4_location")

        hits = (d.get("score") or {}).get("hits") or []
        out += [
            f"## {n}. {item['title']}  —  score {item['score_total']}",
            "",
            f"- board: `{item['board']}`",
            f"- location as the board states it: **{item['location']}**",
            f"- job family: `{item['job_family']}`",
            f"- link: {item['url']}",
            "",
            f"- location gate evaluated for this posting? "
            f"**{'yes' if g4_ran else 'NO'}**"
            + ("" if g4_ran else
               f" — the inherited rule stopped at `{verdict.get('gate_failed')}`"),
            f"- would the location gate pass this location if it were asked? "
            f"**{'yes' if would_pass else 'NO'}**"
            + ("" if would_pass else
               f" — no phrase in the persona's `locations_ok` occurs in "
               f"{item['location']!r}"),
            "",
        ]
        if hits:
            out.append("Evidence the score rests on:")
            out.append("")
            for h in hits[:4]:
                sentence = " ".join(str(h.get("sentence", "")).split())
                out.append(f"- **{h.get('word')}** (+{h.get('points')}, "
                           f"{h.get('signal')}, section `{h.get('section')}`): "
                           f"\"{sentence[:220]}\"")
            out.append("")

        out += [
            "What the agent does **not** know about this posting:",
            "",
            "- whether it is still live (JS4 reported `still_live: insufficient`)",
            "- what it pays (`pay: insufficient`)",
            "- whether it can sponsor work authorization (`work_authorization: "
            "insufficient`)",
            "",
        ]

    out += [
        "---",
        "",
        "## How to answer",
        "",
        "```",
        "python3 -m tools.approve --decision approve  --reason \"...\"",
        "python3 -m tools.approve --decision refuse   --reason \"...\"",
        "python3 -m tools.approve --decision defer    --reason \"...\" "
        "--recheck-after 2026-12-14T12:00:00Z",
        "python3 -m tools.approve --decision escalate --reason \"...\" "
        "--escalate-to \"...\"",
        "```",
        "",
        "Writing a decision does not make it take effect. `approval/gate.py` still has "
        "to evaluate P1–P8 against it.",
        "",
    ]

    text = "\n".join(out) + "\n"
    (ROOT / "out").mkdir(exist_ok=True)
    (ROOT / "out" / "review_sheet.md").write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
