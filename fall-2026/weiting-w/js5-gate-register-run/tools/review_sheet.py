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
from approval.gate import ATTENTION_BUDGET  # noqa: E402
from proposal.build import _location_passes_g4  # noqa: E402
from inherited import rule as inherited_rule  # noqa: E402
from jobfilter.corpus import Posting  # noqa: E402

PERSONA = json.loads(
    (ROOT.parent / "js3-filter-tool-score" / "data" / "resume.persona.json").read_text()
)
JS4 = ROOT.parent / "js4-plan-evidence-memory" / "evidence"


def main() -> int:
    proposal_path = ROOT / "proposal" / "proposal.json"
    proposal = json.loads(proposal_path.read_text())
    all_items = proposal["items"]

    # --- the attention budget, enforced where attention is actually spent ---------
    #
    # APPROVAL.md section 6.1 said the agent presents the first ten by score, states
    # how many were withheld, and writes the rest as `unreviewed`. A read-only review
    # on 2026-12-13 (finding 5) found that none of that existed: this file presented
    # everything, the only mention of the budget was a cosmetic line, and P8 refuses
    # only *after* tools/approve.py -- that is, after the reviewer has already read the
    # list. The claim "the reviewer never sees a list that is too long to judge" was
    # backwards. P8 remains as the backstop; the budget is enforced here, at the one
    # place a list becomes attention.
    ranked = sorted(all_items, key=lambda i: -(i.get("score_total") or 0))
    items = ranked[:ATTENTION_BUDGET]
    withheld = ranked[ATTENTION_BUDGET:]
    if withheld:
        unreviewed = {
            "written_at": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc).replace(microsecond=0).isoformat(),
            "why": "beyond the attention budget of "
                   f"{ATTENTION_BUDGET} items (APPROVAL.md section 6)",
            "state": "unreviewed",
            "not": "These are not rejected. A count that reports them as rejections "
                   "would be a lie with a number attached.",
            "items": [{"identity": i["identity"], "title": i["title"],
                       "score_total": i.get("score_total")} for i in withheld],
        }
        (ROOT / "out").mkdir(exist_ok=True)
        (ROOT / "out" / "unreviewed.json").write_text(
            json.dumps(unreviewed, indent=2, ensure_ascii=True) + "\n")
    corpus = {p["id"]: p for p in json.loads((JS4 / "corpus.json").read_text())["postings"]}
    decisions = {d["identity"]: d for d in
                 json.loads((JS4 / "decisions.json").read_text())["decisions"]}

    out = [
        "# Review sheet",
        "",
        f"Proposal fingerprint ({fp.FINGERPRINT_VERSION} field list): "
        f"`{fp.fingerprint(all_items, proposal)}`",
        f"Proposal byte digest:                   `{fp.bytes_digest(proposal_path)}`",
        f"Items in the proposal: **{len(all_items)}**. "
        f"Attention budget: **{ATTENTION_BUDGET}** (APPROVAL.md §6). "
        + (f"**{len(withheld)} withheld, written to `out/unreviewed.json` as "
           f"`unreviewed` — not rejected.**"
           if withheld else "Nothing withheld."),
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

        # One copy of the rule, in proposal/build.py, imported rather than restated.
        # Review finding 11: this used to be a third copy, and the copies had drifted.
        would_pass = _location_passes_g4(item["location"])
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
            + ("**unknown** — this posting is not in the captured corpus, so the "
               "question cannot be answered from the record"
               if verdict is None else
               f"**{'yes' if g4_ran else 'NO'}**"
               + ("" if g4_ran else
                  f" — the inherited rule stopped at "
                  f"`{verdict.get('gate_failed')}`")),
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
        "python3 -m tools.approve --approver \"<your name>\" --decision approve  "
        "--reason \"...\"",
        "python3 -m tools.approve --approver \"<your name>\" --decision refuse   "
        "--reason \"...\"",
        "python3 -m tools.approve --approver \"<your name>\" --decision defer    "
        "--reason \"...\" --recheck-after 2026-12-14T12:00:00Z",
        "python3 -m tools.approve --approver \"<your name>\" --decision escalate "
        "--reason \"...\" --escalate-to \"...\"",
        "```",
        "",
        "`--approver` has no default. It had one until 2026-12-13, when a review "
        "(finding 6) pointed out that defaulting it to the single name on the "
        "allow-list meant P2 passed with nobody typing a name at all. These four "
        "lines then printed without it for a few hours, so copying them from this "
        "sheet would have failed — a help text left behind by its own fix.",
        "",
        "Writing a decision does not make it take effect. `approval/gate.py` still has "
        "to evaluate P1–P8 against it. The order matters at the end: `--check` "
        "consumes nothing, `--run` spends the approval, and "
        "`tools.controlled_failure` needs a live one — so approve, `--check`, the "
        "demonstration, then `--run`.",
        "",
    ]

    text = "\n".join(out) + "\n"
    (ROOT / "out").mkdir(exist_ok=True)
    (ROOT / "out" / "review_sheet.md").write_text(text)

    # A stamped copy, so the sheet the reviewer read for *this* proposal survives the
    # next proposal. Without it this file is overwritten when the proposal is rebuilt,
    # and the record of what was read before a refusal is destroyed by the act of
    # building its replacement -- which is the same stale/live problem the controlled
    # failure is about, in the one artifact APPROVAL.md makes a precondition of a
    # decision.
    stamp = fp.short(fp.fingerprint(all_items, proposal))
    stamped = ROOT / "out" / f"review_sheet-{stamp}.md"
    stamped.write_text(text)

    print(text)
    print(f"\nalso written: out/{stamped.name}  "
          f"(the sheet as read for proposal {stamp}, kept so the next proposal does "
          f"not overwrite it)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
