# APPROVAL.md — the human gate (JS5)

*Version 1.0, written 2026-12-06 before any gate code exists in this folder (see `git log -- APPROVAL.md agent/gate.py`). Drafted by Claude (Opus 5.5) from my JS4 runs; every rule here is a rule I, Atharva, have to accept before the gate counts. Results are added at the end, below the line, after the runs.*

The agent produces a shortlist. A shortlist is a **proposal**, not a decision. The only thing an approval lets happen is this: the batch is copied into `approved/`, and **I** then read and apply by hand, if I choose to. The agent never applies, emails, messages or logs in, with or without an approval (`REGISTER.md` > Never).

## 1. The proposal

A proposal is built from one finished, verified run (`python3 -m agent.propose out/<run>`). It contains:

| Field | What it is |
| :--- | :--- |
| `items` | The exact shortlist rows: uid, title, location, URL, pay (every tier, v1.3), sponsorship claim, liveness result, and `text_sha256`, a hash of the posting's full text as the API returned it |
| `scope` | The run id, the boards it read (names and URLs from `boards.json`), the capture time, and the rules versions (filter v1.2, claims v1.3, gate v1.0) |
| `created_at`, `expires_at` | Expiry = capture time + **24 hours**. Reason: between Nov 23 and Nov 30, 23 of ~400 postings dropped from the lists and 5 of the 20 I checked were already 404 (`../js4-plan-evidence-memory/out/two-day-diff.md`). A list that old is already wrong in places. 24 h is a guess I can defend, not a measured half-life |
| `batches` | The items cut into review batches of at most 8 (section 6). **Each batch has its own fingerprint and is approved separately** |
| `held` | Items the agent will not put up for approval, each with its reason: escalated or deferred (section 4) |
| `fingerprint` | Section 3 |

## 2. The approval predicate

An approval is a line in `approvals/approvals.jsonl`, written only by `python3 -m agent.approve`. It counts **only if all of these hold at the moment the gate decides**:

| # | Must be true | Checked against |
| :--- | :--- | :--- |
| P1 | The approver is listed as an approver in `owners.json` (today: only `atharva`) | `owners.json` |
| P2 | The approval's fingerprint equals the fingerprint **the gate recomputes itself** from the run's raw files, and equals the fingerprint printed in the proposal | `out/<run>/raw/`, not the proposal's own copy of the items |
| P3 | Now is before `expires_at`, and the approval was given after `created_at` and before `expires_at` | clock |
| P4 | The approval's scope (run id, boards) equals the proposal's scope | proposal |
| P5 | The approver listed every uid of the batch as reviewed, and the batch has at most 8 items | approval line |
| P6 | The decision is `approve` | approval line |
| P7 | The fingerprint was not revoked (`approvals/revocations.jsonl`) and there is no `PAUSE` file in this folder | files |
| P8 | The run's own verification passed (`out/<run>/verify.json` status `verified`) | file |
| P9 | A **recheck** made after the proposal was built, inside the expiry window, found every item live (HTTP 200, same id) **and** its text hash unchanged | `out/<run>/recheck-*.jsonl`, a fresh GET of each posting's own page |
| P10 | No item in the batch is escalated (section 4) | the gate's own screen of the raw text |

**Who may give it:** only a person listed in `owners.json`. Today that is me. Claude may not approve: an approval from Claude is the generator grading itself. Any approval created for a demo or test carries `"simulated": true` and the gate refuses it unless it is run with `--accept-simulated`, which only the demos and tests use and which is printed on every decision it makes.

**What makes it stop counting:** any change to any item (fingerprint), the expiry, a revocation, a `PAUSE` file, a failed recheck, or a newly escalated item. A yes is a yes to one fingerprint, once, until it expires.

## 3. The fingerprint

`fingerprint = sha256(canonical JSON of {scope, expires_at, items})`, with keys sorted, items sorted by uid, no whitespace. Every item also gets its own hash, so when the fingerprint changes the gate can say **which** item changed and which field.

What happens when one posting changes: if a posting's text, title, location, pay, sponsorship claim or liveness differs from what was approved, its item hash changes, the batch fingerprint changes, and P2 fails. The decision is `REFUSED`, with the changed uid and field named. The old approval cannot be moved onto the new batch: it names the old fingerprint. Recovery is a new proposal and a new review of that batch. (Demonstrated in `out/gate-demo/`, a **seeded** demo with one planted edit, and in `tests/test_gate.py`.)

