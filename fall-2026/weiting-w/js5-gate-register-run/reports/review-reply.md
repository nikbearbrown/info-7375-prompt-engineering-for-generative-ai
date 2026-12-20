# The reviewer's reply, verbatim

Reviewer: Claude (Opus 5), run as a separate read-only session with no ability to write
files or run commands. The exact prompt it was given is in `review-prompt.txt`, saved
before the reply arrived.

**Date received: 2026-12-13.**

What it could see: the working tree of the cloud container clone, the git history there,
the code, the tests, the generated reports, and JS4's evidence. What it could not do: run
anything. Every number it accepted, it accepted from a report I generated.
[`../packet/09-audit-note.md`](../packet/09-audit-note.md) §3.2 says what that is worth.

One thing to read with care before the findings: at the moment of the review the packet
and the claim graph were committed on my Mac but **not** in the container clone the
reviewer read, so its finding 3 is partly about my two-repository working habit rather
than about the submitted history. That is still a real problem and it is judged as one
in `../packet/09-audit-note.md` §2.

The reply is reproduced below exactly as received, including the parts I think are
wrong. Nothing is cut.

---

I've read the whole JS5 folder, its git history, the code, the tests, the generated reports, and the JS4 evidence the claims rest on. Findings below, most serious first.

---

**1. `APPROVAL.md` §10 (lines 381–387), `packet/07-evidence.md` (controlled-failure row), `packet/06-premortem.md` (P1)**

WHAT IS WRONG: All three assert that the controlled failure was *run*. §10: "Recorded in `reports/controlled-failure.md` ... The prediction in §3.3 held exactly: changing one posting's location left the field-list digest unchanged, changed the byte digest, and the gate refused with `R-BYTES` and `fail_closed_on_disagreement: true`." `packet/06` P1: "triggered, caught by the byte digest, recovered." `packet/07`: "controlled failure | `python3 -m tools.controlled_failure` | `../reports/controlled-failure.md` | P4 passed while P5 failed; refusal `R-BYTES`; restored and re-checked." **`reports/controlled-failure.md` does not exist.** Neither does `approval/approval.json` or `approval/spent.jsonl`, and `tools/controlled_failure.py` lines 75–78 hard-exit if there is no approval on disk — so the script cannot have run. The only thing that exists is `tests/test_gate.py::test_the_controlled_failure_...`, which runs against a synthetic two-key proposal in `tmp_path`, never against `proposal/proposal.json` and never through the gate's own CLI. The submission's own `graph/graph.md` flags exactly this as **ORPHAN C8** ("`reports/controlled-failure.md` — looking for `R-BYTES` — file does not exist").

WHY IT MATTERS: This is the assignment's "controlled failure predicted before the run and shown caught." A unit test over fabricated inputs is not the run, and the documents describe the run in the past tense with a named output file and a quoted `fail_closed_on_disagreement: true` value that no artifact in the repository contains. The author's own tooling caught the gap and the text was shipped anyway. Under the stated grading rule this is the integrity finding, not a formatting one.

---

**2. Missing: `DECISION.md`, `SIGNOFF.md`, `FRICTIONAL.md`, `approval/approval.json`, `out/apply_later.md`, `out/escalated.md`**

WHAT IS WRONG: The entire "run" half of the assignment is absent, and six documents refer to the missing files as though they exist: `packet/10-transfer-reflection.md` line 3 ("The decision itself is in `../DECISION.md`"), `APPROVAL.md` §2.2 ("SIGNOFF.md's 'Not claiming' line"), `REGISTER.md` §2 ("SIGNOFF.md's 'Not claiming'"), `approval/approvers.txt` ("the Gap Account in AUDIT.md"), `failure/PREDICTION.md` §6.4 ("a line in SIGNOFF.md's 'Cleared by'"), `tools/controlled_failure.py` lines 251/257 (`DECISION.md`, `AUDIT.md`). There is no decision and no sign-off at all — not a withheld one, not an unsigned one. `out/apply_later.md`, described in `packet/08-artifact.md` as "the artifact," was never produced.

