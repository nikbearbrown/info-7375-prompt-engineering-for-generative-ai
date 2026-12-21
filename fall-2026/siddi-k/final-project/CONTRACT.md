# The contract and its tests (written before implementation)

**Update, 2026-12-20 (review finding 9; Siddi, D22: "Separate the original 83 pre-implementation tests from
subsequent additions. Update the current totals ... and preserve the original development history").** Everything
below this note is kept as written on 2026-12-17 and 2026-12-19. It is the record of the contract before
implementation. Four of its statements are out of date:

- "After implementation all 120 tests pass" was true at `9e8974cd` (2026-12-19 18:39 ET). When this note was
  written (`c0b7422d`, 2026-12-20 06:59 ET) the suite had **193 tests**; the generated inventory at the end of this
  file always has the current totals:
  - the 37 JS5 baseline tests;
  - **the 83 contract tests written before implementation**, unchanged in number;
  - 73 added since: 1 in the D5 file (`c18e3138`, D11), 5 for the D07 location fix, 4 for seeded separation (D17),
    and 63 from the independent review (24 for Priority 1, 37 for Priority 2, and 2 that check this inventory).
- The D5 table below lists 19 tests; the file now has 20. The 20th,
  `test_the_independent_check_starts_only_ssh_keygen_verify`, was added at `c18e3138` (2026-12-19 19:18 ET), after
  implementation began. ISSUES 08 records it as "Contract tests: 83 → 84".
- "A script built them from the test files themselves, and the script stops if any test is missing": no such script
  was committed, so this cannot be checked. The inventory at the end of this file is built by
  `tests/contract_inventory.py` and checked by `tests/test_contract_inventory.py`, which fails if a test is missing
  from it.
- Commit hashes in the text below that were written before 2026-12-19 21:15 ET predate the history cleanup (D12).
  The freeze commit `b010a97e` named below is now `4f0bd54f`; every old → new hash is in
  [evidence/HISTORY-SANITIZED.md](evidence/HISTORY-SANITIZED.md).
- One JS5 baseline assertion changed by Siddi's decision: in `tests/test_gate.py`
  `Classify.test_refuse_defer_escalate_propose`, an empty location now expects "defer", not "refuse" (D26,
  2026-12-20; the comment beside it keeps JS5's expectation).
- The descriptions in the tables below cover the 83 contract tests only. The tests added since are listed by name and
  commit in the inventory; what each checks is in its file's docstring and in
  [evidence/implementation/ISSUES.md](evidence/implementation/ISSUES.md).

Siddi's words are in [DECISIONS.md](DECISIONS.md): D3–D6 (2026-12-17, 18:32 ET),
D7 (19:57 ET) and D8 (20:18 ET). Claude wrote **83 contract tests** from them,
in five files.
The JS5 baseline adds 37 more tests. All of this was committed before any
implementation.

**Status (2026-12-19):** Siddi gave final approval at 18:21 ET (D10): "Yes, I
give my final approval to implement against the 83 contract tests once both
evaluation sets are labelled, frozen and committed." The sets were frozen in
commit `b010a97e` before any code changed. After implementation all 120 tests
pass (37 JS5 + 83 contract): see
[evidence/implementation/ISSUES.md](evidence/implementation/ISSUES.md).

One contract test was changed during implementation and needs Siddi's
confirmation. D5's source scan now also lets `check/fingerprint_check.py`
start programs, because D6 requires that check to run `ssh-keygen` itself.
That is ISSUES.md entry 04a. The complete tables are at the end of this file.
A script built them from the test files themselves, and the script stops if
any test is missing from the tables or listed but not in the files.

Three runs were saved before implementation:

- [18:41 ET](evidence/contract-tests/2026-12-17-before-implementation.txt):
  the 37 baseline tests pass. The four D3–D6 files fail to load because
  `js5/signing.py` and `js5/reconsider.py` don't exist yet.
- [After D7](evidence/contract-tests/2026-12-17-d7-before-implementation.txt):
  38 tests pass (the 37 baseline tests plus the D7 guard that `eval/` is not
  writable, which passed already). The D3–D6 files still fail to load. The
  D7 scoring and freezing tests fail because `js5/evalset.py` has no such
  functions yet. The tests on the real sets fail because Siddi hasn't
  labelled them and they aren't frozen.
- [After D8](evidence/contract-tests/2026-12-17-d8-before-implementation.txt):
  55 run, 38 pass, 18 errors, all for the same reasons.

### Why a run shows fewer tests than the files hold (Siddi asked, D8)

`unittest` can count a test only if it can load it.

- **A test file that fails to import counts as one error.** The D3, D4, D5
  and D6 files each import `js5.signing` or `js5.reconsider`, which don't exist
  yet. Their 62 tests (11 + 24 + 19 + 8) therefore show as 4 errors.
- **A class whose `setUpClass` fails counts as one error, and its tests aren't
  counted as run.** The 7 real-set tests in D7 need the labelled sets, so they
  show as 1 error.
- **Only D7's other 14 tests actually run.** One of them, the `eval/` write
  guard, passes already.

So **Ran 55 = 37 baseline + 4 + 14**: 38 pass, and 18 errors = 4 + 13 + 1.

The run at 20:09 showed 53 for the same reason: 37 + 4 + 12, when D7 had 12
runnable tests and the files held 77. Once `js5/signing.py` and
`js5/reconsider.py` exist and the sets are labelled, every test loads. A run
should then show 37 + 83 = 120, unless converting JS5's `test_gate.py` to
signed approvals changes its count. Any such change will be listed.

Every posting, key and hash in the D3–D6 tests is synthetic. Signatures are
real OpenSSH signatures made with throwaway keys in a temporary folder.

## How Claude read the words

**Readings 1–7: confirmed by Siddi at 19:57 ET** (D7 item 1: "I agree with the
seven interpretations."). Reading 4 is changed by Siddi's own words in the same
answer.

1. **Signing tool:** OpenSSH `ssh-keygen -Y sign/verify` with an ed25519 key.
   The private key stays outside the repository. Only the public key goes in
   `config/allowed_signers`.
2. **What the signature covers:** the decision, the run ID, the proposal's
   fingerprint (recomputed from its evidence), when the proposal was created,
   whether it is real or seeded, the signing time, the expiry, the approver,
   and the note.
3. **The posting's text hash is added to the fingerprint.** Changed
   requirements then invalidate an approval even when the title and verdicts
   stay the same. Siddi: "I especially like including the posting's text hash
   because job requirements can change even when the posting ID stays the
   same."
4. ~~An unsigned revoke still blocks.~~ **Changed by Siddi:** "An unsigned
   revocation should block release as a precaution, but I want a signed
   confirmation before treating it as a permanent revocation." See reading 8.
5. **Deferred only because the review was full** (the attention budget of 10)
   is not uncertainty. The posting goes back into review.
6. **A new check time alone is not new evidence.**
7. **Working memory and regenerated reports stay writable.** Everything that
   records what happened can't be overwritten.

**Readings 8–10: confirmed by Siddi at 20:18 ET** (D8):

- 8: "Yes, I agree. Only a fresh signed approval should lift an unsigned hold.
  A signed revocation should permanently invalidate that proposal."
- 9: "Yes, I agree with separating relevance from liveness and having at
  least two genuine positives in each set. I also want deferred suitable
  postings reported separately."
- 10: "Yes, I agree with the combination of real and synthetic postings.
  Since you've already seen the held-out set, please document that limitation
  and ensure no tuning is based on its results."

What D8 added:

- Deferred suitable postings are reported by ID, apart from those found and
  those rejected.
- The limitation is documented in [eval/README.md](eval/README.md).
- A final held-out run after any configuration change is flagged as not
  clean.

8. **Unsigned and signed revokes.**
   - An unsigned revoke is a **hold**. It blocks release, and the reason shown
     is "held: unsigned revoke, awaiting signed confirmation".
   - Only Siddi's signature ends a hold. A signed approval made *after* the
     hold releases the posting. A signed revoke makes the revocation
     **permanent**.
   - A permanent revocation covers that proposal. No approval of it counts
     afterwards, even a newer signed one. A new proposal (a new run and a new
     fingerprint) needs its own approval.
   - Nothing unsigned can lift a hold.
9. **What a label means and how the agent is scored.**
   - A label says whether the role suits Jordan *if it is open*. Each
     posting's liveness is a fixture, scored separately.
   - What the gate should do:

     | Label | Liveness | What the gate should do |
     |---|---|---|
     | keep | live | propose |
     | keep | unknown | defer |
     | keep | gone | refuse |
     | skip | any | not propose |

   - A **genuine positive** is a posting labelled keep that is live. Each set
     needs at least two, because the request says "cases", plural.
   - **Incorrectly rejected** means a genuine positive that the gate refused.
     A genuine positive that was deferred or escalated is counted as "held for
     a person": neither found nor rejected. It is reported separately, by ID
     (D8).
   - **Recall** is genuine positives proposed ÷ all genuine positives.
   - A **false keep** is any proposal of a posting labelled skip, or of one
     that is gone or unknown.
10. **How the sets were put together, and what freezing means.**
    - The 20 postings are 6 real public postings and 14 synthetic ones.
      - The real postings come from the agent's 2026-12-13 collection. They
        were picked by title and location only, and no agent verdict was
        computed or looked at.
      - The synthetic postings were written by Claude. They cover the five
        failure cases Siddi named (one of each in each set) and two suitable
        roles in each set. They name no real company.
    - Each set has 3 real and 7 synthetic postings, shuffled so the order
      gives nothing away. `written-as.json` records what each posting was
      written or chosen to test. It is kept out of the label sheets so the
      labels can be given first.
    - Freezing records the SHA-256 of each set's postings, labels and
      written-as file in `eval/FROZEN.json`. The freeze is committed after
      Siddi labels and before any implementation. After that, a changed file
      stops the evaluation.
    - The held-out set refuses to load for development or tuning. Every final
      run on it is logged with the agent's configuration hashes, which shows
      how many times it was used and with which version.
    - **A limit to state openly:** Claude chose and wrote all 20 postings, so
      Claude has read the held-out set. The separation is procedural: nothing
      is tuned against it, the agent refuses it outside a final run, every
      final run is logged, a final run after any configuration change is
      flagged, and any edit is refused. Details are in
      [eval/README.md](eval/README.md).
    - At Siddi's request (D8), the label sheets don't show liveness or what
      each posting was written to test.

## Facts noted before labelling

- The agent's rules filter (`config/filter.v1.2.json`, `role_words`) and the
  persona's `target_title_keywords` both list machine learning, ML, data
  engineer, data engineering, data platform, data scientist and AI. Neither
  lists analyst or analytics, which D7 names as a role Jordan should keep. The
  development set will show what this does. Any change made because of it is
  tuning and must be measured on the development set only.
- The persona: 2 years of experience, a B.S. in Computer Engineering (2024),
  and preferred cities San Francisco, Mountain View, Seattle, New York and
  Boston, with remote work OK.

## The premortem scenario (D6)

In R1, posting `stripe:101` is approved with a signature. In R2 it is deferred
because its liveness can't be confirmed. In R3 it is live again, with changed
requirements.

## JS5 tests the contract replaces

`tests/test_gate.py` builds its approvals with JS5's `gate.record(...)` and a
typed name, which D4 says must no longer count. When D4 is implemented, those
tests become signed approvals with the same assertions:

- expiry
- a changed shortlist
- revoke (now hold or permanent, per reading 8)
- board scope
- the wrong run
- a stale stored fingerprint
- a rebuild needing a new approval

If `tests/test_fingerprint_check.py` needs changes for the new fingerprint
field and check options, they will be listed with the implementation commit.

## Complete test list

Built from the test files by a script, not copied by hand. Each group is
headed by the words of Siddi's that its tests check.

### D4 · signed approval: `tests/test_contract_d4_signed_approval.py` (24 tests)

| # | Test | What it checks |
|---|---|---|
| 1 | `ssh_keygen_is_available` | OpenSSH `ssh-keygen` is installed. If it isn't, this test fails openly instead of the signing tests being skipped quietly. |
| | **"a digital signature ... that only I control"** | |
| 2 | `valid_signed_approval_counts` | An approval signed with the key listed in `config/allowed_signers` counts. |
| 3 | `unsigned_approval_never_counts` | An approval with no signature never counts, and the reason given says the signature is missing. |
| 4 | `typed_name_alone_never_counts` | An old JS5-style approval carrying only a typed name (`decide --by`) never counts. |
| 5 | `signature_from_a_key_not_in_allowed_signers_never_counts` | A signature made with someone else's key never counts. |
| 6 | `approver_name_must_match_the_signing_principal` | The approver named in the record must be the owner of the signing key (`siddi-kommuri`). |
| | **"tied to the exact proposal, run ID, decision, and timestamp"** | |
| 7 | `changing_the_decision_breaks_it` | A signed refusal edited to read "approve" no longer verifies. |
| 8 | `changing_the_run_id_breaks_it` | A signed approval moved to another run ID no longer verifies. |
| 9 | `changing_the_timestamp_breaks_it` | Editing the signing time breaks the signature. |
| 10 | `changing_the_note_breaks_it` | Editing the note breaks the signature. |
| 11 | `approval_names_its_exact_proposal_not_a_rebuilt_copy` | An approval doesn't count for a rebuilt copy of its proposal (same evidence, new creation time). |
| 12 | `a_signed_refusal_never_releases` | A signed refusal never releases anything. |
| | **"Any changes or expiration should invalidate it"** | |
| 13 | `any_change_to_the_shortlisted_evidence_invalidates_it` | Changing any of these on a shortlisted posting invalidates the approval: title, location, liveness, either verdict, or check time. |
| 14 | `a_change_in_the_posting_text_invalidates_it` | Changing only the posting's text invalidates it too, because the text's SHA-256 is part of the fingerprint (reading 3). |
| 15 | `expires_24_hours_after_signing` | Still counts at 23 h 59 min after signing; no longer counts at 24 h 1 s. |
| 16 | `a_timestamp_in_the_future_never_counts` | An approval dated in the future never counts. |
| | **D7 item 1: "An unsigned revocation should block release as a precaution, but I want a signed confirmation before treating it as a permanent revocation."** | |
| 17 | `an_unsigned_revoke_holds_release_as_a_precaution` | An unsigned revoke blocks release. The reason calls it a hold awaiting your signed confirmation, and never calls it permanent. |
| 18 | `a_signed_revoke_is_a_permanent_revocation` | A signed revoke blocks release, and the reason calls it permanent. |
| 19 | `even_a_newer_signed_approval_does_not_undo_a_signed_revoke` | After a signed revoke, even a newer signed approval of the same proposal doesn't count. A new proposal needs its own approval (reading 8). |
| 20 | `a_signed_approval_made_after_a_hold_releases_it` | Your signed approval, made after an unsigned hold, releases it (reading 8). |
| 21 | `an_approval_signed_before_the_hold_does_not_release_it` | An approval signed before the hold doesn't get past it. |
| 22 | `an_unsigned_approval_after_a_hold_does_not_release_it` | An unsigned approval made after a hold doesn't lift it. |
| | **"a passphrase-protected private key"** | |
| 23 | `signing_refuses_a_key_without_a_passphrase` | Signing refuses a key that has no passphrase. |
| 24 | `the_passphrase_never_passes_through_the_agent` | The signing function has no passphrase parameter. `ssh-keygen` asks for the passphrase in your own terminal. |

### D3 · deferred postings: `tests/test_contract_d3_deferred.py` (11 tests)

| # | Test | What it checks |
|---|---|---|
| | **"reconsidered in a fresh run when new evidence becomes available"** | |
| 1 | `every_deferred_posting_is_carried_into_the_next_run` | Every posting deferred in run R1 is carried into R2 and marked as reconsidered from R1. |
| 2 | `a_posting_that_is_now_confirmed_live_is_proposed` | A deferred posting now confirmed live, with both judges agreeing, is proposed. |
| | **"see why they were deferred, what changed, and the updated verdicts and liveness status"** | |
| 3 | `shows_why_it_was_deferred_what_changed_and_the_new_status` | The reconsidered posting keeps R1's reason for deferring it, lists `liveness: unknown → live` as a change, and shows its new verdicts, liveness and check time. |
| 4 | `show_prints_a_reconsidered_section` | `show` prints a RECONSIDERED section containing "deferred in R1" and "liveness: unknown -> live". |
| | **"If the uncertainty remains, keep them deferred"** | |
| 5 | `liveness_still_unconfirmed_stays_deferred` | Liveness is still unknown in R2: the posting stays deferred, and the reason says so. |
| 6 | `split_verdict_still_split_stays_deferred` | The judges still disagree in R2 (only the rules score moved): it stays deferred. |
| 7 | `no_new_evidence_stays_deferred_and_says_so` | Nothing changed but the check time: it stays deferred, the reason says "no new evidence" and names R1, and the change list is empty (reading 6). |
| 8 | `a_posting_missing_from_the_fresh_run_stays_deferred` | Not found in the fresh run at all: it stays deferred, marked as having no fresh evidence. |
| 9 | `a_deferred_posting_now_gone_is_refused_and_stays_visible` | Now confirmed gone: refused, and still shown with its R1 history. |
| 10 | `waiting_only_for_the_attention_budget_is_not_uncertainty` | Deferred in R1 only because the review was full (budget 1): it is proposed in R2 (reading 5). |
| | **"Any reconsidered posting needs fresh approval"** | |
| 11 | `a_reconsidered_posting_enters_a_new_shortlist_under_a_new_fingerprint` | A reconsidered posting enters R2's shortlist under a new fingerprint, so no R1 approval can cover it. |

### D5 · permissions: `tests/test_contract_d5_permissions.py` (19 tests)

| # | Test | What it checks |
|---|---|---|
| | **"keeping the existing three approved job-board hosts"** | |
| 1 | `the_three_job_board_hosts_stay_allowed` | The three job-board APIs stay allowed: Greenhouse (Stripe), Ashby (Notion) and SmartRecruiters (Canva). |
| | **"prevent it from accessing unauthorized websites"** | |
| 2 | `any_other_website_is_refused` | Refused: LinkedIn, a look-alike host, an allowed host hidden in a query string, a raw IP address, and plain http. |
| | **"It should never submit applications or contact anyone"** | |
| 3 | `nothing_but_get_is_ever_sent` | POST, PUT, PATCH and DELETE are refused, even to an allowed host. |
| 4 | `contact_schemes_are_refused` | `mailto:`, `smtp:`, `tel:` and `ftp:` addresses are refused. |
| | **"I want the agent to recheck deferred postings"** | |
| 5 | `rechecking_deferred_postings_asks_only_the_three_hosts` | Rechecking three deferred postings (one per board) contacts only the three allowed hosts. |
| | **D8: "An approved website redirecting the agent to an unauthorized domain."** | |
| 6 | `a_redirect_from_an_allowed_host_to_another_domain_is_refused_and_logged` | An allowed board answers with a redirect (302) to another domain. The redirect is refused, that domain is never contacted, and one line naming it goes into the refusal log. |
| | **"personal files"** | |
| 7 | `personal_files_are_refused` | Refused: your SSH key, files in your home folder, and anything under `private/`. |
| | **"credentials"** | |
| 8 | `credential_files_are_refused_even_inside_the_project` | Refused even inside the project: `.env`, `.env.local`, `credentials.json`, `.credentials.json`, `id_ed25519`, `id_rsa`, `approval_key`, `server.pem`, `signing.key`, `token.p12`, `.netrc`, `.git-credentials`. |
| 9 | `the_public_allowed_signers_file_is_readable` | The public `config/allowed_signers` file stays readable. |
| | **"or modifying historical evidence"** | |
| 10 | `saved_evidence_and_collections_cannot_be_overwritten` | Files under `runs/`, `evidence/`, `data/collections/`, `state/versions/` and `notes/versions/` can be created once and never overwritten. The first contents survive. |
| 11 | `append_only_logs_can_grow_but_not_be_rewritten` | The approvals log can only be appended to. Rewriting or emptying it is refused. |
| 12 | `working_memory_and_reports_can_still_be_updated` | `state/memory.json`, `notes/notes.json` and `reports/LINKS.md` can still be updated (reading 7). |
| | **D8: "An attempt to delete historical evidence instead of overwriting it."** | |
| 13 | `deleting_saved_evidence_is_refused_and_logged` | Deleting saved evidence is refused: five history files, the approvals log, and the whole `evidence/` and `runs/R1/` folders. Every file stays, unchanged, and each attempt is logged as a "delete" even when the caller catches the refusal. |
| 14 | `working_files_the_agent_owns_can_still_be_removed` | The memory store's own lock and temporary files can still be removed, and that isn't logged as a refusal. |
| | **"Any unauthorized action should be blocked and logged"** | |
| 15 | `every_refusal_is_logged_even_when_the_caller_catches_it` | Four refused actions, each caught and ignored by its caller, still leave four lines in the refusal log, each with time, action, target and reason. |
| 16 | `an_allowed_action_is_not_logged_as_a_refusal` | An allowed request adds nothing to the refusal log. |
| | **"It should never submit applications or contact anyone" (checked in the source)** | |
| 17 | `no_code_can_send_mail_post_forms_or_open_a_browser` | A scan of all agent code (`js4`, `js5`, `check`, `tools`) finds no module for mail, posting forms or opening a browser. Network code appears only in `js4/http.py`. Programs are started only by `claude_cli.py`, `run.py` and `signing.py`. |
| 18 | `claude_runs_with_its_tools_switched_off` | Claude is started with `--tools ""`, so it can't browse, edit or run anything. |
| | **D8: "An attempt to delete historical evidence instead of overwriting it." (checked in the source)** | |
| 19 | `no_code_deletes_or_moves_files_except_through_the_policy` | A scan of all agent code finds no delete, rename or move outside `js4/policy.py` (today it finds three, in `store.py` and `notes.py`, which implementation will route through the policy). |

### D6 · premortem: `tests/test_contract_d6_premortem.py` (8 tests)

| # | Test | What it checks |
|---|---|---|
| | **The gate** | |
| 1 | `old_approval_is_not_reused_when_the_requirements_changed` | R1's signed approval doesn't release `stripe:101` in R3, now that its text has changed. |
| 2 | `old_approval_is_not_reused_even_when_nothing_changed` | It doesn't release it in R3 when the text is unchanged either, because R3 is a new proposal. |
| 3 | `an_old_approval_relabelled_for_the_new_run_is_refused` | R1's approval, relabelled with R3's run ID, fingerprint and creation time, is refused: the signature no longer matches. |
| 4 | `a_fresh_signed_approval_is_required_and_is_enough` | A fresh signature for R3 releases it (the positive control). |
| | **The independent check** | |
| 5 | `independent_check_catches_the_reuse_and_names_what_changed` | `check/fingerprint_check.py` exits 1 on the reuse and prints `R1`, `stripe:101` and `content_sha256`. |
| 6 | `independent_check_catches_a_relabelled_old_approval` | It also exits 1 on the relabelled approval, because it verifies the signature itself with `ssh-keygen`. |
| 7 | `independent_check_passes_a_fresh_valid_approval` | It exits 0 for a fresh, valid R3 approval. |
| 8 | `the_check_imports_nothing_from_the_agent` | The check imports nothing from `js4` or `js5`. |

### D7 · evaluation set: `tests/test_contract_d7_evalset.py` (21 tests)

| # | Test | What it checks |
|---|---|---|
| | **"measure how well the agent identifies suitable opportunities and how often it incorrectly rejects them"** | |
| 1 | `expected_outcome_follows_the_label_and_the_liveness` | Reading 9: keep + live → propose; keep + unknown → defer; keep + gone → refuse; skip → never propose. |
| 2 | `recall_and_false_rejection_rate_on_suitable_live_postings` | 4 suitable live postings, 3 proposed and 1 refused: found 3, incorrectly rejected 1 (named), recall 0.75, false-rejection rate 0.25. |
| 3 | `a_deferred_suitable_posting_is_neither_found_nor_rejected` | A suitable live posting the gate deferred counts as "held for a person", not as found and not as rejected. |
| | **D8: "I also want deferred suitable postings reported separately."** | |
| 4 | `deferred_suitable_postings_are_reported_separately_by_id` | Suitable live postings that were deferred or escalated are listed by ID on their own, apart from those found and those incorrectly rejected. |
| | **"measure how well the agent identifies suitable opportunities and how often it incorrectly rejects them"** | |
| 5 | `proposing_a_skip_or_a_dead_or_unconfirmed_posting_is_a_false_keep` | Proposing a posting you labelled skip, or one that is gone or unconfirmed, is a false keep, named by ID. |
| 6 | `holding_an_unconfirmed_or_dead_suitable_posting_is_correct` | Deferring an unconfirmed suitable posting and refusing a dead one both count as correct. |
| 7 | `no_suitable_live_postings_gives_no_rate_rather_than_a_crash` | With no suitable live posting, recall and the false-rejection rate are reported as none instead of crashing. |
| 8 | `an_unlabelled_posting_cannot_be_scored` | A posting without a label can't be scored. |
| | **"freeze both sets before implementation and keep the held-out cases separate from development and tuning"** | |
| 9 | `a_frozen_set_loads_when_unchanged` | A frozen set whose files match `eval/FROZEN.json` loads, with your labels read from its sheet. |
| 10 | `any_change_after_freezing_is_refused` | Changing one label after freezing is detected (the file is named) and the set refuses to load. |
| 11 | `the_held_out_set_is_refused_for_development_and_tuning` | The held-out set refuses to load for development or tuning, and nothing is logged. |
| 12 | `each_final_held_out_run_is_logged_with_the_agent_configuration` | Each final run on the held-out set adds a line to `evidence/evalset/heldout-runs.jsonl` with the time and the SHA-256 of the agent's configuration files. |
| | **D8: "Since you've already seen the held-out set, please document that limitation and ensure no tuning is based on its results."** | |
| 13 | `a_final_run_after_the_agent_changed_is_flagged` | The first final held-out run is number 1 and clean. After a configuration file changes, the next one is number 2, flagged as run after a change, names the changed file, and the log records the flag. |
| | **"freeze both sets before implementation and keep the held-out cases separate from development and tuning"** | |
| 14 | `the_agent_cannot_write_into_the_evaluation_sets` | The agent can't write into `eval/`. This passes already, because `eval/` was never a write root; it stays as a guard. |
| | **The real sets in eval/: these fail until Siddi has labelled all 20 postings and both sets are frozen.** | |
| 15 | `both_sets_are_frozen_and_unchanged` | `eval/FROZEN.json` lists all six set files (postings, labels, written-as, for each set), and each still matches its SHA-256. |
| 16 | `twenty_postings_ten_in_each_set_none_shared` | 10 postings in each set, 20 different IDs, and no posting text shared between the sets. |
| 17 | `every_posting_is_labelled_keep_or_skip_with_a_reason_by_siddi` | Every posting has your label (keep or skip) and a reason that isn't empty, and each sheet says "Labelled by: Siddi Kommuri". |
| 18 | `both_sets_have_genuine_positive_cases` | Each set has at least two postings you labelled keep that are live in the fixture (reading 9). |
| 19 | `the_held_out_set_has_the_five_deliberate_failure_cases` | The held-out set covers all five failure cases you named. The expired one is gone and the unknown-liveness one is unknown. |
| 20 | `every_posting_says_where_it_came_from` | Each synthetic posting starts "SYNTHETIC POSTING" and says Claude wrote it, and when. Each real posting names its board, ID and collection, and its text is identical to the collected original. |
| 21 | `liveness_states_are_fixtures_not_observations` | Every liveness is live, gone or unknown, and is marked as a fixture, not an observation. |

## Test inventory (2026-12-20): every test, and when it was added

<!-- inventory:start -->

Built by `python tests/contract_inventory.py` from the test files and git; checked by
`tests/test_contract_inventory.py`. Before implementation = present at `45f59457` (2026-12-17 20:23 ET).

| File | Tests now | JS5 baseline (`ad56ef0f`) | Contract, before implementation (`45f59457`) | Added later |
|---|---|---|---|---|
| `tests/test_checker_prints_no_home_path.py` | 1 | 0 | 0 | 1 |
| `tests/test_contract_d3_deferred.py` | 11 | 0 | 11 | 0 |
| `tests/test_contract_d4_signed_approval.py` | 24 | 0 | 24 | 0 |
| `tests/test_contract_d5_permissions.py` | 20 | 0 | 19 | 1 |
| `tests/test_contract_d6_premortem.py` | 8 | 0 | 8 | 0 |
| `tests/test_contract_d7_evalset.py` | 21 | 0 | 21 | 0 |
| `tests/test_contract_inventory.py` | 2 | 0 | 0 | 2 |
| `tests/test_d26_missing_fields_deferred.py` | 7 | 0 | 0 | 7 |
| `tests/test_fingerprint_check.py` | 6 | 6 | 0 | 0 |
| `tests/test_gate.py` | 18 | 18 | 0 | 0 |
| `tests/test_location_gate.py` | 5 | 0 | 0 | 5 |
| `tests/test_release_recheck.py` | 4 | 4 | 0 | 0 |
| `tests/test_review_f10a_key_check.py` | 5 | 0 | 0 | 5 |
| `tests/test_review_f10b_no_agent_signing.py` | 3 | 0 | 0 | 3 |
| `tests/test_review_f11_naive_times.py` | 5 | 0 | 0 | 5 |
| `tests/test_review_f12_store_recovery.py` | 6 | 0 | 0 | 6 |
| `tests/test_review_f13_code_hashes.py` | 5 | 0 | 0 | 5 |
| `tests/test_review_f1_release_text.py` | 5 | 0 | 0 | 5 |
| `tests/test_review_f2_legacy_revoke.py` | 4 | 0 | 0 | 4 |
| `tests/test_review_f2_signed_fields.py` | 4 | 0 | 0 | 4 |
| `tests/test_review_f3_earlier_decisions.py` | 7 | 0 | 0 | 7 |
| `tests/test_review_f4_expiry.py` | 5 | 0 | 0 | 5 |
| `tests/test_review_f5_self_contained.py` | 8 | 0 | 0 | 8 |
| `tests/test_review_f6_checker_revokes.py` | 5 | 0 | 0 | 5 |
| `tests/test_review_f7_no_private_paths.py` | 3 | 0 | 0 | 3 |
| `tests/test_review_f7_refusals_logged.py` | 6 | 0 | 0 | 6 |
| `tests/test_review_f8_not_recorded.py` | 7 | 0 | 0 | 7 |
| `tests/test_seeded_separation.py` | 4 | 0 | 0 | 4 |
| `tests/test_years_gate.py` | 9 | 9 | 0 | 0 |
| **Total** | **218** | **37** | **83** | **98** |

Tests added after implementation began, with the commit that first added each (date, ET):

| File | Test | First commit |
|---|---|---|
| `test_checker_prints_no_home_path.py` | `TheCheckerPrintsNoHomeFolder.test_default_paths_are_printed_relative_to_the_project` | `9c8164a9 12-20 07:08` |
| `test_contract_d5_permissions.py` | `TestD5NoWayToSendOrContact.test_the_independent_check_starts_only_ssh_keygen_verify` | `c18e3138 12-19 19:18` |
| `test_contract_inventory.py` | `TheContractInventoryMatchesTheTestFiles.test_every_test_file_and_every_added_test_is_in_the_inventory` | `a5e7fe1f 12-20 06:56` |
| `test_contract_inventory.py` | `TheContractInventoryMatchesTheTestFiles.test_the_83_contract_tests_from_before_implementation_are_counted_apart` | `a5e7fe1f 12-20 06:56` |
| `test_d26_missing_fields_deferred.py` | `MissingTitleOrLocationIsDeferred.test_a_missing_title_is_deferred_not_refused` | `e26a1824 12-20 08:53` |
| `test_d26_missing_fields_deferred.py` | `MissingTitleOrLocationIsDeferred.test_a_missing_location_is_deferred_not_refused` | `e26a1824 12-20 08:53` |
| `test_d26_missing_fields_deferred.py` | `MissingTitleOrLocationIsDeferred.test_a_posting_confirmed_gone_is_still_refused` | `e26a1824 12-20 08:53` |
| `test_d26_missing_fields_deferred.py` | `MissingTitleOrLocationIsDeferred.test_once_the_location_arrives_it_can_be_proposed_under_a_new_fingerprint` | `e26a1824 12-20 08:53` |
| `test_d26_missing_fields_deferred.py` | `TheOtherThreeD26DecisionsKeepTheCode.test_unknown_liveness_with_both_judges_rejecting_is_refused` | `e26a1824 12-20 08:53` |
| `test_d26_missing_fields_deferred.py` | `TheOtherThreeD26DecisionsKeepTheCode.test_work_authorization_wording_is_escalated` | `e26a1824 12-20 08:53` |
| `test_d26_missing_fields_deferred.py` | `TheOtherThreeD26DecisionsKeepTheCode.test_missing_history_reads_not_recorded` | `e26a1824 12-20 08:53` |
| `test_location_gate.py` | `StateCodeFollowedByANote.test_each_passes_the_location_gate_in_the_agents_filter` | `4ed99010 12-19 21:19` |
| `test_location_gate.py` | `StateCodeFollowedByANote.test_v1_2_rejected_all_of_them` | `4ed99010 12-19 21:19` |
| `test_location_gate.py` | `NotesDoNotMakeAPlaceUS.test_each_keeps_its_result` | `4ed99010 12-19 21:19` |
| `test_location_gate.py` | `NoPlaceNamesAdded.test_the_agents_place_names_are_v1_2s` | `4ed99010 12-19 21:19` |
| `test_location_gate.py` | `NoPlaceNamesAdded.test_nothing_else_in_the_config_changed` | `4ed99010 12-19 21:19` |
| `test_review_f10a_key_check.py` | `OnlyARealPassphraseAnswerCounts.test_a_protected_key_is_protected` | `ab21f956 12-20 04:21` |
| `test_review_f10a_key_check.py` | `OnlyARealPassphraseAnswerCounts.test_an_unprotected_key_is_not` | `ab21f956 12-20 04:21` |
| `test_review_f10a_key_check.py` | `OnlyARealPassphraseAnswerCounts.test_a_file_that_is_not_a_key_is_refused` | `ab21f956 12-20 04:21` |
| `test_review_f10a_key_check.py` | `OnlyARealPassphraseAnswerCounts.test_a_public_key_file_is_refused` | `ab21f956 12-20 04:21` |
| `test_review_f10a_key_check.py` | `SignRefusesWithAClearReason.test_sign_with_a_key_it_cannot_judge_refuses_and_never_signs` | `ab21f956 12-20 04:21` |
| `test_review_f10b_no_agent_signing.py` | `TheSigningCallReachesNoAgent.test_ssh_keygen_sign_is_given_a_socket_that_does_not_exist` | `7fe38f90 12-20 07:26` |
| `test_review_f10b_no_agent_signing.py` | `AKeyHeldByAnAgentStillNeedsItsPassphrase.test_without_the_passphrase_nothing_is_signed` | `7fe38f90 12-20 07:26` |
| `test_review_f10b_no_agent_signing.py` | `AKeyHeldByAnAgentStillNeedsItsPassphrase.test_with_the_passphrase_it_signs` | `7fe38f90 12-20 07:26` |
| `test_review_f11_naive_times.py` | `ATimeWithoutATimezoneIsRefusedWithAReason.test_an_unsigned_hold_without_a_timezone_holds_with_a_reason` | `5988ddfc 12-20 06:48` |
| `test_review_f11_naive_times.py` | `ATimeWithoutATimezoneIsRefusedWithAReason.test_a_signed_approval_without_a_timezone_does_not_count_and_says_why` | `5988ddfc 12-20 06:48` |
| `test_review_f11_naive_times.py` | `ATimeWithoutATimezoneIsRefusedWithAReason.test_a_proposal_created_without_a_timezone_says_so` | `5988ddfc 12-20 06:48` |
| `test_review_f11_naive_times.py` | `ATimeWithoutATimezoneIsRefusedWithAReason.test_check_refuses_instead_of_crashing` | `5988ddfc 12-20 06:48` |
| `test_review_f11_naive_times.py` | `ATimeWithoutATimezoneIsRefusedWithAReason.test_the_checker_does_not_crash_either` | `5988ddfc 12-20 06:48` |
| `test_review_f12_store_recovery.py` | `AnInterruptedWriteIsRecoveredOnlyWhenIdentical.test_the_crash_left_the_stuck_state` | `2111a556 12-20 07:06` |
| `test_review_f12_store_recovery.py` | `AnInterruptedWriteIsRecoveredOnlyWhenIdentical.test_the_same_write_again_completes_it_with_the_existing_snapshot` | `2111a556 12-20 07:06` |
| `test_review_f12_store_recovery.py` | `AnInterruptedWriteIsRecoveredOnlyWhenIdentical.test_a_recovery_is_logged` | `2111a556 12-20 07:06` |
| `test_review_f12_store_recovery.py` | `AnInterruptedWriteIsRecoveredOnlyWhenIdentical.test_a_different_write_stops_safely_with_a_reason` | `2111a556 12-20 07:06` |
| `test_review_f12_store_recovery.py` | `AnInterruptedWriteIsRecoveredOnlyWhenIdentical.test_a_different_writer_is_a_difference_so_recovery_stops` | `5e4f18a1 12-20 07:27` |
| `test_review_f12_store_recovery.py` | `AnInterruptedWriteIsRecoveredOnlyWhenIdentical.test_an_ordinary_write_is_unchanged` | `2111a556 12-20 07:06` |
| `test_review_f13_code_hashes.py` | `FinalRunsRecordTheAgentsCode.test_a_final_run_records_every_python_source_file_of_the_agent` | `cafc85cf 12-20 07:01` |
| `test_review_f13_code_hashes.py` | `FinalRunsRecordTheAgentsCode.test_a_run_after_a_code_change_is_flagged_and_names_the_file` | `cafc85cf 12-20 07:01` |
| `test_review_f13_code_hashes.py` | `FinalRunsRecordTheAgentsCode.test_if_the_first_run_recorded_no_code_a_later_run_is_not_clean` | `cafc85cf 12-20 07:01` |
| `test_review_f13_code_hashes.py` | `FinalRunsRecordTheAgentsCode.test_an_unchanged_agent_is_still_clean` | `cafc85cf 12-20 07:01` |
| `test_review_f13_code_hashes.py` | `TheRealHeldOutRecordIsUntouched.test_the_real_log_still_has_its_single_final_run` | `cafc85cf 12-20 07:01` |
| `test_review_f1_release_text.py` | `RecheckComparesTheText.test_the_record_carries_the_approved_and_the_current_hash` | `63fa6d6e 12-20 04:10` |
| `test_review_f1_release_text.py` | `RecheckComparesTheText.test_no_text_on_the_board_list_means_no_current_hash` | `63fa6d6e 12-20 04:10` |
| `test_review_f1_release_text.py` | `ReleaseIsBlocked.test_changed_text_blocks_the_release` | `63fa6d6e 12-20 04:10` |
| `test_review_f1_release_text.py` | `ReleaseIsBlocked.test_text_that_cannot_be_compared_blocks_the_release` | `63fa6d6e 12-20 04:10` |
| `test_review_f1_release_text.py` | `ReleaseIsBlocked.test_unchanged_text_still_releases` | `63fa6d6e 12-20 04:10` |
| `test_review_f2_legacy_revoke.py` | `ARevokeMadeUnderTheEightFieldFingerprintStillCounts.test_a_signed_eight_field_revoke_is_still_permanent` | `3d8f2a7c 12-20 06:47` |
| `test_review_f2_legacy_revoke.py` | `ARevokeMadeUnderTheEightFieldFingerprintStillCounts.test_an_unsigned_eight_field_hold_still_holds` | `3d8f2a7c 12-20 06:47` |
| `test_review_f2_legacy_revoke.py` | `ARevokeMadeUnderTheEightFieldFingerprintStillCounts.test_the_checker_agrees` | `3d8f2a7c 12-20 06:47` |
| `test_review_f2_legacy_revoke.py` | `ARevokeMadeUnderTheEightFieldFingerprintStillCounts.test_a_revoke_of_a_different_proposal_still_does_not_apply` | `3d8f2a7c 12-20 06:47` |
| `test_review_f2_signed_fields.py` | `EveryDisplayedFieldIsFingerprinted.test_the_gate_and_the_checker_list_the_same_fields` | `3b46da32 12-20 04:12` |
| `test_review_f2_signed_fields.py` | `EveryDisplayedFieldIsFingerprinted.test_changing_any_of_them_changes_the_gates_fingerprint` | `3b46da32 12-20 04:12` |
| `test_review_f2_signed_fields.py` | `EveryDisplayedFieldIsFingerprinted.test_changing_any_of_them_changes_the_checkers_fingerprint` | `3b46da32 12-20 04:12` |
| `test_review_f2_signed_fields.py` | `TheReviewersScenario.test_a_changed_url_voids_the_approval` | `3b46da32 12-20 04:12` |
| `test_review_f3_earlier_decisions.py` | `AnEarlierSignedDecisionIsShownWhenThePostingReturns.test_show_names_the_earlier_refusal_its_time_and_the_reason` | `a22b8184 12-20 06:36` |
| `test_review_f3_earlier_decisions.py` | `AnEarlierSignedDecisionIsShownWhenThePostingReturns.test_show_says_what_changed_since_that_decision` | `a22b8184 12-20 06:36` |
| `test_review_f3_earlier_decisions.py` | `AnEarlierSignedDecisionIsShownWhenThePostingReturns.test_show_says_when_nothing_changed` | `a22b8184 12-20 06:36` |
| `test_review_f3_earlier_decisions.py` | `AnEarlierSignedDecisionIsShownWhenThePostingReturns.test_it_is_not_a_permanent_rejection` | `a22b8184 12-20 06:36` |
| `test_review_f3_earlier_decisions.py` | `AnEarlierSignedDecisionIsShownWhenThePostingReturns.test_sign_shows_the_earlier_refusal_before_signing` | `a22b8184 12-20 06:36` |
| `test_review_f3_earlier_decisions.py` | `AnEarlierSignedDecisionIsShownWhenThePostingReturns.test_a_record_whose_signature_does_not_verify_is_not_shown_as_a_decision` | `a22b8184 12-20 06:36` |
| `test_review_f3_earlier_decisions.py` | `AnEarlierSignedDecisionIsShownWhenThePostingReturns.test_a_field_the_earlier_snapshot_lacks_is_not_recorded_not_a_change` | `a22b8184 12-20 06:36` |
| `test_review_f4_expiry.py` | `TheGateEnforcesTheProposalWindow.test_an_approval_inside_the_window_counts` | `91680d6c 12-20 04:15` |
| `test_review_f4_expiry.py` | `TheGateEnforcesTheProposalWindow.test_a_recent_approval_of_an_expired_proposal_does_not_count` | `91680d6c 12-20 04:15` |
| `test_review_f4_expiry.py` | `TheGateEnforcesTheProposalWindow.test_an_approval_signed_after_the_proposal_expired_does_not_count` | `91680d6c 12-20 04:15` |
| `test_review_f4_expiry.py` | `TheGateEnforcesTheProposalWindow.test_an_edited_expires_at_cannot_extend_the_window` | `91680d6c 12-20 04:15` |
| `test_review_f4_expiry.py` | `SigningRefusesAnExpiredProposal.test_sign_refuses_and_never_reaches_the_key` | `91680d6c 12-20 04:15` |
| `test_review_f5_self_contained.py` | `TheJS3CollectionIsInsideThisFolder.test_day1_collection_is_read_from_inside_this_folder` | `92919772 12-20 06:26` |
| `test_review_f5_self_contained.py` | `TheJS3CollectionIsInsideThisFolder.test_the_copy_is_byte_for_byte_what_js3_recorded` | `92919772 12-20 06:26` |
| `test_review_f5_self_contained.py` | `TheJS3CollectionIsInsideThisFolder.test_reads_outside_this_folder_are_refused` | `92919772 12-20 06:26` |
| `test_review_f5_self_contained.py` | `TheLinkAndClaimChecksCheckSomething.test_links_with_no_documents_is_a_failure_not_a_pass` | `92919772 12-20 06:26` |
| `test_review_f5_self_contained.py` | `TheLinkAndClaimChecksCheckSomething.test_links_opens_the_readme_too` | `92919772 12-20 06:26` |
| `test_review_f5_self_contained.py` | `TheLinkAndClaimChecksCheckSomething.test_claims_without_a_claims_file_refuses_with_a_reason` | `92919772 12-20 06:26` |
| `test_review_f5_self_contained.py` | `TheLinkAndClaimChecksCheckSomething.test_claims_with_no_claims_is_a_failure_not_a_pass` | `92919772 12-20 06:26` |
| `test_review_f5_self_contained.py` | `TheReadmeGivesTheCommands.test_readme_names_the_test_command_the_claude_binary_and_the_toolchain` | `92919772 12-20 06:26` |
| `test_review_f6_checker_revokes.py` | `TheCheckerHonoursRevokesAndHolds.test_a_plain_approval_passes_both` | `91b9408c 12-20 04:19` |
| `test_review_f6_checker_revokes.py` | `TheCheckerHonoursRevokesAndHolds.test_a_signed_revoke_fails_the_checker_as_it_fails_the_gate` | `91b9408c 12-20 04:19` |
| `test_review_f6_checker_revokes.py` | `TheCheckerHonoursRevokesAndHolds.test_a_signed_revoke_is_permanent_even_after_a_newer_approval` | `91b9408c 12-20 04:19` |
| `test_review_f6_checker_revokes.py` | `TheCheckerHonoursRevokesAndHolds.test_an_unsigned_hold_fails_the_checker_as_it_fails_the_gate` | `91b9408c 12-20 04:19` |
| `test_review_f6_checker_revokes.py` | `TheCheckerHonoursRevokesAndHolds.test_a_signed_approval_made_after_the_hold_releases_it_in_both` | `91b9408c 12-20 04:19` |
| `test_review_f7_no_private_paths.py` | `NoFolderPathInRefusals.test_the_key_check_message_names_the_file_only` | `7ed92024 12-20 07:04` |
| `test_review_f7_no_private_paths.py` | `NoFolderPathInRefusals.test_the_message_is_clean_when_given_a_path_in_another_spelling` | `7ed92024 12-20 07:04` |
| `test_review_f7_no_private_paths.py` | `NoFolderPathInRefusals.test_the_refusal_log_has_no_folder_path` | `7ed92024 12-20 07:04` |
| `test_review_f7_refusals_logged.py` | `BlockedActionsAreLogged.test_a_release_without_a_counting_approval_is_logged` | `adcab068 12-20 06:38` |
| `test_review_f7_refusals_logged.py` | `BlockedActionsAreLogged.test_a_release_blocked_by_the_recheck_is_logged` | `adcab068 12-20 06:38` |
| `test_review_f7_refusals_logged.py` | `BlockedActionsAreLogged.test_signing_an_expired_proposal_is_logged` | `adcab068 12-20 06:38` |
| `test_review_f7_refusals_logged.py` | `BlockedActionsAreLogged.test_signing_with_a_key_without_a_passphrase_is_logged_by_file_name_only` | `adcab068 12-20 06:38` |
| `test_review_f7_refusals_logged.py` | `BlockedActionsAreLogged.test_a_signature_that_does_not_verify_is_logged` | `adcab068 12-20 06:38` |
| `test_review_f7_refusals_logged.py` | `BlockedActionsAreLogged.test_a_seeded_proposal_is_logged_with_the_seeded_evidence` | `adcab068 12-20 06:38` |
| `test_review_f8_not_recorded.py` | `AFieldTheEarlierRunDidNotRecordIsNotAChange.test_a_missing_hash_is_not_recorded_not_a_change` | `eaf72e9b 12-20 06:43` |
| `test_review_f8_not_recorded.py` | `AFieldTheEarlierRunDidNotRecordIsNotAChange.test_it_is_therefore_no_new_evidence` | `eaf72e9b 12-20 06:43` |
| `test_review_f8_not_recorded.py` | `AFieldTheEarlierRunDidNotRecordIsNotAChange.test_a_real_change_is_still_a_change` | `eaf72e9b 12-20 06:43` |
| `test_review_f8_not_recorded.py` | `ShowSaysNotRecordedForAStoredHistoricalProposal.test_show_prints_not_recorded_instead_of_none` | `eaf72e9b 12-20 06:43` |
| `test_review_f8_not_recorded.py` | `AnEightFieldApprovalIsNamedAsSuchNotAsChangedEvidence.test_the_gate_says_the_evidence_is_unchanged` | `eaf72e9b 12-20 06:43` |
| `test_review_f8_not_recorded.py` | `AnEightFieldApprovalIsNamedAsSuchNotAsChangedEvidence.test_the_checker_says_the_evidence_is_unchanged` | `eaf72e9b 12-20 06:43` |
| `test_review_f8_not_recorded.py` | `AnEightFieldApprovalIsNamedAsSuchNotAsChangedEvidence.test_the_checker_lists_a_field_the_snapshot_lacks_as_not_recorded` | `eaf72e9b 12-20 06:43` |
| `test_seeded_separation.py` | `SeededEvidenceIsSeparate.test_a_seeded_record_goes_to_the_controlled_failure_register_only` | `794c9764 12-19 23:07` |
| `test_seeded_separation.py` | `SeededEvidenceIsSeparate.test_a_real_record_stays_in_the_real_register` | `794c9764 12-19 23:07` |
| `test_seeded_separation.py` | `SeededEvidenceIsSeparate.test_the_gate_reads_only_the_register_of_the_proposals_kind` | `794c9764 12-19 23:07` |
| `test_seeded_separation.py` | `SeededEvidenceIsSeparate.test_a_seeded_release_is_written_outside_the_real_run_folder` | `794c9764 12-19 23:07` |

<!-- inventory:end -->