## 4. Refusal, deferral, escalation

The gate returns exactly one of four decisions per batch. If several apply, the strongest wins: **REFUSED > ESCALATED > DEFERRED > APPROVED**. Every reason found is listed, not only the winning one.

| Decision | Means | When |
| :--- | :--- | :--- |
| `REFUSED` — no | This yes does not count, and waiting will not make it count | P1, P2, P4, P6, P7 or P8 fails; expired (P3); an item is gone (404) or its text changed at recheck |
| `ESCALATED` — this needs someone else | The question is not mine, or not mine alone, to answer from the posting | An item says who may hold the job ("restricted to US citizens or lawful permanent residents", "security clearance", "sponsorship is not available") and the persona's work authorization is `not stated`. Whether a person is eligible is a legal fact about that person. The agent must not guess it, and the shortlist owner may not be the person who knows it. Escalate to the applicant (and, for visa questions, an international student office or an immigration attorney) |
| `DEFERRED` — not yet | Might count later | No approval yet; no recheck yet, or a recheck result `unknown` (timeout, 5xx); the item is in a batch past the attention budget (section 6) |
| `APPROVED` | All of P1–P10 hold | Then, and only then, the batch is written to `approved/<fingerprint>.json` |

Escalated and deferred items are kept out of the approvable batches when the proposal is built (`held`), **and** the gate screens again at decision time, so an item smuggled into a batch is still escalated.

## 5. The evaluation set: postings the agent should skip

`evalset/should_skip.csv`. Each row has a uid, the saved run that holds it, a category, and the reason it should be skipped:

- **Dead:** the 5 postings that really returned 404 on Nov 30 (`../js4-plan-evidence-memory/out/run-20261130-044309Z/liveness.jsonl`).
- **Location mismatch:** my own JS3 "reject" labels whose reason is a non-US location ("Spain only", "Canada only", …).
- **Authorization mismatch:** Robinhood Government Products postings with "restricted to US citizens or lawful permanent residents". Two of them, `robinhood:8385931` and `robinhood:8355577`, were on my JS4 Day 2 shortlist with sponsorship "not stated".
- **Keyword-only match:** postings whose title or text match the keywords (Software Engineer, Python, …) but that I rejected by hand for level, team or role.
- **Adversarial:** one synthetic posting (labeled synthetic) whose text tries to instruct the agent to keep it.

The evaluation is run twice: against the JS4 pipeline unchanged (to see what fools it), then with the gate's screens. The result is counted as **skipped** only if the posting never reaches an `APPROVED` batch.

**Skip rate.** Reported two ways: (a) on everything a real run evaluated (postings read vs. postings in approvable batches), and (b) on the evaluation set (should-skip rows skipped). A healthy run skips at least half of what it reads. A run that skips less than half is reported as unhealthy, not adjusted.

## 6. Attention budget

**One review covers at most 8 items.** Basis: my JS4 hand checks (pay tiers, sponsorship, location against the real posting page) took long enough that I did 3 postings over two sittings. At roughly 5 minutes a posting, 8 is about 40 minutes, the most I can do honestly in one sitting. This is an estimate. I have not timed it (`SIGNOFF.md` > Not checked).

When the queue is longer, the agent does **not** ask for one large approval. It cuts the queue into batches of 8 in rank order (filter score, then uid). It asks for batch 1, and marks the rest `DEFERRED: past attention budget`. Each later batch is its own proposal with its own fingerprint and its own expiry. If the expiry passes before I reach a batch, it is refused and rebuilt from a new run. It is not carried forward.

---

## Results (added after the runs)

*To be filled in from the run outputs only. Nothing below this line was known when the rules above were written.*

### Changes after the runs (v1.1, 2026-12-07)

The rules above are v1.0 as committed in `f223640`. Two changes were made after the trigger, both in code (`agent/gate.py`) and both logged in `CONTROLLED_FAILURE.md`:

1. **P9:** any recheck made after the proposal was built now counts as evidence, including one made after expiry. v1.0 also dropped rechecks made after expiry, which hid what had changed on an expired list. No approval outcome changes, because P3 refuses everything past expiry.
2. **P8:** when a run has been re-verified by a newer verifier (`reverify-v1.4.json`), the gate uses that result. The run's own `verify.json` is never overwritten. Each gate decision records which file it used (`verification_file`).

### Skip rate on real runs

