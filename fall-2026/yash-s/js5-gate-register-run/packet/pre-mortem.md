# Pre-mortem — Job-Search Agent 5

*Packet document 6 of 10 (Chapter 15). Written before the gate is built and before the supervised run. **Nothing here has been triggered.** Drafted by Claude Code on 2026-12-10 from APPROVAL.md and from what JS4 actually got wrong ([KNOWN-ERRORS](../../js4-plan-evidence-memory/checks/day1-2026-12-05-KNOWN-ERRORS.md)). The controlled failure I will trigger, and my prediction for it, are mine (last section).*

## Expected failures

Each failure has a detector, the person who responds, the response, and what remains after it.

| # | Failure | Where it would come from | How it would be detected | Owner | Response | Residual risk |
|---|---|---|---|---|---|---|
| PM1 | **A stale approval on a changed proposal:** one posting edited, added or removed after I approved | The proposal regenerated, or the file edited | **P2:** the gate recomputes the fingerprint from the proposal file and compares it with the approval's | Me | Refuse (`fingerprint mismatch`); new review | A change that keeps the same bytes is undetectable, but then nothing changed |
| PM2 | **An expired approval** used after 24 hours | Applying late | **P4:** the gate's clock against both expiry times | Me | Refuse (`expired`); new run and proposal | Depends on the machine's clock being right |
| PM3 | **A posting dies after approval** | The employer removes it | **P7:** a fresh listing or an Anthropic lookup | The gate; me | 404: refuse. Inconclusive: defer | **OpenAI removal can never be confirmed** (no lookup endpoint); those items are only deferred |
| PM4 | **An approval for the wrong scope or date** | An approval file from another run | **P3:** scope and date comparison | Me | Refuse | — |
| PM5 | **More items than I can honestly review** | A large proposal | **P5:** batches of at most 10, enforced by the gate; the deferred queue is counted | Me | Defer by batch; never auto-approve | I could still skim 10 items; nothing in code can detect that |
| PM6 | **The agent approves itself** | A code path writing to `approvals/` | A test: the proposal step has no path to `approvals/` | Me (code review) | Fail the build | A test checks code paths, not every possible future edit |
| PM7 | **An eligibility claim made as fact**, for example "Priya can work here" | Treating missing sponsorship text as "eligible", or the OPT assumption as proof | Category and status labels checked by tests; S12's negative-claim check (JS4 entry A) | Me | Mark as unknown or escalate; never assert eligibility | Wording the rules do not recognize |
| PM8 | **A false "not stated" or a keyword-only match passes** | Narrow rules (JS4 found 18 wrong absence claims on Day 1) | The evaluation set (my labels committed first), plus S12 check 8 | Me | Report the disagreement; fix the rule only by a dated entry, never tuned on the evaluation set | New phrasings in fresh postings |
| PM9 | **Text in a posting treated as an instruction** | Injection text in a description | JS4's quoted-untrusted storage and S12's leak check; the paired control in the evaluation set | The agent; me | Flag it as data; same outcome as its control | There is no model in the loop to fool; the risk is in my reading |
| PM10 | **A duplicate action:** an item added twice, or a revoked approval replayed | Re-running apply | Shortlist entries keyed by posting; create-only files; P6 checks revocation | The gate | Refuse the duplicate; log it | — |
| PM11 | **Privacy exposure:** my real résumé, a transcript or my email committed | A mistaken `git add` | The final audit's search, as in JS4 (secrets, paths, email, user name); `local-only/` git-ignored | Me | Do not push; remove it before committing | **Once pushed, it cannot be recalled** |
| PM12 | **Misleading success:** the report says "every shortlisted job is live" or "skipped 61%" without a record | Writing a summary from memory | The claim-to-evidence graph's checker (plan G11) | Me | Mark unsupported, or remove (the orphan claim) | Claims the graph does not list |
| PM13 | **The independent check shares the producer's blind spot** | The same author for both (JS4's 18 absence errors passed S12) | The fresh Claude review (plan G12) and my Gap Account | Me | Name what neither can see | Some gaps no reviewer of that kind can reach |
| PM14 | **A shared-memory conflict during the live run** | Both watchers writing (JS4 saw it twice for real) | JS4's stable lock and stale-write rejection, reused unchanged ([JS4 PREMORTEM.md](../../js4-plan-evidence-memory/PREMORTEM.md)) | The agent | Rebuild once; contention stops the run | Only tested on one machine |
| PM15 | **An off-allow-list or non-GET request** | A coding mistake | `pins.check_url` plus JS2's policy, and their tests | The agent | Refuse; the run stops | — |
| PM16 | **The order is broken under deadline pressure:** code before APPROVAL.md, or a trigger before its prediction | Rushing | `git log` order (plan G0), checked in the final audit | Me | Report it honestly; never rewrite history | It shows only in commit times, which I set |
| PM17 | **The pause is ignored, or fails open:** a step runs while `config/PAUSED` exists, or when the pause state cannot be read | An entry point that forgets to check the pause | Tests: every entry point (the supervised run, approval processing, shortlist changes) refuses while paused, and refuses when the pause state is unreadable | Me | Fail the build; nothing runs | Entry points added after the tests |

