# Submission checklist — every requirement, its evidence, and its status

Audited 2026-12-19 against
[`assignments/assignment-final-project.md`](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/assignments/assignment-final-project.md)
and the four linked grading policies:
[ai-policy](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/ai-policy.md) ·
[frictional](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/frictional.md) ·
[github-submission](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/github-submission.md) ·
[relative-quartile](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/relative-quartile.md).

**Status key.** ✅ done and verifiable · ⚠️ partial, named below · ❌ absent ·
👤 **requires Ashwin personally** — Claude must not do it.

A note on the point values: the assignment's own table (25 / 25 / 50) scales the policy
pages, which are written as 10 / 10 / 20 out of 100. The policy pages also say
`fall-2025/`; the assignment says `fall-2026/first-name-last-initial/final-project/`, which
is what this folder is. Where the two disagree, the assignment governs.

---

## A. Implementation and explanation — 150 points

### A1. A working agentic system — 40 points

| Requirement | Evidence | Status |
|---|---|---|
| a **loop**: observes, decides, acts, records, stops | [`agent/loop.py`](../agent/loop.py); per-step journal in every `steps.json` | ✅ |
| **exits you designed** | `stop_reason` ∈ supported, insufficient_evidence, tool_error, step_budget, time_budget; all six observed in real runs | ✅ |
| a **budget** | step budget 8, time budget 900 s, per-call deadline, prompt char budget against `input_token_ceiling()` | ✅ |
| **tools** | three read-only: `read_logs`, `read_traces`, `read_deploys` ([`agent/tools/`](../agent/tools)) | ✅ |
| **permission policy enforced in code** | [`agent/policy.py`](../agent/policy.py); a name off the list exits 2; `python3 -m agent tools` prints the allow-list | ✅ |
| **memory or state** | the run folder is the state: `evidence.json`, `claims.json`, `steps.json`, `manifest.json`, and the snapshot of `logs/ traces/ deploys/` | ✅ |
| a **stop condition that is not "the model said it was done"** | budgets and the checker; `supported` still requires every citation to resolve | ✅ |
| **runs from a fresh clone** | [`packet/artifact.md`](../packet/artifact.md) §3 | ⚠️ never executed on a second machine — see F4 below and G6 |
| **tests** | 962, `python3 -m unittest`; floor checked externally by `scripts/verify_suite.py` | ✅ |

**Gaps:** the fresh-clone claim has only ever been exercised on this Mac.

### A2. Evaluation — 30 points

| Requirement | Evidence | Status |
|---|---|---|
| **a held-out set** set aside before tuning | 7 of 18 scenarios, `split: held-out` in [`faults/catalogue.json`](../faults/catalogue.json), written before any run | ✅ |
| run **after** a freeze | `freeze-1-2026-12-18`, 19 files, [`eval/FREEZE.md`](../eval/FREEZE.md), `scripts/verify_freeze.py` | ✅ |
| held-out actually run | attempt 1 lost to system sleep ([`eval/HELD-OUT-ATTEMPT-1.md`](../eval/HELD-OUT-ATTEMPT-1.md)); attempt 2 in progress | ⚠️ in flight |
| **at least five deliberate failure cases** | `deliberate_failure: true` on `bad-config-deploy-02`, `exhausted-connection-pool-02`, `stale-cache-02` (dev) and `queue-backlog-02`, `slow-query-02` (held-out) | ⚠️ 5 declared; individual verification write-up outstanding |
| **honest statement of what the sample can and cannot show** | [`eval/DEV-RESULTS.md`](../eval/DEV-RESULTS.md) limitations, 7 items | ✅ |
| **claims no stronger than the evidence** | three numbers never merged; `unscored` is 0 in every arm; a test fails the build on a headline percentage | ✅ |

**Gaps:** two of the five deliberate failures are held-out, so their verification cannot be
written until attempt 2 lands.

### A3. Control — 30 points

