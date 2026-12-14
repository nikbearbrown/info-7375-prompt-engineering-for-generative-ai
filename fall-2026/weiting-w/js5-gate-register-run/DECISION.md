# DECISION

Four options: ship, narrow, defer, stop. The evidence first, then the decision, then
what each would have meant.

## 1. What the evidence says

| finding | where | what it means for the decision |
|---|---|---|
| 2 of the 4 shortlisted postings are in Stockholm and London; the persona's `locations_ok` is entirely US | `tests/test_findings.py`, `reports/evalset.md` | half the proposal is wrong, on the one attribute the filter has a gate for |
| `G4_location` was evaluated for **none** of them. All four carry empty `gate_evidence` | `reports/evalset.md`, JS4's `decisions.json` | the check exists, is correct, is tested, and never ran |
| the cause is JS3's amendment A1: the inherited rule stops at the first failing gate and A1 overrides the verdict when that gate is `G3_job_family` | `packet/05-gates.md`, `jobfilter/pipeline.py` | not a one-posting accident. Reachable by any posting whose family is outside the allow-list A1 removed, which after A1 is most postings |
| a SEEDED Berlin posting scored **10** and was shortlisted with its location never examined | `reports/fool.md` F3 | confirmed by construction, not only by inference |
| a posting stating plainly that it cannot sponsor a visa was **proposed**, against my own prediction | `reports/evalset.md` E6 | a second attribute the agent does not read at all |
| the corpus contains exactly one real authorization restriction, on a posting gated at the title, so that path has never run on real data | `tests/test_findings.py` | the abstentions in JS4 were right for a reason worse than I thought |
| 14 of 14 review findings judged genuine | `packet/09-audit-note.md` §2 | the documents claimed more than the code did, repeatedly |
| the gate itself does what it says: P1–P8, four outcomes, single use, and it refuses the controlled failure | `tests/`; and `reports/controlled-failure.md` once the supervised run has written it | the approval machinery is not the problem |

Two things are true at once. The gate works. The thing it gates is defective.

## 2. The decision

**NARROW.**

Concretely, and each part is an action rather than an intention:

1. **The four-item proposal is refused at the gate**, with the reason recorded in
   `approval/spent.jsonl`. Not annotated, not approved with a caveat: refused.
2. **A second proposal is built with `--narrow-to-locations-ok`**, which applies the
   location check the pipeline never reached and drops the Stockholm and London
   postings. It is a different proposal with a different fingerprint, so approving it
   is a new decision. APPROVAL.md §4.1 forbids revising a refused proposal into an
   accepted one, and this is what that rule is for.
3. **Scope shrinks to what the evidence covers**: two boards, one capture date, postings
   whose stated location passes `G4` when asked directly. Nothing is claimed about
   liveness, pay, or work authorization — all three remain `insufficient`, and E6 shows
   the third is not merely unmeasured but unread.
4. **The upstream fix is not in this submission.** Repairing A1's override so that `G4`
   runs for every posting is a change to JS3's pipeline, and making it at 22:00 on the
   night a submission is due, without a prediction written first, would break the
   amendment protocol this whole series rests on. It is written down as the next
   amendment with its predicted effect, and it is not pretended to be done.
5. **`location` stays outside the fingerprint at v1.1**, because the controlled failure
   rests on that gap and the ordering claim is checkable. Moving it in is amendment A2,
   scoped and not made.

## 3. Why not the other three

**Ship** would mean approving a four-item list, two of which are in cities the persona
cannot work in, on the strength of a gate that does not look at location. The strongest
argument against shipping is in `packet/08-artifact.md`: `out/apply_later.md` carries no
provenance, so a person opening it later sees four plausible links and nothing about
which checks ran. A caveat in a document nobody opens is not a control.

**Defer** was the closest alternative and is the honest choice if the aim is a correct
agent rather than a correct submission. It would mean fixing A1's override, re-running
the filter over the 452 postings, and seeing what the shortlist looks like when `G4`
actually runs — which might be empty, and an empty shortlist is a result. It is not the
choice because narrowing is available *now*, is verifiable now, and produces a proposal
I would actually act on, whereas deferring produces nothing and the information that
caused the deferral is already recorded.

**Stop** would be right if the defect were in the judgement rather than the plumbing —
if the scoring itself were measuring something that does not exist. It is not: the
scorer finds real signal words in real bodies and quotes them, and three of the four
proposals survive a location check once one is performed. Stopping would also discard a
gate that works.

## 4. One task handed to an agent more readily

Recomputation and cross-checking of things I have already defined. The full argument is
in [`packet/10-transfer-reflection.md`](packet/10-transfer-reflection.md); the short
version is that where I can write the independent check, I can delegate the work, and
this assignment produced four cases where a check I wrote caught an error I made — a
wrong hex digit in JS4, two wrong link citations, a false claim about the corpus
containing no authorization language, and a false claim about `"narrowed"` being
covered.

## 5. One task kept, and practised

Deciding what a check must cover. Also argued in `packet/10`. The evidence that I need
the practice is in this folder: I wrote the coverage limit into APPROVAL.md §3.2 before
any code existed, and then made the same mistake one level up, where `coverage_gaps`
looked at items and not at the proposal. Reachability is not visible in a list of
checks, and a passing test suite does not distinguish a check that works from a check
that never ran.

## 6. The approver's decision

*The decision above is the one the evidence supports and the one I recommend. The
decision that counts is the one recorded in `approval/spent.jsonl` by the gate, and the
sign-off in `SIGNOFF.md` is where the approver says whether they stand behind it.*

**Recorded by the approver:**

- Decision on the four-item proposal: refused (A-0001)
- Decision on the narrowed proposal: approved (A-0002; re-approved as A-0003 to regenerate the report)
- Date: 2026-12-13

Filled in from the gate's own output after the supervised run, not from this paragraph.