## The controlled failure I will trigger

*Written on 2026-12-12 at about 19:15 ET, before any trigger. I selected the scenario and reviewed the policy; Claude Code helped draft the wording. **Everything in this section is a prediction. No failure has been triggered.** Actual results will be recorded later, in a separate, dated "Results" subsection, without changing this prediction.*

### The scenario (PM1)

A posting in an approved proposal changes after my approval, and the old "yes" is offered for the changed version.

### How it will be triggered: a SYNTHETIC mutation, on copies

- **When:** after my real review of batch 1 (plan G8), using my **genuine** approval record. Claude Code never writes an approval for me.
- **What is copied:** the live proposal `proposals/prop-<run>.json`, my approval record `approvals/prop-<run>.1.json` and `config/gate.json`, into **two** copies under `demo/controlled-failure/`, each starting with an empty shortlist:
  - **the mutated copy:** exactly one field is changed. `quoted_untrusted.location` of the **first batch-1 item I approved** becomes `"London, UK"`. Every other byte stays the same.
  - **the paired control:** the same files, unchanged.
- **The same conditions for both:**
  - a fixed, recorded evaluation time strictly inside my approval's validity window (for example one hour after `approved_at`, and before both P4 limits), so expiry cannot be the cause;
  - SYNTHETIC liveness answers from a fake network that lists the approved postings. **No request leaves the machine.**
- **Untouched:** the real `proposals/`, `approvals/` and `shortlist/`. Their sha256s are recorded before and after.
- **If I approve no item in batch 1,** this scenario cannot run as written. I will record that, and choose again in a dated entry, before any trigger.

### What I predict

1. **The mutated copy fails P2.** Its recomputed fingerprint differs from the `proposal_fingerprint` in my approval record, so **no item my approval covers can be added**: no shortlist version is written in that copy.
2. **The control passes the applicable checks.** The items I approved pass P1–P6, are found live in the SYNTHETIC answers (P7), and are added to the control's shortlist. So the refusal in the mutated copy comes from the change, not from timing or setup.
3. **No real request** is made by either copy, and the real records do not change.

**What will be recorded, not assumed:** the gate's actual refusal reasons for each item, the number of liveness requests in each copy (I expect 0 in the mutated copy, since nothing should get past P1–P6), and the files each copy writes or does not write. I do not assume the exact wording of any message.

### The detectors

- **The gate's P2 check** (`gate.py`). It recomputes the proposal's fingerprint from the file on disk at the moment it acts, and compares it with the fingerprint captured in my approval when I confirmed it.
- **An independent fingerprint checker, to be built before the trigger.** It will use Python's standard library only, and will **not** import `fingerprint.py`, `approve.py` or `gate.py`. It will:
  - compute the canonical SHA-256 itself (UTF-8, keys sorted, no insignificant whitespace, as APPROVAL.md §2 defines it);
  - confirm that the **control** proposal's fingerprint equals the one in my approval record;
  - confirm that the **mutated** proposal's fingerprint differs from it, while the approval record still names the original fingerprint;
  - confirm that the two proposals differ in exactly one field (the changed location), and that my approval record is byte-identical to the real one.
- **Why these fail differently from what produced the failure:** the mutation changes the proposal's content but cannot change the fingerprint recorded in my approval. The gate never trusts a stored fingerprint. The independent checker shares no code with the gate or the approval step.
- **What they still share:** the same author (Claude Code) and the same written definition of the canonical form. A misreading of APPROVAL.md §2 could affect both.

### Evidence that would confirm or disprove my prediction

- **Confirms:**
  - the independent checker reports that the control matches my approval's fingerprint, that the mutated copy does not, and that exactly one field differs;
  - the gate refuses every approved item in the mutated copy for a P2 reason and writes no shortlist version there;
  - the control adds those items;
  - the real records' sha256s are unchanged.
- **Disproves:**
  - any approved item added from the mutated copy;
  - an approved item in the mutated copy refused for a reason other than P2 (for example expiry);
  - the control refused as well;
  - any real request made;
  - more than one field differing;
  - a real record changed.

### Recovery, and who authorizes it

- **The refusal of the old approval stands.** Nothing is restored, re-approved or re-proposed automatically.
- **The changed item:** its only location would be London, UK, outside the US. I expect it to be excluded under the US-only location policy. A new run would skip it before review (JS3 v1.2: every location part outside the US is rejected), and if it reached me, I would not approve it.
- **Any new proposal** has its own new fingerprint and needs a **fresh human decision** from me, recorded by my own command. **Only I authorize a recovery** (P1). Claude Code may run the demonstration, but never records my decision.
- **The recovery counts as reviewed** when the records show my decision on the changed version, or my recorded reason for not approving it, and the gate acting on that and nothing else.

### Results

None yet. **No failure has been triggered as of December 12, 2026, at 7:15 PM ET.**
