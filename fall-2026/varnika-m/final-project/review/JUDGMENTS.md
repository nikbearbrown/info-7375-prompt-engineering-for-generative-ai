# Judgments of the review's findings

*Claude Code's judgments and checks were written on 2026-12-20, between 15:45 and 16:00 Eastern, after the review
output was committed unedited (`46dc78b4`). The last column is **Varnika's**, given at about 16:35 Eastern.*

**How Varnika judged, in her words** (typed to Claude Code in chat, 2026-12-20, about 16:35 Eastern): "I read each
finding and Claude Code's supporting checks. I agree that all 10 findings are genuine, while noting that one part of
finding 5 is not supported." Claude Code entered her answers in the column below; she did not recount anything
herself, and the evidence checks are Claude Code's.

How each finding was judged: Claude Code went back to the file and line the reviewer cited and checked the claim against
the records or by running the code. A finding is **genuine** if the check confirmed it, and a **false positive** if
the records contradict it.

| # | Finding (short) | Claude Code's judgment | What Claude Code checked | Response | Varnika |
|---|---|---|---|---|---|
| 1 | 9 of the 11 held-out postings had already been fetched before v4 was written | **genuine** | each held-out key against today's `new_postings` list in `jobs/runs/2026-12-20T200432Z.json`: 2 new, 9 seen (now claim C16) | **corrected the claim**: [eval/PLAN.md](../eval/PLAN.md) Amendment 3; CONTRACT W5; 01, 04, 06, 07, 10; README | **agree**: genuine |
| 2 | Claude Code's own script ran `decide` and `apply` without a terminal | **genuine** | `final/controlled_failure.py` step 4 passes `isatty=lambda: True`; also, `script -q /dev/null python3 -c "import sys; print(sys.stdin.isatty())"` printed `True` from Claude Code's shell (run between 15:45:34 and 15:48:11, the commits on either side; the gate itself was not run this way) | **corrected the claims** (CONTRACT, 06 P3, 08, 10, README, the gate's docstring and its refusal message; the evidence file renamed to `claude-shell-cli-decide-apply-refused.txt`). **Not solved**: see the Gap Account | **agree**: genuine |
| 3 | The trail audit passes a list edited after a genuine apply | **genuine** | `final/trail.py` T4 compared ids only; T5 compared the list's own hash with the re-check | **revised the code**: tests first (`2cd2610d`, failing), then T4 compares every copied field with the proposal, apply logs `written_sha256`, T6 needs it to match (`ba59064d`) | **agree**: genuine |
| 4 | Flag v4 misses "Top Secret" without "active" or "clearance" | **genuine** | `flags.escalation("Must hold Top Secret.")` returned `None` | **revised the code**: v4.1 adds "Top Secret" alone, test first. It flags the same postings as v4 on both fetches (169 of 1,057; 171 of 1,072), so today's proposal is unchanged | **agree**: genuine |
| 5 | H2 "PASS" on the held-out set cannot fail; its FIT was never in front of the approver | **genuine** | `final/evaluate.py`: `lost <= 1` with 1 FIT; the item is in the queue; the label's `asked_at` and commit `0461697b` share the second 15:08:15 Eastern. One part is **not supported**: the redraw could not have picked its item from the failed run, because the seed and rule were fixed | **revised the report** (H2 now says "cannot fail ... not informative"), **corrected the claims** (README, 01, 07, 10), Amendment 3 point 2–3 | **agree**: genuine, and one part is not supported (as noted) |
| 6 | SEEDED records say "Postings Varnika approved", with `seeded: false` | **genuine** | the kept list's `about` text and the gate log of `4-recovery-sandbox` | **revised the script**: every kept sandbox folder (and its `approved/`) gets `SEEDED.txt` saying no person decided; test first. The records still say "Varnika M", because the gate only accepts the approver's name: that limit stays | **agree**: genuine |
| 7 | "Every step matched the prediction" is overstated; C10 does not check the prediction | **genuine** | [PREDICTION.md](../controlled-failure/PREDICTION.md) has no step 3b and names `controlled-failure/sandbox/` | **corrected the claim** (controlled-failure README, 04, FRICTIONAL) and narrowed C10's wording | **agree**: genuine |
| 8 | Today's fetch is called "supervised", but nobody watched it | **genuine** | `packet/07-evidence.md` "Varnika observed no run"; 05 G3 | **corrected the claim** (STRANGER-RUN, a note in CONTRACT) | **agree**: genuine |
| 9 | A committed record holds her macOS user name; the data boundary does not list it | **genuine** (a seam) | `runs/2026-12-20T200432Z/apply-2026-12-20T201517Z.json` lines 3 and 5 | **acknowledged and recorded** in [02-data-boundary.md](../packet/02-data-boundary.md). The record is not edited (it is evidence); whether to remove it before pushing is Varnika's choice | **agree**: genuine |
| 10 | Small mismatches: 18 vs 17 tests first; 08's test count; `FINAL-CHANGES.md` does not exist | **genuine** | the three lines cited | **corrected** (10's driver's-seat row, 08's `tests/` row, `final/gate.py`'s docstring) | **agree**: genuine |

**False positives: none**, in Claude Code's judgment and in Varnika's. One part of finding 5 is not supported, noted in its row.

**The reviewer's notes on the predictions** ([../packet/09-audit-note.md](../packet/09-audit-note.md) section 1): it
found P1 and P2 hold, and P3 right on the order but worse on the size than predicted. Since P1 and P2 were judged
genuine before the review, their claims were corrected too: the README's policy row now says it covers the loop only,
and CONTRACT's "unchanged from JS5" line now says the per-fetch yes was not given today.

**Not reviewed again.** Everything after `3345fb40`, including every fix above, was checked only by the tests (166),
the claims check (16 of 16) and the link check, not by a second review.
