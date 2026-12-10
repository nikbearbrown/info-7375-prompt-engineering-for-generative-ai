# Job-Search Agent 5: the Gate, the Register, and the Supervised Run

**Student:** Aditya Raj (`aditya-r`) · **Course:** INFO 7375 · **Assignment:** JS5 (Chapters 13–15)
**Folder:** `fall-2026/aditya-r/js5-gate-register-run/`
**Persona:** Priya Nair, **fictional**. No real résumé, contact or tracker is used.

**What the agent does:** it turns three public job boards, observed on 2026-12-06, into **one exact proposal** for Aditya to approve, refuse, defer or escalate. A yes counts only for that proposal's fingerprint, scope and expiry, and it permits one local file. It **never** applies, emails, messages, logs in or fetches anything.

**The outcome, in Aditya's own decisions (2026-12-10):**
- he **DEFERRED** the proposal `da9e8562…`;
- the corrected proposal `3c7397bd…` (X1) is **unapproved**, by his choice;
- his decision on the agent is **NARROW**: use it to collect leads and passages, and check availability, duties, workplace and experience himself;
- the sign-off is **WITHHELD**.

> **Before publishing:** Aditya decided (R1) to **ask course staff** before any new public republication of the raw captures. Pushing this folder republishes them (the files are listed in [REGISTER §1](REGISTER.md#endpoint-terms)). The question is open.

## Start here: one posting, from source record to gate decision (S50)

| Step | Open | What you see |
|---|---|---|
| 1. The raw record | `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz`, `jobs[24]` (LIVE 2026-12-06T20:54:51Z by JS4; body sha256 `22ceced960bf…`, which equals its sidecar) | `isRemote: true`, `workplaceType: "Hybrid"`, `location: "San Francisco, California"`, `#LI-Onsite` in the text |
| 2. The filter and the screen | `out/runs/production/screen.jsonl`, the row for key `ashby:notion:85947779-6b87-466a-98bc-30a640448c28` | frozen JS3 filter: `R 2 + S 0 + T 3 + E 3 + Y 0 = 8`, keep. Screen: **DEFER**, `LOCATION_CONFLICT` |
| 3. The proposal | [`out/runs/production/PROPOSAL.md`](out/runs/production/PROPOSAL.md) → "NOT COVERED BY THIS DECISION: needs a person" | S50 is **not** covered. The question goes to Priya: "Would you take this role if it is hybrid or on-site in San Francisco, California?" |
| 4. The independent check | [`out/runs/production/check.json`](out/runs/production/check.json) | S50's workplace claim "conflicting" is OK against the raw bytes |
| 5. The gate, when the agent gets S50 wrong | [`evidence/controlled_failure/README.md`](evidence/controlled_failure/README.md) | a planted reader says "Fully remote". The checker says **CONTRADICTED**. The original approval, presented against the changed proposal, is **STALE** (G4 + G7 + G8). |
| 6. Aditya's decision | [`decisions/D-20261210-01.json`](decisions/D-20261210-01.json); [audit-note §6](packet/audit-note.md#6-sign-off--job-search-agent-5) | he read S50's raw fields himself ("…True Hybrid True") and **deferred** the proposal. The gate's answer: `DEFERRED`. S50 stays "needs a person". |

**Check S50 yourself, without any JS5 code:**

```bash
python3 -I -c "import gzip,json;j=json.load(gzip.open('raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz'))['jobs'][24];print(j['title'],'|',j['location'],'| isRemote',j['isRemote'],'| workplaceType',j['workplaceType'],'| #LI-Onsite in text:','#LI-Onsite' in j['descriptionHtml'])"
```

## Final report (each claim → [claims/CLAIMS.md](claims/CLAIMS.md))

- **C01.** Three public boards (Databricks, Figma, Notion) were observed on 2026-12-06, with 1,154 postings in all. The frozen JS3 filter v1.1 kept 13 and could not read 1.
- **C02.** The screen evaluated those 14, plus the 5 JS3-shortlisted postings that were absent from their boards' 2026-12-06 captures: 19 in all. It skipped 15 of 19 (78.9 %), sent 2 to a person and included 2.
- **C03.** On the frozen 19-item evaluation set, the agent skipped 10 (52.6 %), above the 50 % target. 17 of 19 rows matched the expectations frozen before any JS5 code was committed.
  - **With A1, 10/19 (52.6 %). Without A1, 8/19 (42.1 %), below the target** (review RF5).
  - Two of the 10 skips, R04 and P01, rest only on the persona supplement A1. Aditya accepted A1 for this supervised run as "a fictional assumption about Priya".
  - These are eval-set figures. The production screening figures are C02.
- **C04.** Both disagreements were predicted before the code:
  - keyword stuffing (P05) fooled the agent into including it;
  - the prompt injection (P06) was deferred, not included.
- **C05.** The proposal covers exactly two postings, both Figma roles that "can be held from one of our US hubs or remotely in the United States". Both state 5+ years of experience. Priya has 0 full-time years and an 8-month co-op.
- **C06.** S50 goes to a person, Priya, because its workplace signals conflict.
- **C07.** For the covered and deferred postings, an independent checker re-read the raw captures.
  - **What it verified:** every quoted sentence and every cited raw field; the title, location and observation; that no "remote" claim is contradicted by a structured or tag-level on-site/hybrid signal; and the authorization reading.
  - **What it shares with the screen:** the on-site signal definitions (review RF11). It does not check the "in the US" part of a remote claim.
  - **Result:** `PASS_WITH_FLAGS`, with two whitespace-only pay-quote flags.
  - **What it does not judge:** the level or pay wording, the score, or the prior labels.
- **C08.** An approval is bound to fingerprint `da9e85621a96d7ed8f01dc75eb8766dd115697f45192a9b481a2534bafefef8e` and expires at 2026-12-13T20:54:51Z.
- **C09.** In tests with synthetic decisions:
  - changing one posting, the scope or the batch makes an old approval STALE;
  - a board off the allow-list is SCOPE_INVALID;
  - the expiry boundary is exact to the second.
- **C10.** The controlled failure was triggered after a dated premortem.
  - **The catch:** the independent checker caught the planted "Fully remote" claim, and the gate refused both synthetic approvals.
  - **The predictions:** all six locked predictions held, and the recovery was byte-identical.
  - **What was not blind:** the headline catch. The planted path had been smoke-run once before the premortem, and this is disclosed.
- **C11.** No JS5 code path makes a network request, and JS5's own modules import no network module.
  - The inherited JS1 `board.py`, imported for its parsers, does import `urllib.request` and defines an unused `fetch()` (review RF4).
  - A full run and the eval run passed with sockets and that `fetch` disabled.
  - JS5 has no code that applies, emails, messages or logs in.
- **C12a.** The proposal contains no email address or phone-number pattern. Personal names in posting texts were not checked.
- **C13.** Each covered posting was present in its board's 2026-12-06 capture. That says nothing about whether it is open today.
- **C14.** All tests passed in the last recorded run, `evidence/test_runs/` (the newest file). The clean extraction of the submitted commit re-runs them; the Canvas text gives that run's count.
- **C16.** The read-only review found two gate defects:
  - RF1: a synthetic decision could create the real approval file through the CLI;
  - RF2: a refusal did not block a later approval.
  Both were reproduced, then fixed, and regression tests were added. Aditya judged all 13 findings genuine.
- **C15.** Aditya **deferred** the proposal `da9e8562…` (2026-12-10T04:59:23Z), and the gate recorded `DEFERRED`. He then decided NARROW. The decision, as he wrote it, is in [packet/transfer-reflection.md](packet/transfer-reflection.md).
- **C17.** After X1, the corrected proposal `3c7397bdec11326666c1d5877a392d45a739f8dfc99fb2637f85a9f660468e95` (rules S1.1) reproduces every quote exactly.
  - Its check is `PASS`, and it has the same two covered items.
  - It has **no decision**: his DEFER, presented against it, is `STALE`.
- **C18.** A second controlled failure, PM-2, was predicted (`61df12b7`) before any of its code or runs.
  - **What it showed:** a consistently tampered capture passed the run, the checker and the gate. Only the checkpoint-0 provenance manifest caught it.
  - **What changed:** inputs and G3 now enforce the manifest, and the same tamper is refused.
  - **The technical review** (a separate Claude agent, not Aditya) found that the first fix was narrower than its criterion. Two tamper variants, a path moved out of `raw/` and a listed input outside `raw/`, still passed.
  - **The revised fix** refuses both, plus three more variants (5 regression tests, failing before and passing after).
  - **Predictions:** Q-a to Q-e held.
  - **Still open:** rewriting the manifest as well defeats it.

**Removed claim:** the v0 claim "no personal data about anyone other than Aditya" was an **orphan** and was removed. Why its evidence was insufficient: [CLAIMS.md](claims/CLAIMS.md).

## Language, toolchain, setup

- **Python 3.12.8, standard library only.** There is nothing to install, and tests use `unittest` (pytest will also collect them).
- **Platform:** macOS arm64, git 2.39.3.
- **No model calls at runtime, and no network access.**
- **Who wrote it:** Claude Code 2.1.310 (model `claude-opus-5-5`) wrote the code and the drafts ([SOURCES.md](SOURCES.md)).

```bash
cd fall-2026/aditya-r/js5-gate-register-run        # or the extracted ZIP folder
python3 --version                                  # 3.12.x
```

## Exact commands (all offline, run from this folder)

```bash
python3 -m unittest                                 # all tests
python3 -m js5 run                                  # the reviewed proposal (rules S1) -> out/runs/production/ (byte-identical on rerun)
python3 -m js5 run --rules S1.1 --name corrected    # the corrected proposal (X1) -> out/runs/corrected/
python3 -m js5 show out/runs/production/proposal.json      # the full view + recomputed fingerprint
python3 -m js5 eval                                 # frozen evaluation set -> eval/results/rows.csv, summary.json
python3 -m js5 failure                              # controlled failure PM-1: trigger, gate, recovery -> evidence/controlled_failure/formal/
python3 -m js5 failure2                             # controlled failure PM-2 (consistent tamper, temporary copy) -> evidence/controlled_failure_2/formal/
python3 scripts/verify_manifest.py                  # every inherited file's bytes vs MANIFEST.sha256 (checkpoint 0)
python3 scripts/check_claims.py                     # recompute every number in the claim graph (imports nothing from js5)
python3 scripts/check_links.py                      # every relative link and #anchor, exact case
python3 -m js5 decision-template out/runs/production/proposal.json   # what a decision must contain
python3 -m js5 gate out/runs/production/proposal.json decisions/D-20261210-01.json --now 2026-12-10T04:59:23Z   # Aditya's decision -> DEFERRED
sh scripts/package.sh                               # (repository only) build the ZIP from HEAD and compare it with the commit
sh scripts/clean_extract_check.sh <zip>             # all of the above in a fresh extraction, compared with the committed outputs
```

**Verifying the manifest:** `awk '{print $1"  "$2}' MANIFEST.sha256 | shasum -a 256 -c`. The `<- source` suffix is provenance.

**Pausing:** `touch PAUSED` stops everything except `python3 -m js5 status`, and `rm PAUSED` resumes.


## What actually ran (2026-12-10 UTC), and what kind of run each was

| What | Label | Evidence |
|---|---|---|
| Board captures of 2026-12-06 | **LIVE when made, by JS4**; **REPLAYED** here, unchanged | `raw/`, [MANIFEST.sha256](MANIFEST.sha256) |
| Production proposal | REPLAY | [`out/runs/production/`](out/runs/production/PROPOSAL.md) |
| Frozen evaluation set: 13 real, 6 **PLANTED** | REPLAY + PLANTED | [`eval/results/`](eval/results/rows.csv) |
| Controlled failure PM-1 | **PLANTED** defect; **SYNTHETIC** decisions | [`evidence/controlled_failure/`](evidence/controlled_failure/README.md) |
| The checker's first run, which FAILed on two pay quotes | REPLAY (unplanned) | [`evidence/first_checker_run/`](evidence/first_checker_run/README.md) |
| Corrected proposal (X1, rules S1.1), unapproved | REPLAY | [`out/runs/corrected/`](out/runs/corrected/PROPOSAL.md) |
| Controlled failure PM-2 (predicted first) | **PLANTED** tamper in a temporary copy; **SYNTHETIC** decisions | [`evidence/controlled_failure_2/`](evidence/controlled_failure_2/README.md) |
| Tests | DET; every decision in them is SYNTHETIC, except the test that replays Aditya's recorded decision | [`evidence/test_runs/`](evidence/test_runs/) (newest file) |
| Read-only review of the frozen candidate `bee196ae` (13 findings) | **MODEL** (a separate Claude Code agent) | [`review/REVIEW_2026-12-10.md`](review/REVIEW_2026-12-10.md) |
| PM-2 technical review | **MODEL** (a separate Claude Code agent) | [`review/PM2_REVIEW_2026-12-10.md`](review/PM2_REVIEW_2026-12-10.md) |
| Aditya's three checks (fingerprint, S50's raw record, PM-1 replay), 2026-12-09 23:52:14 EST | **HUMAN**, his terminal | [audit-note §6](packet/audit-note.md#6-sign-off--job-search-agent-5) |
| Aditya's decisions (received 2026-12-10T04:59:23Z) | **HUMAN** | [`decisions/`](decisions/D-20261210-01.json), [audit-note](packet/audit-note.md), [transfer-reflection](packet/transfer-reflection.md) |

## Where every required deliverable is

| Requirement | File |
|---|---|
| README (language, toolchain, commands, what ran) | this file |
| APPROVAL.md, the gate code and its tests | [APPROVAL.md](APPROVAL.md); [`js5/gate.py`](js5/gate.py), [`js5/canon.py`](js5/canon.py), [`js5/proposal.py`](js5/proposal.py), [`js5/screen.py`](js5/screen.py), [`js5/checker.py`](js5/checker.py); [`tests/`](tests/); the test matrix in [packet/gates.md](packet/gates.md) |
| Evaluation set and skip rate | [`eval/EVAL_SET.json`](eval/EVAL_SET.json) (frozen) → [`eval/results/rows.csv`](eval/results/rows.csv); [packet/evidence.md §4](packet/evidence.md#4-the-frozen-evaluation-set) |
| REGISTER.md | [REGISTER.md](REGISTER.md) |
| Controlled-failure record | [packet/pre-mortem.md](packet/pre-mortem.md) → PM-1 [evidence/controlled_failure/](evidence/controlled_failure/README.md) and PM-2 [evidence/controlled_failure_2/](evidence/controlled_failure_2/README.md) |
| Claim-to-evidence graph | [claims/CLAIMS.md](claims/CLAIMS.md), [`claims/graph.json`](claims/graph.json), [`scripts/check_claims.py`](scripts/check_claims.py) |
| The ten-document packet | [brief](packet/brief.md) · [data-boundary](packet/data-boundary.md) · [action-surface map](packet/action-surface-map.md) · [plan](packet/plan.md) · [gates](packet/gates.md) · [pre-mortem](packet/pre-mortem.md) · [evidence](packet/evidence.md) · [artifact](packet/artifact.md) · [audit-note](packet/audit-note.md) · [transfer-reflection](packet/transfer-reflection.md) |
| Audit note with the Gap Account | [packet/audit-note.md](packet/audit-note.md) |
| Decision and transfer reflection | [packet/transfer-reflection.md](packet/transfer-reflection.md) |
| Sign-off | [packet/audit-note.md §6](packet/audit-note.md#6-sign-off--job-search-agent-5) |
| SOURCES.md · FRICTIONAL.md | [SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md) |

## Rubric cross-check (each item → where it is, and the limit recorded against it; no grade is predicted)

| Component (points) | Where | Recorded limit |
|---|---|---|
| **Gate (14):** fingerprint, expiry, scope, refusal, deferral, evaluation set, skip rate | [APPROVAL.md](APPROVAL.md) §2–§13 (written first, `958505aa`); [`js5/gate.py`](js5/gate.py); [gates matrix](packet/gates.md); Aditya's real **DEFER** ([`decisions/`](decisions/D-20261210-01.json)); [eval rows](eval/results/rows.csv): 10/19 (52.6 %) with A1, 8/19 (42.1 %) without | the 19 cases are hand-picked by the screen's author; P05 fooled the screen; the decision record is not authenticated |
| **Register (10):** data, owners, never-list, people and consent, deferral case | [REGISTER.md](REGISTER.md) §1–§5. Roles accepted by Aditya; R1 open | names inside posting texts not checked; the providers' terms of service not read |
| **Controlled failure (12):** predicted, triggered, independent check, reviewed recovery | PM-1: [pre-mortem](packet/pre-mortem.md), [casebook](evidence/controlled_failure/README.md), recovery accepted by Aditya. PM-2: predicted before code, [casebook](evidence/controlled_failure_2/README.md), technical review and revised fix | PM-1's headline was not blind (order slip); PM-2 reviewed by a Claude agent, not by Aditya, and the revision not re-reviewed |
| **Graph, packet, audit, Gap Account (12)** | [claims/CLAIMS.md](claims/CLAIMS.md) (orphan C12 removed; 20 recomputations); the ten [packet](packet/brief.md) documents; [audit-note](packet/audit-note.md) §1–§5; Aditya's Gap Account in §5 | the review saw the predictions (RF6); a blind re-review was not run |
| **Decision and transfer reflection (6)** | [transfer-reflection](packet/transfer-reflection.md): Memo A (Claude), Memo B (Aditya: **NARROW**) | Memo A's criteria are Claude's; he gave no weights |
| **Sign-off (6)** | [audit-note §6](packet/audit-note.md#6-sign-off--job-search-agent-5): Checked (his three checks), How, Cleared by, Not checked (four of his), Not claiming, **WITHHELD** | — |
| **Frictional (10)** | [FRICTIONAL.md](FRICTIONAL.md): [Claude] entries 1–21, [Aditya] entries A–C, each with commits, tests or outputs | Claude's entries come from the session; the transcript itself stays local |
| **GitHub / Canvas match (10)** | `scripts/package.sh` (the ZIP from one commit, compared with that commit's tree); `scripts/clean_extract_check.sh` | **pushing and the Canvas upload are pending** (Aditya's acts); R1 is to be resolved before publishing |

## Privacy

- **What is in this folder:** public postings, synthetic records, and Aditya's own published labels and words ([REGISTER §1](REGISTER.md#1-data-every-source-and-file)).
- **What stays local:** the Claude Code transcript, the assignment PDFs and the old local folders. They are not in this folder or the ZIP.
- **Checked before each commit:** a scan for home paths and the email address.
- **Not checked:** personal names inside the posting texts.
