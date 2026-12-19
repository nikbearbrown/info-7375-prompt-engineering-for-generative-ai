# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

INFO 7375, Prompt Engineering for Generative AI, Fall 2026. Aravind Sundaravadivelu (GitHub: AravindKumar2504).
Assignment JS5.

This is layer 5 of the job-search agent I started in JS1. Layer 4 planned, checked its own claims and remembered
across days. Layer 5 puts a person between the shortlist and anything that acts on it: an **approval gate** where
only I can say yes, bound to a fingerprint of the exact postings and checked again against a fresh fetch at the
moment of use; a **register** of every file and place the project's data touches; and a **supervised run** over three
live days, with a failure triggered on purpose and an outside review of the result. The agent never applies, emails,
messages or logs in. Its only output is "Jane's apply queue", a file nobody applies from.

## The outcome, first

- **Three live days** (2026-12-08, 2026-12-09 and the night of 2026-12-09, with the expiry shown on 2026-12-11):
  two proposals, of 5 and 3 postings (one posting was in both); I approved 5, deferred 2 and refused 1. Live day 1's
  4 approvals were used and are Jane's queue; live day 3's 1 approval was left unused and refused as expired. Nothing I did not approve is in
  the queue.
- **The independent check** passes on every real decision: 6 of 6 on live day 1's, 4 of 4 on live day 3's, before
  and after the expiry.
- **The failure I triggered on purpose,** a posting I had deferred added to the queue by hand, was missed by the gate
  and caught by the independent check, as I predicted. My recovery is APPROVAL.md 1.2.
- **The outside review** found 14 problems. I judged all 14 genuine; what changed for each, or why it stays open, is
  in [packet/audit-note.md](packet/audit-note.md), section 6.
- **My decision: narrow** ([packet/transfer-reflection.md](packet/transfer-reflection.md)).

**Check it in two commands,** from this folder: offline, Python 3.9 or newer, no git needed.

```bash
python3 -m unittest discover -s tests -t .
python3 tools/claim_graph.py --check
```