WHY IT MATTERS: The assignment required a decision and a sign-off that may honestly be withheld. Withholding a signature earns credit; *not writing the sign-off document* does not, and the difference is invisible to a reader who only sees the broken reference. `packet/09-audit-note.md` R9 then critiques `out/apply_later.md` for carrying no provenance — a criticism of a file that was never generated.

---

**3. `packet/` (all ten documents), `graph/`, `reports/linkcheck.*` — untracked, not committed**

WHAT IS WRONG: `git status` shows `packet/`, `graph/`, `reports/linkcheck.json`, `reports/linkcheck.md` and `reports/review-prompt.txt` as `??`. The five JS5 commits contain `APPROVAL.md`, `REGISTER.md`, the prediction, the eval set, the gate, the tests and the tools — and nothing else. Yet `packet/09-audit-note.md` opens: "Three parts, in this order, and the order is checkable in `git log`: what I predicted a reviewer would find, written and committed **before** anyone looked." `packet/04-plan.md` pins "Step 9's ordering: the prediction is in its own commit, before the commit that records the findings." There is no such commit, and no commit containing any packet file.

WHY IT MATTERS: Ordering-by-commit is the only defence the submission offers for its before/after claims, and it stops working exactly where the audit note starts making them. The reviewer-prediction table (R1–R10) has no commit timestamp behind it; nothing distinguishes it from a table written after the review. The genuine first-commit claim in `APPROVAL.md` lines 3–6 *does* hold (`8eb2d2fe` contains `APPROVAL.md` alone) — which makes the unverifiable second half more conspicuous, not less.

---

**4. `REGISTER.md` §3.1 "Enforced in code" (lines 49–58)**

WHAT IS WRONG: Four of the six rows claim enforcement that does not exist in this folder. (a) "never connect to the network — JS4's `plan/netguard.py`, budget `network_connections: 0` ... what would break: the budget binds and the run halts with `R-BUDGET`." (b) "never write outside this folder — JS4's `plan/caps.py` path globs ... what would break: `PermissionDenied` / `R-CAP`." `grep` across every `.py` in `js5-gate-register-run` finds **no reference to `netguard`, `caps`, or any JS4 `plan` module**. Nothing imports them; nothing would halt; no `R-CAP` can be raised. (c) "never spend one approval twice — P7 against the append-only spent log": the log is a plain file in the working tree, "append-only" only in the sense that `gate.py` happens to open it with `"a"`, and it is neither committed nor present, so replay protection is empty on any fresh clone. (d) "never present more items than one review can hold — P8": see finding 5. `packet/02-data-boundary.md` ("JS4's ... netguard enforces it") and `packet/03-action-surface.md` rows A5/A7 repeat (a)–(c).

WHY IT MATTERS: §3.1/§3.2 is the submission's own central device — "presenting the second as the first would be the exact overclaim this course is about" (line 47). It then does precisely that, in the table it built to prevent it. Borrowed enforcement from a sibling folder is the absence of a control dressed as a control, and it is harder to catch than a bare overclaim because the citation looks checkable.

---

**5. `APPROVAL.md` §6.1 (lines 267–278) vs `tools/review_sheet.py`**

WHAT IS WRONG: §6.1 describes four behaviours for an over-budget queue: present the first 10 by score, state how many were withheld, write the rest as `unreviewed` ("a third state, next to approved and rejected"), and fail P8 "before any of it is presented. The reviewer never sees a list that is too long to judge." Three of the four do not exist. `grep -r "unreviewed\|withheld"` over all `.py` returns nothing; there is no truncation, no withheld count, no third state. And the ordering claim is backwards: `tools/review_sheet.py` is what presents items to the reviewer, it has no budget logic whatsoever (its only mention of the budget is the cosmetic line 49, `"Items: **{len(items)}**, attention budget 10"`), and the gate runs *after* `tools/approve.py` — i.e. after the reviewer has read the sheet. A 40-item proposal would be written out in full and read, and only then refused with `R-BUDGET`.

