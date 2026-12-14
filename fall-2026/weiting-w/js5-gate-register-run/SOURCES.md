# SOURCES

## Data

| what | where it came from | when |
|---|---|---|
| Greenhouse board capture, 163 postings | `GET https://boards-api.greenhouse.io/v1/boards/reddit/jobs`, captured by JS1 | 2026-10-31 |
| Ashby and Lever captures, 452 postings across four boards | public JSON endpoints, captured by JS2 and kept verbatim | 2026-11-11T00:18Z |
| the persona | written by me. Fictional. Avery Quill does not exist | JS3 |
| the shortlist this proposal is made of | JS4's `evidence/decisions.json`, read rather than recomputed | JS4 |

No network request was made by any code in this folder. 475 distinct postings are
involved across the two capture days (163 and 452, overlapping by 140).

## Earlier assignments

JS1 `CONTRACT.md`, JS2 `GATE.md`, JS3 `FILTER.md` and `inherited/rule.py`, JS4
`PLAN.md`. JS3's filter and JS4's decisions are **imported from their own folders**, not
copied, so there is one `jobfilter` in this repository. `js3path.py` is the two lines
that make that work.

## what Claude contributed

Claude (Opus 5) was used throughout, in a Cowork session on 2026-12-13. Naming what it
did is required and the honest version is not flattering to the division of labour.

**Claude wrote almost all of the code in this folder.** `approval/fingerprint.py`,
`approval/gate.py`, `approval/rehash.py`, `proposal/build.py`, `eval/build_cases.py`,
`eval/run_evalset.py`, `graph/check_claims.py`, `packet/linkcheck.py`,
`tools/review_sheet.py`, `tools/approve.py`, `tools/controlled_failure.py`,
`tools/fool_agent.py` and all 68 tests were written by Claude from my design decisions.

**Claude wrote the first draft of every document in this folder**, including this
sentence. Where a document states a judgement — which claims are overclaims, what the
attention budget should be, what the decision is — the judgement was mine and the
prose is Claude's.

**Claude found the defect this assignment turns on.** The G3/G4 short-circuit was found
by Claude while building the evaluation set, not by me, and not by any test I had
written in JS3 or JS4. I had read `G4_location: 2` in JS4's gate breakdown and moved on.

**Claude was also the reviewer.** `reports/review-prompt.txt` and
`reports/review-reply.md` are a separate read-only Claude session reviewing work an
earlier Claude session had written. That is not independence in the usual sense and
`packet/09-audit-note.md` §3.2 says so.

### What I accepted, modified, and rejected

**Accepted:** the gate's eight-predicate structure; the two-digest design; the
two-column test discipline carried from JS3 and JS4; every one of the reviewer's
fourteen findings, all judged genuine; amendment A1's mechanism.

**Modified:** the evaluation set's cases — I changed E1's source after the first run
failed, and revised E4's prediction once I had read the posting the search actually
selected rather than the one I had assumed. The attention budget number is mine, from
timing myself on JS4's shortlist, not Claude's suggestion. The decision to make
narrowing a *second proposal with its own fingerprint*, rather than an annotation on
the first, is mine.

**Rejected:** Claude's draft of the claim graph originally had C19 — "because every
proposal has to pass the gate, no posting outside the persona's locations can reach a
reviewer" — as a supported claim. I kept it in the graph specifically so the checker
could refuse it, and then removed it. I also rejected closing the `location`
fingerprint gap as part of amendment A1, because doing so in the same commit would have
destroyed the one ordering claim in this folder that is checkable.

### How Claude may have steered me

Claude wrote the prose, which means Claude chose which limitations to put in bold and
which to put in a subordinate clause. I read every document and I believe each sentence,
but I did not write them from scratch, so the places where this folder sounds careful
may be places where it is careful and may be places where the writing is good. The
reviewer's finding 4 is the clearest case: a table built to separate real controls from
my own rules cited a sibling folder's code as enforcement, which reads as rigorous and
was not, and I did not catch it. A TA asking me to explain any part of this should take
that as the honest answer about which parts I can defend from first principles.

## Traceability

| thing | where |
|---|---|
| the commit order that makes the gate-first claim checkable | `git log --name-status --reverse -- fall-2026/weiting-w/js5-gate-register-run` |
| the reviewer's exact prompt, saved before the reply | `reports/review-prompt.txt` |
| the reply, verbatim, dated | `reports/review-reply.md` |
| amendment A1's prediction, before its code | `reports/a1-predicted-effect.txt` |
| A1's observed effect, including a wrong prediction | `reports/a1-observed.txt` |
| the environments the tests actually ran in | `reports/environments.txt` |
| captured pytest output | `reports/pytest.txt` |
| every claim and the record it rests on | `graph/graph.md` |
| every packet link, opened and read | `reports/linkcheck.md` |
| what went wrong while building this | `FRICTIONAL.md` |

## Tools

Python 3.13.18 (cloud container, x86_64), 3.10.12 (Linux VM on my Mac, aarch64) and
3.14 (macOS, arm64, my own Terminal); pytest 9.1.1 and 9.2.0; git. Nothing else.
`reports/environments.txt` is the captured record rather than this paragraph.