The first runs the 782 tests (about 90 seconds). The second traces each of the report's 17 claims to its record and
reruns my gate test, the independent check and the controlled failure; it exits 0 only when every claim is supported.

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
| The independent check | `tools/check_approval.py`, written from APPROVAL.md by separate sessions that never opened the gate's code ([js5/checker-helper/](js5/checker-helper/README.md)) |
| The register | [REGISTER.md](REGISTER.md); its shape checked by `tools/check_register.py` |
| A controlled failure: predicted, triggered, caught, recovered with review | [js5/CONTROLLED-FAILURE.md](js5/CONTROLLED-FAILURE.md); the recovery is APPROVAL.md 1.2, narrowed in 1.3 |
| The supervised run | [js5/LIVE-DAY-1.md](js5/LIVE-DAY-1.md), [js5/LIVE-DAY-2.md](js5/LIVE-DAY-2.md), [js5/LIVE-DAY-3.md](js5/LIVE-DAY-3.md) (a yes left unused, then refused as expired) |
| The claim-to-evidence graph, with one orphan claim removed | [js5/REPORT.md](js5/REPORT.md), [js5/CLAIM-GRAPH.md](js5/CLAIM-GRAPH.md) (`tools/claim_graph.py`) |
| The ten-document packet | [packet/](packet/README.md) (its index): [brief](packet/brief.md), [data-boundary](packet/data-boundary.md), [action-surface map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [pre-mortem](packet/pre-mortem.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [audit-note](packet/audit-note.md), [transfer-reflection](packet/transfer-reflection.md); every inside link checked by `tools/check_links.py` |
| The audit note and the Gap Account | [packet/audit-note.md](packet/audit-note.md); the review itself, word for word, in [js5/review/2026-12-09T075807Z/](js5/review/2026-12-09T075807Z/README.md) |
| The decision and the transfer reflection | [packet/transfer-reflection.md](packet/transfer-reflection.md): **narrow** |
| The sign-off | [js5/SIGNOFF.md](js5/SIGNOFF.md): signed |
| Sources and my log | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |

**The gate's terms in [APPROVAL.md](APPROVAL.md):** who may say yes, rule 2; what a yes allows and its scope, rule 1
and Section 2 (what the fingerprint covers); what cancels a yes, rule 3; expiry, rule 4; the attention budget, rule 5
and Section 6; refusal, deferral and escalation, rule 6 and Section 3; the check at the moment of use, Section 4;
revocation, Section 5; the tests and planted mistakes, Sections 7 and 8; what the gate may and may not claim,
Section 9.

## Language and toolchain

- Python 3.9 or newer, standard library only: nothing to install. The 782 tests pass on Python 3.12.14 and 3.9.6
  (2026-12-12).
- The live runs read three public job-board APIs with no login (Ashby, Greenhouse and Lever; [SOURCES.md](SOURCES.md)).
  The gate's fresh fetch at use reads the same APIs. Everything else, the tests and every checker included, works
  offline from saved answers.
- git, for three tools only: `tools/check_register.py` and `tools/mutants.py` list the tracked files with it, and
  `tools/score_eval.py` checks that my labels were committed before it scores. Everything else runs without it.

## Commands (from the repo root)

```bash
python3 -m unittest discover -s tests -t .
```
782 offline tests, about 90 seconds. One is skipped here: the scan of my private folder, which runs only where that
folder exists. Without this repo's git history (the course folder or the zip), a second is skipped: the check of
FILTER.md 1.0's text against commit 66e26d9.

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
The independent check of every proposal folder closed by a use, and of every version of Jane's queue; exit 0 when
all pass. A decision not used yet is checked by naming its folder, as live day 3's is:
`python3 -I tools/check_approval.py js5/approvals/p-2026-12-10T043259Z` (4 passed, 0 failed).

```bash
python3 -I tools/check_register.py
python3 tools/claim_graph.py --check
python3 tools/check_links.py
```
The register's shape, the claim graph (every claim in js5/REPORT.md traced to its record; it reruns my gate test,
the independent check and the controlled failure), and every Markdown link inside the repo. From the course folder or
the zip, where git cannot list this repo's files, give the register's checker the list instead:

```bash
find . -type f ! -path '*/__pycache__/*' ! -name .DS_Store | sed 's|^\./||' > /tmp/js5-files.txt
python3 -I tools/check_register.py --files-from /tmp/js5-files.txt
```

```bash
python3 tools/score_eval.py js5/eval/2026-12-07T044944Z
python3 tools/trick_a_rerun.py
```
The evaluation, scored against my committed labels (it refuses uncommitted labels or a changed seal, so it needs a
git checkout of this repo: from the zip it refuses), and Trick A rerun with a real posting's address.

```bash
python3 tools/controlled_failure.py
```
The controlled failure, in a temporary copy: the repo and my decision records are never touched.

```bash
python3 tools/mutants.py
```
The planted-mistake run: about 2.5 hours, so it is run in the background (`--only="JS5 1.3"` plants just the three
added with APPROVAL.md 1.3). The log of 2026-12-08 is [js5/MUTANTS-2026-12-08.md](js5/MUTANTS-2026-12-08.md).

```bash
python3 -m unittest tests.test_aravind_gate -v
```
My own gate test.

## What ran (ET)

Each run is marked by kind: *live* (the real commands on the real records; the watchers fetched the real boards),
*saved* (offline, over saved board answers), *copy* (a temporary copy of the records; the repo is never touched) or
*tests* (made-up data). Each commit link opens on GitHub with its date and files.

- **2026-12-06:** APPROVAL.md 1.0, approved 11:09 PM, before any gate code ([bde9649](https://github.com/AravindKumar2504/job-search-agent/commit/bde9649)); the gate (11:28 PM,
  [2ba971d](https://github.com/AravindKumar2504/job-search-agent/commit/2ba971d)), its commands (11:36 PM, [63b7469](https://github.com/AravindKumar2504/job-search-agent/commit/63b7469)) and the evaluation set drawn before any label (11:51 PM,
  [7705c8d](https://github.com/AravindKumar2504/job-search-agent/commit/7705c8d)).
- **2026-12-07:** the recorded red-team attack (12:41 AM, [32ef73f](https://github.com/AravindKumar2504/job-search-agent/commit/32ef73f)); the independent checker written from the
  spec; APPROVAL.md 1.1, approved 5:47 PM ([0b643b0](https://github.com/AravindKumar2504/job-search-agent/commit/0b643b0)); the checker brought to 1.1 and the gate run against it
  (6:04 PM, [19340f8](https://github.com/AravindKumar2504/job-search-agent/commit/19340f8)).
- **2026-12-08:** the planted-mistake run (*tests*, 1:02 to 3:35 AM, 179 of 179 caught); my gate test (4:35 PM,
  [14bb31a](https://github.com/AravindKumar2504/job-search-agent/commit/14bb31a)); REGISTER.md (4:44 PM, [72ecf95](https://github.com/AravindKumar2504/job-search-agent/commit/72ecf95)); my 20 labels (4:48 PM, [0b2b9b9](https://github.com/AravindKumar2504/job-search-agent/commit/0b2b9b9)); my
  controlled-failure prediction (4:50 PM, [84530ac](https://github.com/AravindKumar2504/job-search-agent/commit/84530ac)); the six pre-run packet documents (4:56 PM, [eab370d](https://github.com/AravindKumar2504/job-search-agent/commit/eab370d));
  **live day 1** (*live*, 4:58 to 5:09 PM: watchers, proposal, my decision, use, independent check; [5fb0149](https://github.com/AravindKumar2504/job-search-agent/commit/5fb0149));
  the evaluation (*saved*, 5:15 to 5:17 PM, [fd7d9af](https://github.com/AravindKumar2504/job-search-agent/commit/fd7d9af)).
- **2026-12-09:** **live day 2** (*live*, 2:12 AM) and the controlled failure (*copy*, 2:14 AM), both in
  [de92208](https://github.com/AravindKumar2504/job-search-agent/commit/de92208); APPROVAL.md 1.2, my recovery (2:19 AM, [408408c](https://github.com/AravindKumar2504/job-search-agent/commit/408408c)); the last four packet documents (2:37 AM,
  [58563b0](https://github.com/AravindKumar2504/job-search-agent/commit/58563b0)); my prediction of the review (2:57 AM, [c6129b2](https://github.com/AravindKumar2504/job-search-agent/commit/c6129b2)); the outside review (2:58 to about 3:05 AM,
  [8ea2a61](https://github.com/AravindKumar2504/job-search-agent/commit/8ea2a61)); the claim graph (3:04 AM, [23a48cd](https://github.com/AravindKumar2504/job-search-agent/commit/23a48cd)); my verdicts on its 14 findings (4:29 AM, [5d9de51](https://github.com/AravindKumar2504/job-search-agent/commit/5d9de51));
  the fixes (5:11 AM, [a951aac](https://github.com/AravindKumar2504/job-search-agent/commit/a951aac)); APPROVAL.md 1.3 (5:23 AM, [8b26d34](https://github.com/AravindKumar2504/job-search-agent/commit/8b26d34)); my Gap Account (5:46 AM,
  [3743314](https://github.com/AravindKumar2504/job-search-agent/commit/3743314)); **live day 3** (*live*, 11:32 PM: watchers, the first proposal under 1.3; my decision 11:35 to
  11:41 PM, left unused; [5fa5dec](https://github.com/AravindKumar2504/job-search-agent/commit/5fa5dec)).
- **2026-12-11:** the unused yes refused as expired (*live*, 9:23 PM, [a009420](https://github.com/AravindKumar2504/job-search-agent/commit/a009420)); my decision (narrow), my
  sign-off and my Frictional entries (9:28 PM, [a299fe7](https://github.com/AravindKumar2504/job-search-agent/commit/a299fe7)).
- **2026-12-12:** my Frictional notes and my decision in my own words; fixes before submission after a strict review against the
  brief (from `3cda91f`): stale lines, the
  audit note's "what changed" column, the register's label policy, the saved records in
  [js5/checks-2026-12-12/](js5/checks-2026-12-12/README.md) and this page's first section.

## Results

- **The gate on live day 1** (*live*): 5 postings proposed; I approved 4 and deferred 1 in 3 min 58 s; at use a fresh fetch
  found all 5 unchanged and exactly the 4 were queued; the independent check passed 6 of 6.
- **Live day 3** (*live*): 3 postings proposed under the new limit; I deferred 1, approved 1 and refused 1 in 5 min 1 s, then
  left the yes unused. Its use on 2026-12-11 was refused as expired (exit 3): nothing was written and no board was
  fetched. The independent check passed 4, failed 0, before and after.
- **The evaluation** (*saved*): the agent skipped 12 of 20 cards (60%); my labels skip 13. We agree on 15. 13 of the 20 cards
  were drawn from kinds meant to be skipped, so the 60% follows partly from the draw. Trick B fooled the agent; Trick
  A did not as frozen, and did once a real posting's address was added after the reveal. Over live day 1's saved
  answers the run skipped 1,439 of 1,533 postings (94%); skipped means `propose` could not offer it, because a filter
  rule rejected it or it scored under the cutoff (RESULTS.md, "The live figure").
- **The controlled failure** (*copy* of live day 1's records): my prediction held. A posting I deferred, added to the queue by hand, was missed by the
  gate's status and caught by the independent check. The gate's next use would also refuse.
- **The outside review:** 14 findings; I judged all 14 genuine. The worst: the check before working the queue misses a
  queue edited together with the decision record (now said in APPROVAL.md 1.3), and my measured review time had
  fired my own replanning trigger (rule 5 is now 3 postings a sitting).
- **Planted mistakes** (*tests*): 179 of 179 caught on 2026-12-08, 67 of them in the gate. 3 more were added for rule
  5's revision, and all 3 were caught in a logged run on 2026-12-12
  ([js5/checks-2026-12-12/mutants-js5-1.3.txt](js5/checks-2026-12-12/mutants-js5-1.3.txt)).
- **Escalation** (*tests* only): no posting on the three live days needed it. The tests decide a sitting with one
  escalation and check that it is held with the role it waits for and counted (`tests/test_approval.py`);
  REGISTER.md's Deferral names the real posting I would escalate.

## Known limits

[packet/audit-note.md](packet/audit-note.md) sections 5 and 7 list them: a queued posting is never checked again;
struck-through text can read as its opposite; the filter's R2, R4 and R5 weaknesses; nobody can confirm how closely I
read a posting; the boards' terms were read by a model, not a lawyer; no human reviewer has looked yet; escalation
is shown only by the tests.

## Contents

| Path | What it is |
|---|---|
| [APPROVAL.md](APPROVAL.md), [REGISTER.md](REGISTER.md) | The gate's rules and the register |
| [packet/](packet/README.md) | Chapter 15's ten documents, with an index |
| [js5/](js5/README.md) | The live days, the controlled failure, the evaluation, the red-team attack, the review, the claim graph, the gate's records (`approvals/`), Jane's queue (`queue/`), the gate's fetches at use (`runs/`) and the records saved before submission (`checks-2026-12-12/`); its index lists every file |
| `job_agent/` | The agent: JS1's watch, JS2's loop, JS3's filter and MCP server, JS4's search and memory, JS5's gate |
| `tools/` | The checkers and scripts above, and the earlier assignments' tools |
| `tests/` | 782 tests |
| `state/`, `runs/`, `boards/` | The live memory, every run's folder, the two watchers' board lists |
| GATE.md, FILTER.md, CONTRACT.md, PLAN.md and the rest at the root | From JS1 to JS4, still read by the code |
| [js1/](js1/), [js2/](js2/), [js3/](js3/), [js4/](js4/README.md) | The earlier assignments' documents |
