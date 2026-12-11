# AUDIT_NOTE.md — predicted findings, the review, my rulings, the Gap Account

## 1. Predicted findings (committed before the reviewer saw anything)

*Drafted by Claude on 2026-12-07 for me to confirm; committed before the review was run. If a predicted finding is not raised, that is recorded too.*

| # | I predict the reviewer will find | Why I expect it |
| :--- | :--- | :--- |
| A | **One author everywhere.** Claude wrote the generator, the verifier, the gate, the tests and the evaluation runner, so "independent check" means a different code path, not a different author | Same as JS4's driver's-seat note |
| B | **The approver is not authenticated.** Anyone at the keyboard can type `--approver atharva` | `agent/approve.py` says so itself |
| C | **The rules moved after the trigger.** Gate v1.1 (P8, P9) and verify v1.4 were changed after the run they judge | Logged, but a reviewer may see it as goalpost-moving |
| D | **The recheck shares the parser it checks.** A change in a field `postings.py` does not read (Lever `allLocations`, `workplaceType`, the application form) changes neither hash | JS4 SIGNOFF Not checked #8 |
| E | **Thin numbers.** The 24-hour expiry and the 8-item budget are argued, not measured | APPROVAL.md says "a guess I can defend" |
| F | **The evaluation set is weaker than it looks.** Its categories were assigned by a rule, and its 5 dead rows were all dropped by the filter before liveness mattered | APPROVAL.md results |

**My confirmation (my words, 2026-12-11):** I read A–F on 2026-12-11. I agree with all six—especially A (the same model family wrote and checked everything) and D (the recheck ignores fields postings.py never reads, like application form questions)—and E ended up being the one thing I actually tested later by timing batch 1 at ~25 minutes.

---

## 2. The review

*Added after the review was run.*

**Reviewer:** a fresh Claude (Opus 5.5) subagent on 2026-12-07, reviewing commit `1ce0245`. Prompt: [review/prompt-2026-12-07.md](review/prompt-2026-12-07.md). Report, verbatim: [review/claude-review-2026-12-07.md](review/claude-review-2026-12-07.md) <!-- says: "a hand-edited `proposal.json` can show the human false item details" -->. No classmate or TA has reviewed this yet.

## 3. Findings, checked, and rulings

"Claude's check" means I (Claude) re-read the code or files before writing the row. **"My ruling" is Atharva's: genuine or false positive.** Until it is filled in, the rows are not ruled. **Rulings filled in 2026-12-11. Atharva drafted them; Gemini cleaned up the phrasing, and Atharva reviewed the result** (see `SOURCES.md`).