| Requirement | Evidence | Status |
|---|---|---|
| **human gate bound to what the approver saw** | `fingerprint = sha256(diagnosis + action + evidence_version + world_version)`; approval names the first 12 chars | ✅ |
| exercised by a person, not a fixture | Ashwin's live sequence: approve → `fingerprint_changed` → `approval_spent`, in `evidence/approvals/gate-log.jsonl` | ✅ |
| **data boundary** | [`packet/data-boundary.md`](../packet/data-boundary.md), [`docs/DATA-POLICY.md`](DATA-POLICY.md); all data synthetic | ✅ |
| **action-surface map** | [`packet/action-surface-map.md`](../packet/action-surface-map.md) | ✅ |
| **ownership and the things it must never do** | [`packet/brief.md`](../packet/brief.md) | ✅ |

### A4. The controlled failure and the audit — 20 points

| Requirement | Evidence | Status |
|---|---|---|
| **predicted first** | `contracts/CONTRACT.md` §6, written before any module | ⚠️ contract and first code landed in one commit; `packet/premortem.md` §1 says so |
| **triggered on purpose** | `python3 -m tracecase change-demo` | ✅ |
| **caught by an independent check** | release refused `fingerprint_changed`, then `approval_spent` on retry | ✅ |
| **recovered with review** | [`docs/CONTROLLED-FAILURE-RECOVERY.md`](CONTROLLED-FAILURE-RECOVERY.md); Ashwin performed the recovery himself | ✅ |
| **audit note** with findings judged by you | [`packet/audit-note.md`](../packet/audit-note.md) §2 | ⚠️ **F1–F3 ruled; F4, F5, F6 open** 👤 |
| **Gap Account** | §4, G1–G6 | ⚠️ needs your sign-off on what you are claiming not to know 👤 |

### A5. Packet integrity and the decision — 15 points

| Requirement | Evidence | Status |
|---|---|---|
| **ten linked documents** | all ten in [`packet/`](../packet) | ✅ |
| **whose links hold** | `python3 scripts/claimcheck.py` — 450 links, 0 broken | ✅ |
| **the sign-off with real "Not checked" entries** | no `SIGNOFF.md` exists | ❌ 👤 |
| **the driver's seat** | [`SOURCES.md`](../SOURCES.md), [`MY-WORDS.md`](../MY-WORDS.md) | ⚠️ needs the update in item 7 |
| **ship / narrow / defer / stop, evidence-based** | [`packet/transfer-reflection.md`](../packet/transfer-reflection.md) | ❌ 👤 the decision is yours |

### A6. The demo and the stranger run — 15 points

| Requirement | Evidence | Status |
|---|---|---|
| **recording, ≤ 5 minutes**, narrated as yourself | none exists | ❌ 👤 |
| recording **shows what it claims** | — | ❌ 👤 |
| filename + SHA-256 in the repo, MP4 kept out of git | — | ❌ 👤 |
| **`STRANGER-RUN.md`** | exists, says `NOT YET PERFORMED` | ❌ 👤 |
| a README that survives a stranger | untested | ⚠️ |

---

## B. Frictional — 25 points

| Criterion | Evidence | Status |
|---|---|---|
| your attempts | [`FRICTIONAL.md`](../FRICTIONAL.md) | ⚠️ two sections marked *Ashwin, pending* 👤 |
| friction and response, not invented | same | 👤 |
| human and AI contributions | same + [`SOURCES.md`](../SOURCES.md) | ⚠️ |
| learning and uncertainty | same | 👤 |
| traceable to commits, prompts, tests | dated entries; 37 commits | ⚠️ |

**Claude must not write these.** An earlier attempt to draft first-person entries in Ashwin's
voice was blocked, correctly, and is recorded in `SOURCES.md`.

---

## C. GitHub version posting — 25 points

| Criterion | Evidence | Status |
|---|---|---|
| correct location | `fall-2026/ashwin-t/final-project/` | ✅ |
| complete, organised; caches omitted | 1,125 tracked files; **0 tracked caches, `.pyc`, `node_modules` or `.DS_Store`** | ✅ |
| usable README | [`README.md`](../README.md) | ⚠️ gate walkthrough uses the failed `demo-integration` run — see item 2 |
| identifiable submitted revision, **pushed** | **37 commits local, 0 pushed** | ❌ 👤 push is yours to authorise |
| Canvas names the exact commit + run instructions | not yet submitted | ❌ 👤 |
| recording link, filename, checksum | no recording | ❌ 👤 |
| no credentials, restricted data, private conversations | `git grep` finds **no email address, no credential, no token** | ✅ |
| machine-specific paths | deliberate per C-017.3; `presentation/` copies are clean | ✅ see below |

