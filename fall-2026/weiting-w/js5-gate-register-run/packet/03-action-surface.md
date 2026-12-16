# 03 — Action-surface map

Every way this agent can affect anything outside its own memory, and what stands in
front of each one.

| # | action | reachable from | what stands in front of it | what the control actually is |
|---|---|---|---|---|
| A1 | write `out/apply_later.md` | `approval/gate.py --run` | P1–P8, all eight | code. The write is inside the `APPROVED` branch and nowhere else |
| A2 | write `out/review_sheet.md` | `tools/review_sheet.py` | nothing | nothing. It is a read-only summary of committed files, and it is the only unguarded write on this list |
| A3 | write `proposal/proposal.json` | `proposal/build.py` | nothing, deliberately | nothing. Building a proposal is not acting on one. A rebuilt proposal has a new fingerprint and therefore no approval, so A1 stays shut |
| A4 | write `approval/approval.json` | `tools/approve.py` | the tool refuses to supply a decision **or a name** | code for the *shape*, me for the *content*. See below |
| A5 | append to `approval/spent.jsonl` | `approval/gate.py --run` | the gate only opens it with `"a"` | **weak.** It is a plain file. Anyone with an editor can rewrite it, and on a fresh clone it does not exist, so P7 starts empty. "Append-only by construction" was the earlier wording and review finding 4 was right to reject it |
| A6 | change a posting's content | nobody | — | nothing can. The captures are read-only inputs and no code in this folder writes to them |
| A7 | reach the network | nobody | nothing in this folder | **absence, not control.** There is no fetch path here. JS4's netguard is not imported by anything in this folder and cannot fire in it; citing it, as the earlier version did, was borrowed enforcement (review finding 4) |
| A8 | apply, email, message, log in | nobody | — | **nothing**. There is no such code, which is not the same as a control. [`REGISTER.md` §3.2](../REGISTER.md) |

## The two rows that matter

**A4.** `tools/approve.py` computes the digests, because a person cannot compute SHA-256
by hand, and refuses to default the decision, because a tool that supplies a decision is
the thing an approval gate exists to prevent. `--decision` is required and must be one of
four words.

Until 2026-12-13 `--approver` carried `default="Weiting Wang"` — the one name on the
allow-list — so P2 was satisfied with nobody typing a name at all. The review's finding
6 pointed out that this made P2 weaker even than the weak fact every document claimed
for it. `--approver` is now required. That buys exactly one thing: "a name on the list
was typed" is now true. It is still a string comparison, and the gate still cannot tell
who typed it. **The approval surface is guarded against malformed approvals and not
against unauthorised ones.**

**A8.** The never-list's most important entries have no enforcement. No code applies, so
nothing can apply, so nothing needs to stop it — and the day someone adds an apply
function, no check in this repository notices. The honest statement is that A8 is
currently unreachable, not that it is guarded.

## What is not on this map

The agent's effect on **me**. A shortlist of four postings, scored and quoted, is an
argument that these four are worth my evening, and I was ready to believe it until a test
told me two of them are in cities I cannot work in. That is an action surface in every
sense that matters and there is no row for it, because I do not know what a control on it
would look like other than the review the gate forces.
[`09 — audit note`](09-audit-note.md) is where this reappears as a gap.

## Links out of this document

- `../REGISTER.md` — contains `A never-list whose second half has no enforcement is
  still worth writing down.`
- `../approval/gate.py` — contains `def _write_downstream`
- `09-audit-note.md` — contains `Gap Account`