| # | Finding (severity as given) | Predicted? | Claude's check | What was done | My ruling |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Edited item details in `proposal.json` pass the gate and land in `approved/` (high) | **No** | Confirmed by reading `decide()`: it compared hashes, never the stored items | Test committed first (`3d3ae25`, failing), then fixed: gate v1.2 compares every stored item with the raw rebuild and writes the rebuilt items to `approved/`; `agent.approve` shows the rebuilt items and refuses if the copy differs || genuine – Changing a URL or pay range in `proposal.json` kept the old fingerprint valid until `gate` v1.2 fixed it. |
| 2 | P9 could not fire on the planned trigger; the rule changed in the same commit as the results (medium) | **Yes (C)**, sharper than predicted | Confirmed: `git diff d44f6b1 f7e8c9c -- agent/gate.py` | Admitted in `CONTROLLED_FAILURE.md` ("Corrections after the review"); decisions record `gate_version` from v1.2 || genuine – Changing the P9 rule in the same commit as the test results hid the original setup issue until it was documented in `CONTROLLED_FAILURE.md`. |
| 3 | The "Nov 30 proposal" was built Dec 7 with a simulated creation time and was not labeled (medium) | No | Confirmed: identical to `out/gate-demo/proposal.json` | Labeled (`out/controlled-failure/LABEL.md`); `--created-at` now labels the file; the wording is corrected in `CONTROLLED_FAILURE.md` || genuine – Using a simulated `created-at` date without labeling it made a Dec 7 build look like an older Nov 30 proposal. |
| 4 | Escalation depends on a `--persona` file that is not in the fingerprint (medium) | No | Confirmed: `screen()` clears the item for "US citizen" | **Not fixed.** Putting persona authorization into the scope changes every fingerprint and would void today's recheck. Listed in SIGNOFF Not checked || genuine – Swapping `--persona` changed the gate result without breaking the approval fingerprint, which I reproduced today and left as a stated limit. |
| 5 | Pause did not stop the recheck's network GETs (medium) | No | Confirmed: `gate --recheck` ran `RC.main` before checking `PAUSE` | Fixed: `propose`, `recheck` and `gate --recheck` all refuse while paused; `REGISTER.md` section 2 updated || genuine – `gate --recheck` still made network calls while paused until that path was fixed. |
| 6 | "Code enforces never-rule 6" overstated (medium, judgment) | **Partly (B)** | Agreed on reading: `approve.py` can be driven by any shell process | `REGISTER.md` section 3 now says rule 6 is partly enforced, and why || genuine – Any script can invoke `approve.py`, so calling never-rule 6 fully enforced in code was overstated; `REGISTER.md` now says partly enforced. |
| 7 | The adversarial row is "skipped" by an evaluation-script special case, not by the gate (low–medium) | **Partly (F)** | Confirmed: `evalset.py` holds `board == "synthetic"` | Not changed. Stated here: on a real board, the injected posting would score 1.1 and reach batch 1. Only my review would stop it, so the honest gate figure is 81 of 85 || genuine – The prompt-injection test posting was filtered by a special case in the evaluation harness rather than the gate itself, so 81 of 85 is the accurate count. |
| 8 | Some claim-graph checks are weaker than their claims (low) | No | Confirmed for C2, C12; C9/C11/C15/C17 as described | C2 and C12 strengthened. C9, C11, C15 and C17 left as they are; the reviewer verified their claims by hand || genuine – Several claim-graph checks were looser than the claims they backed; two were tightened and four remain documented as-is. |
| 9 | Screen misses some phrasings; test counts stale (102 vs 107) (low) | No | Confirmed both | Test log, C18 and the packet updated to the current 108. Screen phrasings not widened (none appear in the Dec 7 items, per the reviewer) || genuine – Stale test counts were wrong and the citizenship regex misses alternate phrasings, even though we left the regex scope unchanged. |

**Predicted but not raised:** A (one author for generator and checker, raised only indirectly in 6), D (the recheck is blind to fields the parser does not read) and E (the untimed budget and expiry). I still think D is real: see SIGNOFF Not checked #7.

## 4. The Gap Account: what a reviewer of this kind could never reach

*Drafted by Claude (Opus 5.5) on 2026-12-07.*

This reviewer was the same model family as the author, ran inside the repository, made no network calls, and saw only files.

1. **The world.** It cannot know whether the postings say what the files say, or whether a 200 means the application is open. It said so itself.
2. **My fit and my judgment.** Whether a role suits me, and whether 8 items is honestly one sitting, are facts about me. No file holds them. The 3 keyword-only postings in today's batches can be ruled only by a person who knows what they want.
3. **Whether the yes is mine.** A file reviewer sees an approval line, not who typed it, whether they opened the 8 postings, or how long it took.
4. **Eligibility and law.** Whether a person may hold a citizenship-restricted job, and what each board's terms allow, are not in the repository. Neither reviewer nor author should answer them.
5. **Shared blind spots.** A Claude reviewer shares the author's habits. It did not raise D (parser-blind fields) or question regex screens as a method. What both instances systematically miss, neither will find. Only a reviewer with a different vantage (a classmate, a TA, an employer, or me reading the live page) can.
6. **Authorship.** It noticed the whole history spans about 16 minutes, but it cannot see the conversation in which the work was done, or whether I can explain it. That is checked only by asking me.
