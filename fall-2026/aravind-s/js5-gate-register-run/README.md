# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

INFO 7375, Prompt Engineering for Generative AI, Fall 2026. Aravind Sundaravadivelu (GitHub: AravindKumar2504).
Assignment JS5.

This is layer 5 of the job-search agent I started in JS1. Layer 4 planned, checked its own claims and remembered
across days. Layer 5 puts a person between the shortlist and anything that acts on it: an **approval gate** where
only I can say yes, bound to a fingerprint of the exact postings and checked again against a fresh fetch at the
moment of use; a **register** of every file and place the project's data touches; and a **supervised run** over three
live days, with a failure triggered on purpose and an outside review of the result. The agent never applies, emails,
messages or logs in. Its only output is "Jane's apply queue", a file nobody applies from.

**What I started from:** my JS4 agent (commit `ad94384`, 2026-12-05). JS4's documents, with its README and SOURCES,
are in [js4/](js4/README.md); JS3's in [js3/](js3/), JS2's in [js2/](js2/), JS1's in [js1/](js1/).

**Jane Doe is fictional.** Her profile (`persona/jane-doe.json`) is made up, except one line in its comment about my
own situation, which [REGISTER.md](REGISTER.md) marks as personal, published by me.

**Commit hashes** such as `8b26d34` are commits of this repository,
https://github.com/AravindKumar2504/job-search-agent; each opens at
`https://github.com/AravindKumar2504/job-search-agent/commit/<hash>`, where its date and its files can be checked.
The course folder holds a snapshot of one commit, so the hashes do not resolve there.

## Where each part of the brief is