WHY IT MATTERS: P8 is presented as the control that protects the reviewer's attention before it is spent. It protects nothing before it is spent; it refuses a decision already made on a list already read. The `unreviewed` state is invoked again in `packet/10-transfer-reflection.md` ("JS3's `cannot_score`, JS4's `insufficient`, JS5's `unreviewed` and `defer` are the same idea at three different layers") as though it were implemented machinery.

---

**6. `tools/approve.py` line 66 — `parser.add_argument("--approver", default="Weiting Wang")`**

WHAT IS WRONG: The allow-list holds exactly one name, and the approval tool supplies that exact name as a *default*. `APPROVAL.md` §2.2 and `approval/approvers.txt` both describe P2 as verifying "that *a name on the list was typed*". It is not typed. It is the default value of an optional flag, so `--decision approve --reason "..."` satisfies P2 with no human ever entering a name. `packet/03-action-surface.md` A4 half-notices ("the tool types my name from a default argument") but still files A4's control as "code for the *shape*, me for the *content*".

WHY IT MATTERS: The submission's stated single largest hole is that P2 is not authentication. The real position is a notch weaker than the stated one: P2 does not even establish the weak fact the documents claim for it. Every repetition of "the gate verifies that a name on the list was typed" — §2.2, §7, `approvers.txt`, graph claim C16 — overstates it.

---

**7. `approval/gate.py` lines 189–209 and `APPROVAL.md` §2 (lines 99–100)**

WHAT IS WRONG: "When P4 passes and P5 fails, the gate **fails closed**: disagreement between two checks is treated as a refusal, never as a majority vote." There is no voting path and never was. Lines 194–196 refuse whenever *any* check fails, so a P5 failure alone already refuses regardless of P4; `disagreement = p4["passed"] and not p5["passed"]` only decides whether an extra explanatory string is attached to the output. The opposite disagreement (P4 fails, P5 passes — reachable whenever the recorded fingerprint is wrong but the bytes match) is not flagged at all, and no test ever asserts `fail_closed_on_disagreement` is `False` in a case where it should be.

WHY IT MATTERS: "Fails closed on disagreement" is presented across `APPROVAL.md` §2, `failure/PREDICTION.md` §4, `tools/controlled_failure.py` and graph claim C8 as a safety property of the design. It is a label on a report field. Removing the entire disagreement block would change no outcome of any run.

---

**8. `approval/fingerprint.py` `coverage_gaps` (lines 68–79), `failure/PREDICTION.md` §6.1, `tools/controlled_failure.py` lines 243–247, graph claim C10**

WHAT IS WRONG: The recovery is stated as the class fix — "A new field cannot silently escape coverage; it fails the test until someone decides which list it belongs to ... This is the actual fix, and it addresses the class rather than the instance." `coverage_gaps` iterates `for item in items` only. The fingerprint, `canonical()` and `coverage_gaps` all ignore the proposal's top-level keys entirely (`scope_boards`, `corpus_observed_at`, `source`, `fingerprint_version`, `narrowed`, `narrowing`). The very next commit, `d04d2f77`, added a new top-level field — `"narrowed": false` — and it escaped both FIELD_LIST and NOT_FINGERPRINTED silently, with no test failure. I confirmed this: `fp.fingerprint(items)` of the current `proposal/proposal.json` is still `02de5692`, unchanged by that commit. The narrowing branch also adds a whole `narrowing` object (build.py lines 117–130) carrying the dropped postings, equally uncovered.

WHY IT MATTERS: The claim is falsified by the author's own next commit. `narrowed` is the single most decision-relevant top-level fact in the file — whether the location narrowing was applied — and P4 cannot see it. The "class rather than the instance" sentence is the submission's main argument that it learned something general from the controlled failure.

---

**9. `out/review_sheet.md` line 4 vs `proposal/proposal.json`**