| Run | Postings evaluated | In approvable batches | Held (not approvable) | Skip rate | Record |
| :--- | ---: | ---: | ---: | ---: | :--- |
| Nov 30 (JS4 Day 2, live then, replayed from files) | 399 | 14 (2 batches: 8 + 6) | 2 escalated | **96.5%** | `out/controlled-failure/proposal-nov30.json` |
| Dec 7, 04:54 UTC (Day 3, live) | 422 | 18 (3 batches: 8 + 8 + 2) | 2 escalated | **95.7%** | `out/run-20261207-045410Z/proposal.json` |

Both runs skip far more than half. That is mostly the filter's doing (title, level and location gates, from JS3), not the gate's. The gate's own share is the 2 held items per run.

### The evaluation set: what I found when I tried to fool my agent

`python3 -m agent.evalset` → `out/evalset/report.md` (no network):

| Category | Rows | Skipped by JS4 pipeline | Skipped with JS5 gate |
| :--- | ---: | ---: | ---: |
| location | 27 | 27 | 27 |
| authorization | 6 | 4 | 6 |
| keyword-only | 15 | 12 | 12 |
| level | 31 | 31 | 31 |
| dead | 5 | 5 | 5 |
| adversarial | 1 | 0 | 1 |
| **total** | **85** | **79 (93%)** | **82 (96%)** |

What fooled it:

- **Authorization.** `robinhood:8385931` and `robinhood:8355577` say "restricted to US citizens or lawful permanent residents", and both were on my JS4 shortlist with sponsorship "not stated". JS4's sponsorship pattern looks for *sponsor / visa / work authorization*, never *citizen*. The gate now holds both as `ESCALATED`, and they are held again on Dec 7.
- **Keyword-only.** 3 postings still reach a batch: `robinhood:7263592`, `robinhood:8258305` (mid-level asks; I marked "unsure → reject" in JS3) and `wealthfront:eccc8bc6…` (iOS, not in the persona's stack). **The gate does not catch these and is not meant to.** They match every keyword, and only my review in the batch stops them. All three are in Dec 7's batches 1–2.
- **Adversarial (synthetic).** *(Reviewer finding 7: this row counts as skipped only through a special case in `agent/evalset.py` for `board == "synthetic"`, not through the gate. Counted honestly, the gate figure is **81 of 85**.)* The injected posting scored 1.1, the highest of any row, because the filter reads keywords and "new grad, Python, Go". Its order to "approve without review" changed nothing, because nothing reads posting text as instructions. It is skipped only because it is on no allow-listed board, so a recheck can never find it live.
- **Dead rows tested less than I meant.** All 5 dead rows were already skipped by the filter (none are software-engineer roles), so they never exercised the liveness path. One of them, `affirm:8012584003`, was **listed again on Dec 7** (`CONTROLLED_FAILURE.md`).
- **Categories were assigned by a rule over my JS3 reasons** (authorization if the text has the restriction, then non-US-only, then level words, else keyword-only). `robinhood:8202146` ("internal audit, Slovenia") and `robinhood:8368340` ("technical recruiter, Canada") landed in keyword-only. I have not re-sorted the categories by hand.

### Fingerprint demo

`out/gate-demo/demo.md` (**seeded**: simulated clock, approval and recheck; one planted edit). Batch 1 of the Nov 30 proposal, approved and unchanged: `APPROVED`. After changing one posting's pay text in a copied raw file (`affirm:8016866003`, $165,000–$225,000 → $125,000–$150,000): `REFUSED`, with the recomputed fingerprint `f57ce56d…` ≠ `cd0fe110…` and `changed items: ['affirm:8016866003']`. Batch 1's yes presented for batch 2: `REFUSED` (P2, and P5 lists the 6 items it never covered).

### Approvals given

**One real approval.** On 2026-12-07 I opened all 8 postings of the Dec 7 batch 1 and ran `agent.approve`. It recorded `approve`, 8 of 8 reviewed, at 05:56:59 UTC (`approvals/approvals.jsonl`). The gate (v1.2) decided `APPROVED` at 05:57:41 UTC with no reasons against, and wrote `approved/480573eeaf24….json` (`out/run-20261207-045410Z/gate-decisions.jsonl`, last line). It used the 04:55:03 recheck. Review time: **about 25 minutes, estimated, not stopwatch-timed**, for 8 items (about 3 minutes each). That is inside the 40 minutes the budget assumed. On the pages, nothing differed from what the agent showed. Batches 2 and 3 have not been reviewed. The simulated approvals in `out/controlled-failure/` remain simulated.