| The brief asks for | Where it is |
|---|---|
| The approval gate: who may say yes, a fingerprint, expiry, scope, refusal, deferral, escalation, the attention budget | [APPROVAL.md](APPROVAL.md) 1.3 (1.0 written and approved before any gate code, `bde9649`); `job_agent/approval.py`, `job_agent/approval_cli.py`; tests in `tests/test_approval*.py` and my own, [tests/test_aravind_gate.py](tests/test_aravind_gate.py) |
| What happens when one posting changes | my test (posting 2's description changes after my yes: the use is refused and all three postings come back to me); APPROVAL.md cases G3 to G5 |
| An evaluation set that can embarrass the proposal, the skip rate, and trying to fool my own agent | [js5/eval/2026-12-07T044944Z/](js5/eval/2026-12-07T044944Z/README.md): my labels frozen first, [RESULTS.md](js5/eval/2026-12-07T044944Z/RESULTS.md), [AFTER-REVEAL.md](js5/eval/2026-12-07T044944Z/AFTER-REVEAL.md) |
| The independent check | `tools/check_approval.py`, written from APPROVAL.md by helpers that never opened the gate's code ([js5/checker-helper/](js5/checker-helper/README.md)) |
| The register | [REGISTER.md](REGISTER.md); its shape checked by `tools/check_register.py` |
| A controlled failure: predicted, triggered, caught, recovered with review | [js5/CONTROLLED-FAILURE.md](js5/CONTROLLED-FAILURE.md); the recovery is APPROVAL.md 1.2, narrowed in 1.3 |
| The supervised run | [js5/LIVE-DAY-1.md](js5/LIVE-DAY-1.md), [js5/LIVE-DAY-2.md](js5/LIVE-DAY-2.md), [js5/LIVE-DAY-3.md](js5/LIVE-DAY-3.md) (a yes left unused, then refused as expired) |
| The claim-to-evidence graph, with one orphan claim removed | [js5/REPORT.md](js5/REPORT.md), [js5/CLAIM-GRAPH.md](js5/CLAIM-GRAPH.md) (`tools/claim_graph.py`) |
| The ten-document packet | [packet/](packet/): [brief](packet/brief.md), [data-boundary](packet/data-boundary.md), [action-surface map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [pre-mortem](packet/pre-mortem.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [audit-note](packet/audit-note.md), [transfer-reflection](packet/transfer-reflection.md); every inside link checked by `tools/check_links.py` |
| The audit note and the Gap Account | [packet/audit-note.md](packet/audit-note.md); the review itself, word for word, in [js5/review/2026-12-09T075807Z/](js5/review/2026-12-09T075807Z/README.md) |
| The decision and the transfer reflection | [packet/transfer-reflection.md](packet/transfer-reflection.md): **narrow** |
| The sign-off | [js5/SIGNOFF.md](js5/SIGNOFF.md): signed |
| Sources and my log | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |

## Language and toolchain

- Python 3.9 or newer, standard library only: nothing to install. The 781 tests pass on Python 3.12.14 (2026-12-09).
- The live runs read three public job-board APIs with no login (Ashby, Greenhouse and Lever; [SOURCES.md](SOURCES.md)).
  The gate's fresh fetch at use reads the same APIs. Everything else, the tests and every checker included, works
  offline from saved answers.
- git.

## Commands (from the repo root)

```bash
python3 -m unittest discover -s tests -t .
```
781 offline tests, about 80 seconds. One is skipped: the scan of my private folder, which runs only where that folder
exists.

```bash
python3 -m job_agent search --worker W1 & python3 -m job_agent search --worker W2 & wait
```
One live run of both watchers (W1: OpenAI; W2: Verkada, Palantir and a made-up board that answers HTTP 404 on
purpose). Each writes `runs/<run id>/` and the next memory versions in `state/`. No model is called.

```bash
python3 -m job_agent propose
python3 -m job_agent review <proposal id>
python3 -m job_agent decide <proposal id>
python3 -m job_agent use <decision id>
python3 -m job_agent revoke <decision id> --reason "<why>"
python3 -m job_agent gate-status
```
The gate (APPROVAL.md, "Commands"). `propose` builds a proposal of at most 3 postings from the newest saved answers;
`review` writes the review page and prints the confirmation code; `decide` asks for each posting's outcome and reason,
then my name and the code; `use` fetches the boards again and writes Jane's queue only if nothing changed. Exit codes:
0 done, 1 not yet (nothing written), 2 broken input, 3 refused.

```bash
python3 -I tools/check_approval.py --all
```
The independent check of every proposal, decision and queue version. Exit 0 when all pass.

```bash
python3 -I tools/check_register.py
python3 tools/claim_graph.py --check
python3 tools/check_links.py
```
The register's shape, the claim graph (every claim in js5/REPORT.md traced to its record; it reruns my gate test and
the independent check), and every Markdown link inside the repo.

```bash
python3 tools/score_eval.py js5/eval/2026-12-07T044944Z
python3 tools/trick_a_rerun.py
```
The evaluation, scored against my committed labels (it refuses uncommitted labels or a changed seal), and Trick A
rerun with a real posting's address.

```bash
python3 tools/controlled_failure.py
```
The controlled failure, in a temporary copy: the repo and my decision records are never touched.

```bash
python3 tools/mutants.py
```
The planted-mistake run: about 2.5 hours, so it is run in the background. The log of 2026-12-08 is
[js5/MUTANTS-2026-12-08.md](js5/MUTANTS-2026-12-08.md).

```bash
python3 -m unittest tests.test_aravind_gate -v
```
My own gate test.

## What ran (ET)

- **2026-12-06:** APPROVAL.md 1.0, approved 11:09 PM, before any gate code; the gate (11:28 PM), its commands
  (11:36 PM) and the evaluation set drawn before any label (11:51 PM).
- **2026-12-07:** the recorded red-team attack (12:41 AM commit); the independent checker written from the spec;
  APPROVAL.md 1.1, approved 5:47 PM; the checker brought to 1.1 and the gate run against it (6:04 PM).
- **2026-12-08:** the planted-mistake run (1:02 to 3:35 AM, 179 of 179 caught); my gate test (4:35 PM); REGISTER.md
  (4:44 PM); my 20 labels (4:48 PM); my controlled-failure prediction (4:50 PM); the six pre-run packet documents
  (4:56 PM); **live day 1** (4:58 to 5:09 PM: watchers, proposal, my decision, use, independent check); the evaluation
  (5:15 to 5:17 PM).
- **2026-12-09:** **live day 2** (2:12 AM) and the controlled failure (2:14 AM); APPROVAL.md 1.2, my recovery
  (2:19 AM); the last four packet documents (2:37 AM); my prediction of the review (2:57 AM); the outside review
  (2:58 to about 3:05 AM); the claim graph (3:04 AM); my verdicts on its 14 findings (4:29 AM commit); the fixes
  (5:11 AM); APPROVAL.md 1.3 (5:23 AM); my Gap Account (5:46 AM commit); **live day 3** (11:32 PM: watchers, the
  first proposal under 1.3; my decision 11:35 to 11:41 PM, left unused).
- **2026-12-11:** the unused yes refused as expired (9:23 PM); my decision (narrow), my sign-off and my Frictional
  entries (9:28 PM commit).

## Results

- **The gate on live day 1:** 5 postings proposed; I approved 4 and deferred 1 in 3 min 58 s; at use a fresh fetch
  found all 5 unchanged and exactly the 4 were queued; the independent check passed 6 of 6.
- **Live day 3:** 3 postings proposed under the new limit; I deferred 1, approved 1 and refused 1 in 5 min 1 s, then
  left the yes unused. Its use on 2026-12-11 was refused as expired (exit 3): nothing was written and no board was
  fetched. The independent check passed 4, failed 0, before and after.
- **The evaluation:** the agent skipped 12 of 20 cards (60%); my labels skip 13. We agree on 15. 13 of the 20 cards
  were drawn from kinds meant to be skipped, so the 60% follows partly from the draw. Trick B fooled the agent; Trick
  A did not as frozen, and did once a real posting's address was added after the reveal. Over live day 1's saved
  answers the run skipped 1,439 of 1,533 postings (94%).
- **The controlled failure:** my prediction held. A posting I deferred, added to the queue by hand, was missed by the
  gate's status and caught by the independent check. The gate's next use would also refuse.
- **The outside review:** 14 findings; I judged all 14 genuine. The worst: the check before working the queue misses a
  queue edited together with the decision record (now said in APPROVAL.md 1.3), and my measured review time had
  fired my own replanning trigger (rule 5 is now 3 postings a sitting).
- **Planted mistakes:** 179 of 179 caught on 2026-12-08, 67 of them in the gate. 3 more were added for rule 5's
  revision; each was caught when tried one by one on 2026-12-09, and they are not yet in a full logged run.

## Known limits

[packet/audit-note.md](packet/audit-note.md) sections 5 and 7 list them: a queued posting is never checked again;
struck-through text can read as its opposite; the filter's R2, R4 and R5 weaknesses; nobody can confirm how closely I
read a posting; the boards' terms were read by a model, not a lawyer; no human reviewer has looked yet.

## Contents

| Path | What it is |
|---|---|
| [APPROVAL.md](APPROVAL.md), [REGISTER.md](REGISTER.md) | The gate's rules and the register |
| [packet/](packet/) | Chapter 15's ten documents |
| [js5/](js5/) | The live days, the controlled failure, the evaluation, the red-team attack, the review, the claim graph, the gate's records (`approvals/`), Jane's queue (`queue/`) and the gate's fetches at use (`runs/`) |
| `job_agent/` | The agent: JS1's watch, JS2's loop, JS3's filter and MCP server, JS4's search and memory, JS5's gate |
| `tools/` | The checkers and scripts above, and the earlier assignments' tools |
| `tests/` | 781 tests |
| `state/`, `runs/`, `boards/` | The live memory, every run's folder, the two watchers' board lists |
| GATE.md, FILTER.md, CONTRACT.md, PLAN.md and the rest at the root | From JS1 to JS4, still read by the code |
| [js1/](js1/), [js2/](js2/), [js3/](js3/), [js4/](js4/README.md) | The earlier assignments' documents |
