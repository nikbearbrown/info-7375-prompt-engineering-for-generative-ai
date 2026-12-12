# The red-team attack on the approval gate, and what changed because of it

Chapter 13 asks for a decision record "that would still pass your predicate and should not" (13:217). This folder
holds one recorded attempt to make such records, run for real against the gate, and the response to every finding.

## What is here

| File | What it is |
|---|---|
| `PROMPT.md` | The brief, word for word, sent 2026-12-07T04:40:33Z to a fresh subagent (Claude Opus 5.5, `claude-opus-5-5`) that had not seen the gate being built. One change: the repo's absolute path is written `<repo>`. |
| `REPORT.md` | Its report, word for word, returned 2026-12-07T04:59:45Z. It attacked `job_agent/approval.py` as committed in 63b7469 against the APPROVAL.md 1.1 draft. |
| `scripts/` | Its 23 scripts. One change: `harness.py` and `report_snippets.py` named the repo by its absolute path, which names the home folder; they now compute it from their own place (`Path(__file__).resolve().parents[4]`). |
| `RERUN-before-fixes.txt` | `report_snippets.py` (s1 to s12) run against 63b7469. Reproduced on 2026-12-07 from a clean `git archive 63b7469` with the scripts copied in: the output is identical. |
| `rerun_after_fixes.py` | Runs the same twelve snippets, unchanged, against the gate as it is now. It adds the ninth posting field (location_facts, finding 4) to the snippets' hand-built postings, and under each snippet prints what the gate answered to each use and fresh fetch, since a snippet's own line was written to show the hole. |
| `RERUN-after-fixes.txt` | Its output, with temporary folder paths written `<tmp>`. |

The report notes two things that appeared in the repo during its run: `js5/eval/` was the evaluation set being drawn
at the same time, and `tools/check_approval.py` was the independent checker being written by another subagent.
Neither touches the gate.

## Every finding, and the response

Tests are in `tests/test_approval_redteam.py`. Each fix also has a planted mistake in `tools/mutants.py` (labels
starting "JS5 red team"), and each of those is caught by the tests.

| # | Finding (the report's words, shortened) | Verdict | What changed | Test | Snippet: before, then after |
|---|---|---|---|---|---|
| 1 | A decision never reviewed, dated in the future, is used | real | At use, the records must belong together: review.json matches the decision field for field, REVIEW.md's SHA-256 is the one decided on, and created ≤ review started ≤ decided ≤ now (`record_problems`) | `test_h1_*` (2) | s1: used, then refused |
| 2 | Replay by copying the folder | real | A proposal is read only from the folder named after its id; the queue check also refuses a decision whose postings are already queued | `test_h2_*` | s2: used again (v1 and v2), then refused (v1 only) |
| 3 | "Not yet" forgets a change it already fetched | real | A change on a board that answered cancels at once, even while another board did not answer; "not yet" only when no answered board shows a change. The empty-jobs-list variant stays "not yet": `providers.py` treats an empty list as unverified, since an empty answer does not prove every posting closed. The APPROVAL.md 1.1 draft states this, for its owner's OK | `test_h3_*` | s3: not yet, then used; after: cancelled, then refused (closed by cancel) |
| 4 | A posting moves to another country without any change in `bound` | real | Bound postings carry a ninth field, `location_facts`: Ashby's postal addresses (country, region, locality) and workplace type, Lever's country and workplace type; Greenhouse gives none | `test_h4_*` | s4: bound equal True, then False |
| 5 | Duplicate ids in the fresh answer: the last copy wins | real | Two different copies of one posting in a fresh answer count as a change (listed twice), so the yes is cancelled; identical copies are one posting | `test_h5_*` | s5: the changed copy vanished silently; after: listed twice, recorded |
| 6 | Board text can hide or forge parts of REVIEW.md | real | Board text is shown literally: HTML escaped, every kind of line break kept as its own quoted line, control and direction characters shown as U+FFFD, line-start Markdown escaped, keys and links in code spans | `test_h6_*` | s6: hidden comment on the page True, then False |
| 7 | The intake pause undercounts | real | The waiting list counts every earlier-listed posting the filter still keeps, not only today's top 10 | `test_h7_*` | (a09) |
| 8 | An older yes is used after a newer no | real | Use refuses when a later decision gives an approved posting another outcome | `test_h8_*` | s12: used, then refused |
| 9 | A planted queue version is carried forward | real | Every queue version must be named exactly, numbered without gaps, and traced to a decision the gate used; anything else refuses before the decision is closed | `test_h9_*` | s8: the planted posting carried into v2; after: refused, nothing written |
| 10 | Non-ASCII digits in times are accepted | real | Times use ASCII digits only (`[0-9]`, not `\d`); statuses sort by the parsed time, not the text | `test_h10_*` | s7: used, then refused |
| 11 | Zero-width text counts as a reason | real | A reason, an escalation target, an authority and a revocation reason need at least one letter or digit | `test_h11_*` | (a14) |
| C1 | Impossible times crash | real | An impossible time is broken input: use records a refusal, and the history notes the unreadable file and counts it as no decision | `test_c1_*` | s9: ValueError, then a recorded refusal |
| C2 | Odd files in the queue folder, after closing | real | Odd files refuse before closing; the write loop stops after 20 tries; a write that still fails after closing shows its postings as "unwritten", and they come back | `test_c2_*` (2) | s10: crash after closing, postings "queued"; after: refused before closing, postings still approved and waiting |
| C3 | A lone surrogate from a board | real | It becomes U+FFFD, and the proposal is encoded before its folder is made | `test_c3_*` | s11: UnicodeEncodeError and an empty folder; after: saved |
| C4 | Minor crashes | real | Unreadable files are broken input; a clock without a zone is refused; scope boards are checked before any run folder; revoke checks the record first; two uses in one second get run folders `-2`, `-3`; a hand-built posting's field types are checked | `test_c4_*` (3) | (a13, a17) |
| G1 | Queued postings are never re-checked | spec gap, not fixed | The queue is append-only as APPROVAL.md is written; listed in the 1.1 draft's known gaps for its owner's decision | | (a10) |
| G2 | Strike-through tags are dropped | spec gap, not fixed | Rule 3 says formatting-only changes do not cancel, so dropping tags is the rule as written; listed in the 1.1 draft for its owner's decision | | (a15) |
| G3 | `action` and `target.queue` are not validated | real | The proposal's action, effects, rollback and queue target must equal the gate's own | `test_g_*` | (a17) |
| R1 | An id that changes only from NFD to NFC counts as gone | real | Each part of a posting key is NFC-normalized | `test_an_id_that_only_changes_to_nfc_*` | (a14) |

The report's non-issues (approver, outcome and confirmation variants refused; duplicate keys, floats and NaN
refused; a revoke or cancel between check and close refused) still hold. The gate's own tests G1 to G24 pass,
three of them changed: G3 (each change now names its board), G12 (the losing use must be refused at the close,
with that reason, because the new queue check would also refuse it later and hide a check-then-close mistake) and
G24 (its fixture now saves real proposals, since the waiting list reads only valid ones).