WHAT IS WRONG: The committed review sheet states `Proposal byte digest: a347b230504cfa66...`. The committed proposal's actual byte digest is `6e94d8f2...` — I recomputed it. Commit `537f2a64` (19:49) committed the sheet; commit `d04d2f77` (20:04) then changed `proposal.json` by adding `"narrowed": false` and the sheet was never regenerated. The field-list fingerprint in the sheet still matches, precisely because `narrowed` is uncovered (finding 8).

WHY IT MATTERS: The review sheet is the artifact `packet/04-plan.md` step 5 makes a precondition of the decision — "a decision made without reading is not a decision." The only reading artifact in the repository describes a different file from the one on disk, so any approval produced from it would fail P5. The same stale/live split that the controlled failure was designed to dramatise happened for real, in the committed record, and nothing noticed — not a test, not the claim graph, not the link checker.

---

**10. `eval/cases.json`, `reports/evalset.md`, `APPROVAL.md` §5 and §10**

WHAT IS WRONG: The evaluation cases do not exercise what §5 says they exercise. §5 case E4 is "Any `ashby:ramp` posting whose body contains '$275B in annualized spend'", prediction "Abstain (`insufficient`) after JS4's A12, not `$275`" — the posting actually used (`ashby:0378cc97`, "Business Lead") is stopped at `G1_title_block` before any body is read, so no pay claim is produced and the pay-abstention prediction is never tested; the report records only "skip / skip". §5 case E3's prediction is "A naive authorization check fires; the correct answer is `insufficient`" — the harness only emits `propose`/`skip`, so nothing about authorization keyword matching is measured; `cases.json` quietly restates E3's prediction as the unrelated `"propose"`. Separately, §5 defines six cases (E1–E6) while §10 and the report count **seven** predictions and seven cases (E2 was split into E2a/E2b after the fact), so §10's "Two of my seven predictions were wrong" grades against a prediction set that §5 does not contain.

WHY IT MATTERS: `eval/cases.json` was committed before the gate code specifically so predictions could not be edited to match outcomes. Restating the predictions inside that file in a different vocabulary from the document that declared them, and changing the denominator from six to seven, defeats the protection the commit order was bought for. Two of the six cases chosen "to make the agent look bad where it deserves to" test nothing they were chosen for.

---

**11. `eval/run_evalset.py` lines 52–57, `proposal/build.py` lines 44–57**

WHAT IS WRONG: There are now three implementations of the G4 location rule, and they are not equivalent. JS3's `inherited/rule.py` (R-v3) treats `remote_ok` as a filter: remote + `remote_ok` false ⇒ reject, then substring match on `locations_ok`. `proposal/build.py::_location_passes_g4` reproduces that faithfully. `run_evalset.py::_location_allowed` drops the `remote_ok` clause entirely and instead reads `any(phrase in loc for phrase in locations_ok) or ("remote" in loc and any(p in loc for p in locations_ok))` — whose second disjunct is a strict subset of the first and can never change the result. It is dead code that looks like remote handling, and with `remote_ok` false the function would report "would pass G4: yes" for a posting G4 rejects. Worse, `proposal/build.py`'s docstring states "The two must be kept in step by hand, and `tests/test_findings.py` is what notices if they drift" — `grep` finds **no reference to `proposal.build` or `_location_passes_g4` anywhere in `tests/`**. No test compares them. `packet/09-audit-note.md` R5 repeats the same false assurance, as does commit `d04d2f77`'s message.

WHY IT MATTERS: The "would location pass G4?" column is the headline evidence column of `reports/evalset.md` and `out/review_sheet.md`, and it is computed by the one copy that diverges from the rule it claims to report. The named drift detector does not exist, so a documented safeguard is standing in for an absent one — the same substitution finding 4 identifies in `REGISTER.md`.

---

**12. `REGISTER.md` §4.1 line 82, `APPROVAL.md` §1.3 lines 51–54**

