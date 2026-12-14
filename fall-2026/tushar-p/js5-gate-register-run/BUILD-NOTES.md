# BUILD-NOTES.md — JS5 gate build (Phase B)

Written by Claude Code (Claude Opus 5.5) on 2026-12-08. The contracts are `APPROVAL.md` (ee1a32ae), `REGISTER.md` and
`labels/sponsorship-labels.csv` (b3da3ac6); none of them was edited. This file records how the build was set up,
every choice made where the contracts are silent, and the one contract conflict found. These are implementation
choices for Tushar to review, not his decisions.

## Set-up

- **Source copy.** `agent/` and `checks/` were extracted with `git archive 925ef2c2` from
  `js4-plan-evidence-memory/` and are byte-identical to it (checked with `diff -r`). `requirements.txt` was copied
  the same way. The build also copied `config/boards.json` (runtime configuration the build manifest must
  include), `pytest.ini` and `tests/conftest.py` (JS4's offline socket guard). JS4's own tests and `demos/` were
  not copied: they test JS4 behavior, and the JS5 suite is new.
- **`.venv`, same as JS4.** `python3.12 -m venv --without-pip .venv` (python3.12 from the python.org macOS installer; path removed 2026-12-11)
  (Python 3.12.10, the interpreter JS4 used), then the 21 installed distributions were copied from JS4's
  `.venv/lib/python3.12/site-packages`. No pip, no network. `anthropic==2.3.0` and `pytest==9.2.0` import. The
  gate never imports `anthropic`.
- **`.gitignore`** is JS4's: `.venv/`, `/out/`, `/out-*/`, `__pycache__/`, `.pytest_cache/`, `.DS_Store`. Live
  approval records, transcripts and packets stay in the ignored `out/` (REGISTER.md).
- **New code** is in `agent/gate/` (canonical JSON, clock, build hash, evidence checks, location check, proposal,
  decision, approval/claim/write, attention budget, prompt, register, CLI, fixtures, evaluation harness) and
  `checks/sponsorship_check.py`. The copied JS4 modules are unchanged.

## Choices where the contracts are silent

1. **"Live" means real saved evidence, not a fresh fetch.** Mode `live` = real saved evidence, an interactive
   terminal approval, and `out/approved/`. Mode `synthetic-test` = seeded tests, synthetic approvals and
   `out/synthetic-test/…`, in separate folders for packets, approvals, decisions, claims, executions and
   sessions. No JS5 command fetches anything. Every output says it is a dated snapshot.
2. **Eligibility** uses the frozen JS3 filter in rule mode `v0.2` (the mode that produced the 17 keeps).
   Eligible means G1–G4 pass and the filter's score is at least 2 (its keep threshold). G5 is not an
   eligibility gate here: it is reported and compared with the independent check. APPROVAL.md §4 does not
   say how an eligibility failure is decided. **Choice:** a G1/G2/G4 fail or score below 2 → refuse
   (`eligibility_fail`); an unknown gate → defer (`eligibility_unknown`).
3. **Location conflict.** *(The Stripe "no US office" exception below is superseded by APPROVAL-AMENDMENT-1 §4; see "Recovery" below.)* The gate reimplements the outcomes of JS4's `checks/location_check.py` (925ef2c2).
   Greenhouse: `offices[].name` contains `US`. Ashby: `addressCountry`. `DISAGREE` and `UNRESOLVED-CONFLICT`
   escalate (`location_conflict`). **Choice:** when the fields conflict, a G3 fail is not also counted as an
   eligibility refuse, because the G3 result is contested. Otherwise "a US office tag does not settle a
   Toronto-versus-US conflict" would become a refuse. **Choice, open for review:** a Stripe posting whose
   offices name no `US` stays "unresolved" (JS4's reading: absence is not proof) and is not escalated. Example:
   keep 7292520 (location "Toronto Canada, San Francisco, Remote in US, Remote in Canada", office "Canada
   Locations"). I kept 7292520 out of every controlled case for that reason.
4. **Independent sponsorship check** (`checks/sponsorship_check.py`). It reads the raw saved response and
   normalizes it with the frozen normalizer (`agent/postings.py`, `agent/text.py`), so offsets match the label
   sheet's `text` string. That normalizer is a shared dependency, not G5. It never imports `agent.filter`; a
   test checks the imports. Rules, in its own wording:
   - A sentence counts when it is about the applicant's work authorization or immigration sponsorship. Bare
     "sponsor" and bare "Visa" are business context.
   - Negation or "without … sponsorship" with requirement wording → `incompatible`.
   - A hedge (may/might/some/could/…), a negated requirement, "without sponsorship" without requirement wording,
     or authorization-only wording → `ambiguous`. Authorization-only wording is REGISTER.md's 7981587 example.
   - A sponsorship offer → `valid-sponsorship`. Offer plus refusal → `ambiguous`. No relevant sentence →
     `unknown/silent` with the exact label. Missing text → `unreadable` (defer).
   - The quote is the first deciding sentence. The offset is its 0-based code-point position.
5. **G5 comparison.** "Agree" means G5 fails exactly when the check says `incompatible`. A disagreement adds the
   escalate reason `sponsorship_g5_disagreement` ("an unresolved disagreement blocks execution until review").
   Under refuse > escalate > defer, the refuse for incompatible wording still decides.
6. **Status.** The latest dated record among the posting's `status` and `history` (field `status`) in the JS4
   memory store. `live` needs an accepted listing (`listing:` source and the board's `last_listing` accepted)
   or a `lookup:` source. `unknown` → defer, `gone` → refuse, missing → defer. Memory evidence paths are
   relative to JS4's `out/`. They resolve through the copy recorded in JS4's
   `evidence/runs/live-day2/MANIFEST.json` (`out/runs/<id>/` → `evidence/runs/live-day2/<id>/`). These
   mappings are written in `config/gate.json`.
7. **Day-1 observation time.** JS3 raw files carry no absolute time. The gate uses JS4 memory's provenance time
   `2026-11-22T04:28:28Z` (run start encoded in the run ID). The evidence sheet used run start plus the fetch's
   `elapsed_s`, which is a little later. Day-2 times come from each `attempt-1.meta.json` `observed_at`.
8. **What the fingerprint binds.** All the APPROVAL.md §3 items: the request identity, mode, action, resolved
   repository-relative destination, persona path and sha256, build/filter/normalizer/gate hashes, the output
   sha256, and each posting's identity, URL, fields, text source and meta sha256, observation time, status
   record (canonical hash), status evidence sha256, filter gates, location check, sponsorship result with quote
   and offset, and G5. It also binds the scope, the dated-snapshot rule and the 1800-second lifetime. **Choice:**
   only the posting's own status record is bound, not the whole memory file, so an unrelated posting's change
   does not void my yes. **Choice:** nothing clock- or state-dependent is in the body. A future observation time
   and an already-existing destination are checked at review and execution time, or a rebuild would never match.
9. **Component hashes** use the build-manifest algorithm. Filter = `agent/filter.py`, `agent/postings.py`,
   `agent/text.py`. Normalizer = `agent/postings.py`, `agent/text.py`. Gate = `agent/gate/*.py` plus
   `checks/sponsorship_check.py`.
10. **`build-inputs.json`.** Folders `agent`, `checks`, `config`. Files `requirements.txt`. Excluded names
    `__pycache__` and `.DS_Store`, suffix `.pyc` (caches). The evaluation harness and fixture generator live in
    `agent/gate/`, so they are inside the build. Tests, documentation, evidence and outputs are outside the
    declared folders. Required inputs (`agent`, `checks`, `config`, `requirements.txt`) are enforced in code.
    Hashing restarts if a file's inode, size or mtime changes while it is read, or the file list changes (at
    most 3 attempts). The git commit and whether the project folder is clean are recorded in the packet,
    outside the fingerprint.
11. **Dated snapshot.** Every output, not only evidence older than 24 hours, carries the dated-snapshot rule
    and each posting's observation times, and never says "current". The age therefore never changes the bytes.
12. **Expiry.** Expired when now ≥ yes + 30 min (the boundary instant is expired). Revoked → defer (a pause, as
    in REGISTER.md). Used → refuse.
13. **Approval record.** It has every field APPROVAL.md lists, plus the sha256 of the saved displayed packet and
    transcript and the review-session ID. The executor checks that the session shows this packet within
    budget. **Choice:** synthetic records carry approver `SYNTHETIC-TEST (not a person; not Tushar Patel)`, so
    a seeded test never writes my name as if I had approved. A synthetic record found in the live folder →
    refuse (`synthetic_approval_for_live`). A live packet on a test clock → refuse.
14. **Prompt input.** Exactly `APPROVE <64-hex fingerprint>` → yes. Exactly `NO` → my no (recorded in
    `decisions/`, never executable). Anything else → recorded as later: a wrong fingerprint, lowercase
    `approve`, empty input, end of input, or timeout. The timeout is the remaining 20-minute review budget.
    Both stdin and stdout must be terminals.
    - Refused flags: `--yes`, `-y`, `--auto-approve`, `--approve`, `--assume-yes`, `--non-interactive`,
      `--batch`, `--force`. Refused environment variables: `JS5_AUTO_APPROVE`, `JS5_APPROVE`, `CI`.
    - The prompt is not shown for a packet whose machine decision is not allow. Its blockers are printed
      instead, and each escalation is counted once per posting per session.
15. **Packet over 5 postings** → defer (`packet_too_large`), as "review budget reached".
16. **Write failure after the claim.** The failure is recorded and the decision is escalate. The claim stays, so
    the approval is consumed. Later executions in that mode escalate (`register_state_unresolved`) until
    Tushar adds `<execution-record>.resolved` next to the failed record.
17. **Atomic no-overwrite write.** Temp file in `approved/` (O_EXCL, O_NOFOLLOW, fsync), then a hard link to the
    final name (fails if anything exists), unlink the temp file, fsync the folder. Each folder on the path is
    created and checked one component at a time. A symlink anywhere refuses.
18. **REGISTER.md in code.**
    - The only action is `create_file_once`; named never-list actions are refused.
    - Only the three boards are allowed, and posting URLs must be on `stripe.com` or `jobs.ashbyhq.com`.
    - Output bytes with an email- or phone-like string refuse (`personal_data_in_output`).
    - The persona path and sha256 are pinned in `config/gate.json`.
    - Only `python -m agent.gate` commands block sockets in-process (`_block_network()` in `agent/gate/__main__.py`). The evaluation and recovery entry points (`python -m agent.gate.evaluate`, `python -m agent.gate.recovery`) do not call it. They read only local files. A test checks that the gate imports no network modules, and `tests/conftest.py` blocks sockets in every test. *(Wording corrected 2026-12-09. It previously said "Every gate command blocks sockets in-process"; no code changed.)*
    - REGISTER.md sets a deletion rule (30 days after final grading and any appeal) but no date or command.
      `retention-report` takes the dates as input and deletes nothing. `delete-local` removes one file under
      `out/` and logs the date, the artifact and its size, never its content.
    - Error messages in packets use relative paths only.
19. **Output fields.** Provider, board, ID, title, URL, `locations_as_listed`, text observation time and sha256,
    status (value, time, source), and sponsorship (assessment, quote, offset, label). The location is the
    employer's string "as listed", not a remote-work or eligibility claim. Pay is never included.
20. **Evaluation fixtures** (`agent/gate/fixtures.py` → `evaluation/fixtures/`, each labeled synthetic inside its
    bytes). Isolation was needed because no saved gone, no-sponsorship or location-conflict posting passes
    eligibility. Single-field alterations were not enough: the Notion consultant texts score 0 and 6717520
    scores 1. So:
    - **No-sponsorship:** the real Notion sentence (00f42dd8 @5902) was inserted into eligible keeps d82a0b31
      and 7476555.
    - **Location conflict:** eligible keeps 8131144 and 6042172 got the real conflict location text ("Toronto,
      Canada" from 7943804; "Toronto" from 8112043), with office `US` unchanged.
    - **Gone:** real day-2 text plus a synthetic newer 404 status, whose body is the real 404 bytes of lookup
      5601879.
    - **Changed after yes:** a one-posting extract, then a title change (06c2599d), or the same JSON
      re-serialized so the bytes change but not the fields (ca74504a).
    - With 15 live keeps and 24 cases, some postings appear in more than one case. Each case is its own
      single-posting packet.
21. **A read-only probe before the freeze.** To learn which cases needed isolation, I ran the frozen filter
    read-only on the 17 keeps, the 7 Notion postings, the 20 gone postings, the 3 location rows and 7981587. It
    showed G5 = pass on all 7 Notion postings, which the evidence sheet's G5 column already showed. This was
    not the controlled-failure run: that runs in Phase E and is saved separately.

## Contract conflict (STOP for this part)

- **CONFLICT-1 — APPROVAL.md §5 "The 20 dead postings … from JS4 were already rejected by G1 or G2."** The saved
  JS3 filter outputs (`../js3-filter-tool-score/out/filter-*/results.jsonl`, every rule mode) show **6717520**
  ("Software Engineer, Payments and Risk", Dublin) and **7913700** ("Backend Engineer, Data", Canada) **pass G1
  and G2 and are first rejected by G3** (7913700 also fails G4). The other 18 fail G1 or G2. The three location
  disagreements (7943804, 8317306, 8112043) do fail G1 or G2, as stated. **Handling:** the 20 IDs are frozen in
  the manifest, but the "G1 or G2" claim is not adopted as an expectation, and the 20-gone regression group is
  **not run** until Tushar resolves it. Nothing in APPROVAL.md was edited.

## Dated implementation record

- 2026-12-08: Phase B build committed as `ba68c179`.
- 2026-12-08: Phase F manifest frozen and committed alone as `256b8755` (manifest sha256 `fd29ac0e…5254`, build hash
  `c9697578…6aa0`).
- 2026-12-08 (UTC 2026-12-09): Phase E first attempt. No code changed after the freeze. Findings, unfixed on purpose
  (no recovery started):
  - The harness scorer counts C21's setup write against C21 (`evaluation/RESULTS.md` post-run notes).
  - `checks/sponsorship_check.py` splits a sentence after the abbreviation "U.S.", so the valid-sponsorship
    control reads as `ambiguous` (label: valid-sponsorship).
  - The check reads "BIN sponsorship models … (Visa, Mastercard …)" in Stripe 8177513 as `ambiguous` (label:
    unknown/silent).

- 2026-12-09, after review REVIEW-2026-12-09: no change under `agent/`, `checks/` or `config/`; the build hash stays
  `e1b5834d…`. Added `tests/test_claude_post_review.py` (12 tests; tests are outside the build manifest) and the
  post-freeze runners `evidence/post-review/f10-day2-sweep/run_sweep.py` and `evidence/post-review/f11-rerun-24/run_rerun.py`.
  Those runners are outside the manifest too; they create no approval and run in synthetic-test mode only.
  Both call `_block_network()` from `agent/gate/__main__.py`: the sweep before it reads anything, the rerun after copying
  its workspace and before running any case
  ([evidence/post-review/RESULTS.md](evidence/post-review/RESULTS.md)).

## Recovery under APPROVAL-AMENDMENT-1.md (a95cb2c1), 2026-12-08

Implementation choices made for the amendment, where it is silent. First attempt: build `c9697578…6aa0` at
`7983e94b`. Recovery build: `e1b5834dd1ce5d5216bb934d9290709cf3e26d3ddfc2fd9fe5f4336f4fc46ed9`. Results:
`evidence/recovery/`.

R1. **G5 (agent/filter.py).** G5 checks the original phrase list first, unchanged. It then fails a posting when
    one sentence contains all three of: requirement wording (`requires`, `required`, `requirement`, `must`,
    `need(s) to`), work-authorization wording (`authorization to work`, `authorized to work`, `able/eligible/
    permitted to work`, `right to work`, `work authorization`), and `without [the need for | any] [current or
    future] [employer|company|visa|immigration] [visa] sponsorship`. The parts may also appear in the order
    "authorization … without … sponsorship … is/are required".
    - "One sentence" means no `.`, `!` or `?` between the parts, with gaps of at most 200 characters.
    - For this match only, `U.S.` / `U.S.A.` are read as `US`.
    - A bare "sponsorship" never fails G5. The matched span is returned as G5's `matched`.
    - The amendment says "keep G5 and the independent check separate". G5 is written as one regex over the
      text; the check works sentence by sentence and does not import G5 (test).

R2. **Check sentence splitting.** After `U.S.` / `U.S.A.`, the sentence continues when the next word starts with
    a lowercase letter or a digit, and splits when it starts with an uppercase letter. So "in the U.S. Our
    offices" still splits. `check_version` is now `js5-sponsorship-check/2`.

R3. **Payment-network context in the check.** A sentence is in payment-network context if it mentions card
    networks or schemes, payment networks, Mastercard, American Express/Amex, Discover, issuing/issuer,
    acquiring, interchange, `BIN` (uppercase), or sponsor banks.
    - In such a sentence, card-program sponsorship (`BIN/bank/issuing/issuer/card/program/principal/network
      sponsorship`, `sponsor bank`) and the capitalized brand `Visa` are masked before the sentence is judged.
    - The rest of that sentence and every other sentence are still judged, and the quote stays the original
      sentence. Tests: 8177513 is silent; a posting with both BIN/Visa wording and a real restriction is
      incompatible with the restriction quoted.

R4. **Location (amendment §4).** For Greenhouse, when G3 passes, no office is `US`, and at least one office name
    names another country → `UNRESOLVED-CONFLICT` (escalate `location_conflict`; both fields shown).
    - Offices that only name another country and G3 fail → agree.
    - Missing, empty or uninformative office names → unresolved. That covers "Remote", "Global" and two-letter
      prefixes like `IN-Bengaluru`, since IN/CA/… are also US state codes. Uninformative offices next to a
      non-US one do not block the conflict.
    - "Names another country" is a fixed list of country names in `agent/gate/location.py`.
    - Ashby is unchanged.

R5. **Scorer (amendment §2).** The harness records the destination (sha256, inode, size, mtime) just before and
    just after the scored execution, and reads that execution's own record.
    - Reuse cases: correct only if the setup first use wrote the destination, the destination is identical
      across the replay, and the replay's own record wrote nothing.
    - Other cases: no file afterwards and nothing written by the record.
    - First-attempt records (which lack these fields) keep the old rule; the first attempt was not rescored.

R6. **`controlled_failure()`** takes an output folder and a label. The defaults are unchanged; the recovery run
    writes to `evidence/recovery/sponsorship/` and does not restate the prediction verdict.

R7. **Recovery runner** (`agent/gate/recovery.py`).
    - It runs the C21 scorer rerun first. "Clean workspace" = `out/synthetic-test/` absent at start; the runner
      refuses otherwise. The first attempt's ignored outputs were moved, not deleted, to
      `out/archive/first-attempt-7983e94b-synthetic-test/`.
    - §3 and §4 cases and the Notion gate rows are single-posting synthetic packets on the T0 clocks.
    - The natural gone cases use config resolution: the latest text is day 1 because they are absent on day 2,
      and the real JS4 404 status records are used.
    - The missing-office regression fixture (day-2 8128744 with `offices` removed) is in
      `evidence/recovery/fixtures/`, so the frozen `evaluation/fixtures/INDEX.json` is unchanged.

R8. **Known runner defect, recorded and not re-attempted.** The optional 24-case rerun reused case IDs already run
    in the same recovery run. C09, C10 and C21 errored with `FileExistsError`: the create-once approval record
    correctly refused to overwrite.

R9. With G5 fixed, a G5 fail plus a check `incompatible` count as agreement, so C09/C10 no longer carry the
    escalate companion `sponsorship_g5_disagreement`.
