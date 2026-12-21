# 05 · Gates

> Drafted by Claude Code (2026-12-20) from the files it links. It restates; it decides nothing. Every link names, in
> a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it.

## The two human gates

| Gate | Who decides | Bound to | Record from live-3 |
|---|---|---|---|
| **G0 Persona** | Akshit, typing in a terminal | the persona file's SHA-256 | [g0.json](../out/runs/live-3/g0.json) <!-- says: "aab8d21ee0836265ea3edc97213e9b83b094e5b9288010f8f47c86dac445f243" --> |
| **G1 Board belongs to company** | Akshit, typing at least 12 characters of the evidence SHA-256 | the board URL plus the saved raw response | [g1_decisions.jsonl](../out/state/g1_decisions.jsonl) <!-- says: "Akshit Verma" --> |

What the approver sees and what approve, refuse and defer mean:
[CONTRACT.md §5](../CONTRACT.md#5-gates-what-a-person-approves-refuses-or-defers) <!-- says: "| G1 Board belongs to company |" -->.

## What makes an approval invalid

The typed SHA-256 doesn't match; the evidence changed on disk after the decision; the decision wasn't made in an
interactive terminal; it refers to another run's evidence; or the persona changed after G0. An invalid approval
counts as no approval ([CONTRACT.md §5](../CONTRACT.md#5-gates-what-a-person-approves-refuses-or-defers) <!-- says: "**An approval is invalid if any of these is true:**" -->).
`python -m sponsorscout approvals --run live-3` lists every board's status: `84 board(s): 84 valid, 0 invalid, 0 pending`.

## Where the gates were tested

- **Evidence edited after approval**, on live data: the controlled failure. The Extend board went INVALID and stage 3 stopped
  with `evidence-mismatch` ([CONTROLLED_FAILURE.md §4](../experiments/CONTROLLED_FAILURE.md#4-what-happened) <!-- says: "84 board(s): 83 valid, 1 invalid, 0 pending" -->).
- **A decision outside a terminal**: refused, and nothing recorded, but tested with fixtures only (TC-39, the
  stage-2 amendment). No live decision was attempted outside a terminal.
- **Re-checking approvals when stage 2 opens again** was not tried on live data; the `approvals` command, which
  runs the same check, was used instead.
- **Unrelated companies refused at G1**, on live data: the LLM alias `fds` for FORMATION DATA SYSTEMS led to a board whose API
  name is "Facility Door Solutions", and the `talent` board for TALENT INC is "Slice Talent Community". Both were
  refused ([proposals.json](../out/runs/live-3/proposals.json) <!-- says: "Facility Door Solutions" -->).

## What the gates cannot check

Who is at the keyboard: code checks that the terminal is interactive, not that Akshit is typing
([CONTRACT.md §5](../CONTRACT.md#5-gates-what-a-person-approves-refuses-or-defers) <!-- says: "**Not checked by code: who is at the keyboard.**" -->).
And G1 records a judgment: a board refused at G1 is lost to the run even if it was the right one (see the audit in
[07 · Evidence](07-evidence.md) <!-- says: "## The unresolved audit" -->).