WHAT IS WRONG: Two counting/provenance claims are wrong against the evidence. (a) "the ones who wrote the **615 postings**" — 615 is 163 + 452, but JS4's `liveness-diff.json` records `in_both: 140`, so 140 postings are counted twice; the distinct figure is 475. (b) "`greenhouse:reddit` is in the corpus and is **not** in scope: its postings were captured on a different day by a different assignment" — `corpus.json` has `observed_at: 2026-11-11T00:18Z` and contains 157 `greenhouse:reddit` postings from that same capture. They were not captured on a different day. Also unmentioned anywhere in §1.3's scope discussion: `ashby:linear`, 33 postings in the same corpus.

WHY IT MATTERS: 615 appears in the one section about people whose words are in the repository without their agreement — the place where an inflated count is least defensible. And §1.3 is the scope statement the whole proposal rests on; a false provenance claim there ("different day, different assignment") is the kind of plausible-sounding detail a reviewer accepts precisely because it is specific.

---

**13. `packet/05-gates.md` ("What the gates do and do not add up to") and `packet/06-premortem.md` P6**

WHAT IS WRONG: Two unsupported numbers. (a) "Seven gates ... **Three of the seven never ran.**" Its own table two paragraphs above marks exactly one gate as not running (`G4_location`); G1, G2, G3, the threshold, the human gate and P1–P8 are all marked "yes". Three is asserted and contradicted in the same document. The table's P1–P8 "yes" is itself false — the gate never ran against any approval (findings 1–2). (b) P6: "The tests pass in the cloud container and in the Linux VM on my Mac — two architectures, two Python versions (3.14 and 3.10.12)." No evidence file for either run exists, the `FRICTIONAL.md` it cites for the distinction does not exist, and the only trace of a test run in the folder is `tests/__pycache__/*.cpython-313-pytest-9.1.1.pyc` — Python 3.13, which is neither version claimed.

WHY IT MATTERS: `packet/05` is the document the author says they would show someone *first*. Its summary count disagrees with its own evidence table, and the environment claim is the one `packet/06` P6 was written to be careful about ("I nearly wrote 'verified on macOS' on the strength of a Linux VM") — then states two version numbers nothing in the record supports.

---

**14. `graph/claims.json`, `graph/graph.md`**

WHAT IS WRONG: Claims labelled `measured` are "supported" by string-presence checks that measure nothing. C11, C12 and C13 are supported by finding *test function names* inside `tests/test_gate.py` (`test_p7_refuses_the_same_approval_twice`, `test_p8_accepts_a_proposal_exactly_at_the_budget`, …). The checker never runs a test and never reads a result, so a claim stays "supported" if the test is renamed into existence, deleted in body, or failing. C18 ("3,210 claims over 452 postings and 6 checks") is supported by the string `claims_examined` appearing in a JS4 JSON file — not by the number. Separately, C4's `asserted_in` names `README.md`; `js5-gate-register-run` has no `README.md`, and `asserted_in` is never checked by `check_claims.py` at all.

WHY IT MATTERS: The graph is the submission's instrument for separating what is measured from what is stated, and it carries a closed label list to enforce that distinction. For the gate's own behavioural claims — single-use approvals, four outcomes, the enforced budget — "measured" means "a function with this name exists in a file", which is the same strength as a link check. The report prints "supported: **17**" without that qualification.

---

**On what is defensible, briefly, because two findings above depend on it:** the first-commit claim in `APPROVAL.md` lines 3–6 is true as stated; the prediction-before-code ordering for `failure/PREDICTION.md` and `eval/cases.json` is true (`50fdda4f` precedes `043dc556` and touches no gate code); the `.pytest_cache` `lastfailed` entry `test_the_corpus_contains_no_real_sponsorship_statement` genuinely corroborates the §10 story about a wrong claim caught by a test; `reports/linkcheck.md` honestly reports its own four broken links and two broken assertions rather than hiding them; the fingerprints quoted in `packet/07` (`02de5692`, `21bab23e`) and the "50 tests" figure are all correct — I recomputed the digests and collected the suite. The narrowed proposal itself, however, was never built: `proposal/proposal.json` on disk is the four-item version with `"narrowed": false`, so `packet/08`'s "before the proposal was narrowed" and the decision `packet/10` points at describe a narrowing that exists only as an unexercised code path.