**The absolute-path finding, corrected.** My first reading of this called it an open issue. It
is not: **C-017.3 already decided it deliberately on 2026-12-17.** Files on disk keep their
absolute paths on purpose — *"the originals are the measurement record, and a record someone has
been through with a text editor is not evidence of anything"* — and three mechanisms carry the
submitted surface instead:

| mechanism | covers |
|---|---|
| `api/server.py` collapses the home prefix to `~` over the whole serialized body | every API response, at the one point they all pass through |
| `web/e2e/console.spec.ts` | asserts no screen renders a `/Users/` path |
| `scripts/sanitize_presentation.py` | writes sanitised **copies** under `presentation/`, with `--check` failing if one is stale |

What *was* genuinely wrong: the sanitiser's `SUBMITTED` list named `results/dev-A.json` by hand,
so `results/dev-B.json` and both held-out reports had no sanitised copy and the list stayed
correct-looking while three went missing. Fixed 2026-12-19 by building the list from the
directory, which cannot fall behind. `presentation/` now holds all four reports and all eleven
packet documents, and `grep -r "/Users/ashwinthankachan" presentation/` returns nothing.

Remaining, and genuinely a judgement call: the three pasted terminal lines in
`packet/artifact.md` (a Maven home and two Docker socket errors). The sanitised copy at
`presentation/packet/artifact.md` already redacts them; the original keeps them because it is
quoted output. Nothing further is needed unless you want the tracked original changed too.

## D. Relative Quartile — 50 points

Not a checklist: assigned by the instructor after reviewing the cohort. What it compares, and
where this project stands:

| What reviewers compare | Where it is strong | Where it is weak |
|---|---|---|
| specificity and contribution | 22 numbered contract changes, each with the rejected alternative | — |
| execution and evidence | 962 tests, a live 7B model, a human scoring pass, a freeze that verifies | n = 11 dev, no variance, single rater |
| understanding and judgment | the three numbers never merged; the citation ladder | the agent's diagnosis accuracy is low and is reported as such |
| refinement and communication | ten linked documents, 0 broken links, a console | no recording yet |
| honesty about verification | the withdrawn latency claim, the preserved failed attempt, the corrected audit note | — |

---

## E. Cross-cutting rules

| Rule | Status |
|---|---|
| **honesty rule** — past tense only for what ran | ✅ enforced; `sanitize_presentation.py --check` in CI-style use |
| every mock-up and seeded run labelled | ✅ the replay transcript says so in its own `note` |
| **no real data** — synthetic and a fictional persona | ✅ gate evidence uses "Priya Raman, on-call engineer" |
| able to explain any line | 👤 yours |
| `SOURCES.md` names what Claude contributed | ⚠️ needs the item-7 update |
| third-party licences | ⚠️ Python is stdlib-only; the web app has npm dependencies that are not yet listed |

---

## F. What is left, in order

| # | Item | Owner |
|---|---|---|
| F1 | attempt 2 finishes; report held-out separately from dev | Claude |
| F2 | verify the five deliberate failure cases individually | Claude (2 of 5 blocked on F1) |
| F3 | replace the `demo-integration` walkthrough with a verified one | Claude |
| F4 | clean-clone verification into a temp directory | Claude |
| F5 | reconcile README + ten packet docs with the implementation | Claude |
| F6 | "what changed since the October pitch and why" | Claude drafts facts, 👤 you own the reasons |
| F7 | `SOURCES.md`: contribution boundaries, licences | Claude |
| F8 | packaging checklist, five-minute demo plan, stranger-run instructions | Claude |
| F9 | **F4, F5, F6 audit rulings** | 👤 |
| F10 | **`SIGNOFF.md`** — what you checked, what you did not, what you are not claiming | 👤 |
| F11 | **`FRICTIONAL.md`** — the two pending sections | 👤 |
| F12 | **ship / narrow / defer / stop** | 👤 |
| F13 | **the recording** | 👤 |
| F14 | **the stranger run** | 👤 |
| F15 | **push, and the Canvas submission with the commit hash** | 👤 |
