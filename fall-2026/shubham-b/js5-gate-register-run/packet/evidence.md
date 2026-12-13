# Evidence

> **Draft assembled by Claude (Claude Code, Opus 5.5) on 2026-12-13** from the records linked below. Not yet reviewed by Shubham Bagwe.

## The claim-to-evidence graph

Every number this packet states is a claim in [`claims.json`](claims.json). [`scripts/claim_graph.py`](../scripts/claim_graph.py) recomputes each one from the committed records (raw board files, proposals, verifications, the decision log, the evaluation rows, the JUnit record, git history), not from summary lines, and marks it supported, contradicted, unsupported or removed. The result is [claim-graph.md](claim-graph.md). The script imports only the standard library, and its own tests feed it records that disagree and check that it says so ([`tests/js5/test_claim_graph.py`](../tests/js5/test_claim_graph.py)).

**The orphan claim.** C-12, "An approval attempted from Claude Code's non-interactive shell was refused and recorded nothing", happened only in Claude's scratch folder and has no committed record. The owner removed it on 2026-12-13 rather than present an unverifiable event as evidence. It stays visible in the graph as REMOVED. Two other claims were fixed rather than removed: C-11 gained a saved test record, and C-13 was narrowed from "every shortlisted job is live" to what the verification record shows.

## Records and what each supports

| Record | What it is | Claims |
|---|---|---|
| [`runs/2026-12-13T21-17-31Z/`](../data/js5/runs/2026-12-13T21-17-31Z/fetch.json) | the live fetch: four raw board files with SHA-256s | C-01, C-02 |
| [`P-20261213T211731Z.json`](../data/js5/proposals/P-20261213T211731Z.json) | the proposal, its fingerprint, queue and stats | C-01–C-04, C-13–C-15 |
| [verification `c6d420b16a68`](../data/js5/verifications/c6d420b16a68/2026-12-13T21-18-14+00-00.json) | the independent checker's record, with its own SHA-256 | C-03, C-04, C-13 |
| [`decisions.jsonl`](../data/js5/decisions.jsonl) | every owner decision, hash-chained | C-04, C-05, C-08, C-10 |
| [`eval/2026-12-13T04-32-58Z/result.json`](../data/js5/eval/2026-12-13T04-32-58Z/result.json) | the five-posting evaluation, row by row | C-06 |
| [`eval_set.json`](../data/js5/eval_set.json) | the owner's §5 set as data (transcribed by Claude) | C-06, C-15 |
| [`failure/2026-12-13T04-33-19Z/record.json`](../data/js5/failure/2026-12-13T04-33-19Z/record.json) | the pre-registered controlled failure | C-07, C-08 |
| [`failure/2026-12-13T21-36-22Z/record.json`](../data/js5/failure/2026-12-13T21-36-22Z/record.json) | the isolated controlled failure | C-09, C-10 |
| [`tests/pytest.xml`](../data/js5/tests/pytest.xml) | the owner's full test run (hostname removed) | C-11 |
| `git log` | commit order of the prediction and the isolated note | C-07, C-09 |

## The evaluation set and the skip rate

- **Supervised run:** 1054 of 1092 postings skipped, 96.5% ([claim C-01]). Most of that is the v0.3 filter doing what it did in JS3; it says little about the gate.
- **Evaluation set (the owner's five postings, built to embarrass the proposal):** raw agent skipped 1/5; after the independent liveness check the final skip rate was 60%; the agent behaved as predicted 5/5; 2 false positives remain, the C4 hard negatives ([claim C-06]). The owner predicted 40%. The extra skip came from a posting that had since been delisted, not from the gate rejecting it ([`result.json`](../data/js5/eval/2026-12-13T04-32-58Z/result.json), row §5.3).
- **Trying to fool the agent:** the §5.5 hard negative was included by the agent, passed the checker (it is live), and was approved by the owner with the C4 mismatch acknowledged ([claim C-15], [artifact.md](artifact.md)).

## Which checks are independent

- **The liveness checker** shares no code with the agent (a test checks its imports), fetches the boards itself and recomputes the fingerprint. It is the only independent runtime check.
- **The claim graph** is independent of the agent's code but was written by the same assistant that wrote the agent: independent in code, not in authorship.
- **The tests** were written by Claude to the owner's T1–T10 table; the owner ran them and saved the result ([claim C-11]). They are not tests the owner wrote before reading Claude's code.
- The JS4 evidence matrix's distinction between independent and dependent checks is carried over from [docs/js4/EVIDENCE_MATRIX.md](../docs/js4/EVIDENCE_MATRIX.md).

## What is not evidence here

- The smoke test Claude ran in a scratch folder before the supervised run (not in the repository).
- Anything a reviewer reports until the owner has judged it ([audit-note.md](audit-note.md)).
- Current availability: every liveness result is as of its timestamp.
