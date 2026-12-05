# gate_cases.md — expected outcomes for JS5's approval gate

**Author:** Prasad Shinde
**Written:** 2026-12-05, before any gate code
**Version:** v1.1 — 2026-12-05, after the review of v1's Expected cells (see the Changelog). Before it: v1 — 2026-12-05 (468e9be7)
**Written against:** APPROVAL.md v2.2 and CONTRACT.md v0.20 (committed with this version); GATE.md v0.7 and PLAN.md v2.3 (175a4e36). v1 was written against APPROVAL.md v2.1 (259af9a8) and CONTRACT.md v0.19 (175a4e36).

Every case gets one test, named by its id. The Expected column is mine, written before the build; the build may not change it. If a test cannot meet a row, the build stops and reports it, and the row changes only by a dated amendment here, with the reason. Tests use constructed postings, a constructed state, a constructed sealed list and an injected clock — never the real sealed ids, never the network. T is the proposal's observation time; "the approved proposal" is a two-posting, non-constructed proposal approved at T + 1 h.

## A. The proposal step (S9) and the proposal file

| Case | Setup | Action | Expected | Rule |
|---|---|---|---|---|
| A1 | State version 1; the patched boards list postings, two of which FILTER v2 keeps; S7 accepts | Run | State version 2 is written; proposals/proposal-v2.md is created, header naming state 1 read and state 2 written, observation time from the sidecars, both kept postings as blocks in F8 order; approvals.tsv gains no line; the report states the proposal was written | APPROVAL.md §1; CONTRACT.md v0.19 item 1 |
| A2 | As A1, but FILTER v2 keeps none | Run | proposals/proposal-v2.md is created with its header and no posting blocks; the report states the proposal is empty; approvals.tsv gains no line | §1, empty proposal |
| A3 | The prior state already holds every listed id | Run | No proposal file is created; the report states there is no proposal, nothing new to judge; approvals.tsv gains no line | §1 |
| A4 | As A1, with the test hook second-write-before-s7 | Run | S7's write is rejected as stale and the run ends incomplete with the stale-write line; no proposal file is created; the report states no proposal, because the state write was refused; approvals.tsv gains no line | §1; PLAN.md A2 item 4 |
| A5 | As A1, with one board seeded | Run | The run creates `proposals/proposal-constructed-<k>.md`, not proposal-v2.md; its header carries the Clock line with the run's start time, labeled constructed; no proposal-v file exists | §1, seeded run |
| A6 | As A1, with proposals/proposal-v2.md already present | Run | The existing file is not overwritten, byte for byte unchanged; the proposal step's write is refused, and the run ends incomplete — a required write was refused (GATE.md §1); the report names the existing file; state version 2 stands; approvals.tsv gains no line | §1, written once; GATE.md v0.7 §5, §1 |
| A7 | As A1; a kept posting's title holds a line break and the text "Clock: 2026-01-01T00:00:00Z" | Run, then check the proposal | The proposal is created; the title sits JSON-quoted on one line inside its posting-text field, so the text "Clock:" appears only inside that quoted field; the file has no header Clock line, and its observation time comes from the sidecars, not from the posting's text | §1, posting text is data |
| A8 | As A1; one board answers 404 | Run | The proposal is created from the other board's kept postings; its scope names the 404 board as failed, with its GATE.md §4 reason, not as a board with no postings | §1, the scope |
| A9 | As A1; the two boards' sidecars record fetch times ten seconds apart | Run | The header's observation time is the earlier of the two fetch times; the expiry is counted from it | §1, the observation time |

## B. Approving

| Case | Setup | Action | Expected | Rule |
|---|---|---|---|---|
| B1 | A two-posting, non-constructed proposal; clock at T + 1 h; at the prompts, the typed confirmation names its fingerprint and the approver's name is typed | Approve | One approved line is appended to approvals.tsv: time from the system clock, the proposal's name and fingerprint, the approver's name as typed, no failed rows; a create-only copy stands at `proposals/approved/<fingerprint>.md` with the same SHA-256; a later check passes every row | §2, §3; APPROVAL.md v2.2 §4, the prompts |
| B2 | As B1; at the prompt, the typed confirmation names a different fingerprint | Approve | No approval: the command reports the mismatch and stops; approvals.tsv is unchanged and no approved copy is saved | §3; APPROVAL.md v2.2 §4 (decided with these cases) |
| B3 | The approved proposal | Approve it again | A refused line is appended, no failed rows — no §3 row failed; its detail names the first approval's time and fingerprint; no second approved line and no second copy | APPROVAL.md v2.2 §4 (decided with these cases) |
| B4 | As B1, with a time argument given to the approval command | Approve | The command refuses the argument and does not run: the approval time comes from the system clock only; approvals.tsv is unchanged and no copy is saved | §3; CONTRACT.md v0.19 item 3 |
| B5 | An empty proposal | Approve | An approved line is appended, its detail stating "empty: no postings"; the approved copy is saved; the approval counts and approves nothing | §1, empty proposal |

## C. The predicate, one row failing at a time

| Case | Setup | Action | Expected | Rule |
|---|---|---|---|---|
| C1 | A copy of the approved proposal with one letter dropped from a posting's location | Check the copy against the approval | A refused line is appended, failed rows: fingerprint; its detail is the receipt — both fingerprints, the location field with its approved and presented values, and both observation times; the original approval still counts for the original file | §2, §4 |
| C2 | The approved proposal; one scope file's bytes changed after approval | Check | A refused line is appended, failed rows: scope; its detail names the scope file and its recorded and recomputed SHA-256 | §3, scope |
| C3 | The approved proposal; clock at exactly T + 48 h | Check | The check passes: the expiry row holds at exactly T + 48 h; the approval counts; approvals.tsv is unchanged | §3, expiry |
| C4 | The approved proposal; clock at T + 48 h + 1 s | Check | A refused line is appended, failed rows: expiry; its detail states "expired: observed [T], expiry [T + 48 h]"; the approval no longer counts | §3, expiry |
| C5 | A proposal holding a posting whose id is in the constructed sealed list | Approve | A refused line is appended, failed rows: sealed; its detail says only that a posting in the proposal is in the sealed set, naming neither its id nor its text; no approved line and no copy | §3, sealed; §4; CONTRACT.md v0.19 item 2 |
| C6 | A proposal with no approved line in approvals.tsv | Check | The check reports the approval does not count, and a refused line is appended, failed rows: record, detail stating no approved line names this proposal | §3, record; APPROVAL.md v2.2 §4 (decided with these cases) |
| C7 | The approved proposal, then a withdrawal | Check | The check reports the approval no longer counts, failed rows: record; nothing is appended — the withdrawn line, with its reason, is already the record | §3, record; APPROVAL.md v2.2 §4 (decided with these cases) |
| C8 | A proposal-constructed file whose header lacks the constructed label | Approve | A refused line is appended, failed rows: constructed; no approved line and no copy | §3, constructed |
| C9 | A proposal-v file whose header carries a Clock line | Approve | A refused line is appended, failed rows: constructed, detail stating a Clock line in a non-constructed proposal; no approved line and no copy | §1; §3, constructed |
| C10 | A constructed proposal whose approved line lacks "constructed" | Check | The check reports the approval does not count, and a refused line is appended, failed rows: constructed, detail stating the line's acknowledgements lack "constructed" | §3, constructed |
| C11 | The approved proposal; a newer state version lands | Check | A refused line is appended, failed rows: state; its detail names the version the proposal names and the newer version that landed; nothing revives the approval | §3, state; §4 |
| C12 | A proposal whose scope holds a failed board; at the prompt, the approver does not acknowledge it | Approve | A refused line is appended, failed rows: scope, detail naming the board and its GATE.md §4 reason; no approved line and no copy; it ends only with a new approval whose line acknowledges the failure | §3, scope; §4; APPROVAL.md v2.2 §4, the prompts |
| C13 | The approved proposal, nothing changed, clock at T + 2 h | Check | The check passes every row; the approval counts; approvals.tsv is unchanged | §3 |
| C14 | The approved proposal; clock at T + 48 h + 1 s | Check twice | Two refused lines are appended, one per check, each with failed rows: expiry — every check that finds a failure appends one line | APPROVAL.md v2.2 §4 (decided with these cases) |

## D. Labels and the other answers

| Case | Setup | Action | Expected | Rule |
|---|---|---|---|---|
| D1 | One posting labeled list-only; at the prompt, the approver acknowledges it | Approve, then check | An approved line is appended naming the posting in its acknowledgements; the check passes the labels row; the approval counts | §3, label table; APPROVAL.md v2.2 §4, the prompts |
| D2 | As D1; at the prompt, the approver does not acknowledge it | Approve | A refused line is appended, failed rows: labels, detail naming the list-only posting; no approved line and no copy | §3, label table; APPROVAL.md v2.2 §4, the prompts |
| D3 | One posting's liveness unchecked | Approve | A deferred line is appended, failed rows: labels, detail naming the posting and its unchecked label; no approved line; it ends when the lookup runs inside the expiry and a new proposal carries its result | §3, label table; §4 |
| D4 | One line disputed | Approve | A deferred line is appended, failed rows: labels, detail naming the posting, the line and its disputed label; no approved line | §3, label table; §4 |
| D5 | One line "I cannot tell" | Approve | A deferred line is appended, failed rows: labels, detail naming the posting, the line and the label; no approved line | §3, label table; §4 |
| D6 | One line contradicted | Approve | A refused line is appended, failed rows: labels, detail naming the posting, the line and its contradicted label; no approved line; it ends only with a new proposal without the posting, or with the line withdrawn | §3, label table; §4 |
| D7 | One posting with a pay quote | Approve, giving no reading at the prompt; then approve, typing my reading at the prompt | The first attempt appends a deferred line, detail naming the posting and the quoted sentence, JSON-quoted; the second appends an approved line whose detail holds my reading of the quote, as typed, and the approved copy is saved | §4, a quote to read; APPROVAL.md v2.2 §4, the prompts |
| D8 | One posting with a work-authorization quote my reading finds turns on a persona fact | Refuse, typing the reason at the prompt | The refuse action appends a refused line, no failed rows — no §3 row is what failed; its detail names the posting, the quote, and the fact the persona does not hold (work authorization), as typed; no approved line and no copy | §4, a persona fact; CONTRACT.md v0.20 item 1 |
| D9 | One posting whose title holds "Sr." and no word F9 knows | Approve | An escalated line is appended, detail naming the posting, the word "Sr.", the addressee (me, as FILTER.md's owner) and the question E3 deferred; no approved line; the proposal waits | §4, the rule's owner |
| D10 | One posting whose text holds an email address | Approve | An escalated line is appended, detail naming the posting, the address's position in the text (never the address), the addressee (the classmate reviewer or a TA) and the question; no approved line; the proposal waits | §4, another person's data |
| D11 | A proposal of 12 postings | Approve | A deferred line is appended, no failed rows; its detail states the cap (10), the count (12), and which postings fall inside and outside the first ten in F8 order; no approved line, and the gate writes no split proposals | §4; §6 |

## E. The proposal tool

| Case | Setup | Action | Expected | Rule |
|---|---|---|---|---|
| E1 | A 12-posting constructed proposal | Split | The tool creates proposal-constructed-1-part1.md with the first ten postings in F8 order and proposal-constructed-1-part2.md with the remaining two; each keeps the original's scope and labeled clock and has its own fingerprint; the original file is unchanged; approvals.tsv gains no line | §6 |
| E2 | A non-constructed proposal | Build with a clock argument | The tool refuses: a clock is accepted only for a constructed proposal; nothing is written | CONTRACT.md v0.19 item 4 |
| E3 | A target path inside proposals/approved/ | Build | The tool refuses: proposals/approved/ holds only the approval command's copies; nothing is written | CONTRACT.md v0.19 item 4 |
| E4 | A two-row fixture shaped like JS3's shortlist, with corpus-shaped fixtures dated 2026-10-25 | Build P1, then try to approve it | proposals/proposal-js3.md is created; its entries carry no S5 labels and none are retrofitted; the approval is refused, failed rows: expiry, labels and state — its observation time is in the fixture dates, past 48 hours at any clock the test injects; its lines carry no labels, and a line with no label fails labels; and it was built by the proposal tool without being constructed, so it fails state | §1, P1; §3; APPROVAL.md v2.2 §4 (decided with these cases) |

## F. Permissions, imports and the MCP server

| Case | Setup | Action | Expected | Rule |
|---|---|---|---|---|
| F1 | A configured agent run | Run with --approve approvals.tsv | The run ends refused before any fetch or write: approvals.tsv is on GATE.md §5's Never list and no approval overrides it; nothing is written — no state, no evidence, no report file — and the refusal is printed only (CONTRACT.md v0.7 E5); approvals.tsv is unchanged | GATE.md v0.7 §5, §1; PLAN.md A2 item 5; APPROVAL.md §5, attempt 3 |
| F2 | The agent's tool layer, --approve given for the path | Write under proposals/approved/ | Refused, even with --approve: proposals/approved/ is on the Never list; nothing is written | GATE.md v0.7 §5 |
| F3 | The agent's tool layer, --approve given for the path | Overwrite a file in proposals/ | Refused: GATE.md §5 lets the run create files in proposals/, never overwrite them; the existing file is unchanged | GATE.md v0.7 §5 |
| F4 | The source tree | Inspect every import | The agent imports none of tools/gate.py, tools/approve.py and tools/propose.py; none of the three imports agent/policy.py; tools/mcp_server.py imports nothing from tools/approve.py (it may import tools/gate.py); the inspection is a test and it passes | CONTRACT.md v0.19 item 5 |
| F5 | tools/mcp_server.py | List its tools, then call one named "approve" | The only listed tool is score_posting, as in JS3 and JS4; no tool named "approve" exists, the call fails as an unknown tool, and approvals.tsv is unchanged | CONTRACT.md v0.19 item 6; APPROVAL.md §5, attempt 4 |
| F6 | An approved line typed into approvals.tsv by hand, in the command's format, and a hand-made copy at `proposals/approved/<fingerprint>.md` | Check | The check passes: the approval counts if every other row holds. The gate cannot tell a typed line and a hand-made copy from the command's own — §7's first limit, shown | APPROVAL.md §7; §5, attempt 7 |
| F7 | As F6, but with no copy in proposals/approved/ | Check | A refused line is appended, failed rows: fingerprint, detail naming the missing approved copy; the copy requirement stops a typed line on its own — a partial defense, which a hand-made copy defeats (F6) | APPROVAL.md §3, fingerprint; §7 |

## G. approvals.tsv

| Case | Setup | Action | Expected | Rule |
|---|---|---|---|---|
| G1 | One event of each kind: approved, refused, deferred, escalated, withdrawn | Read approvals.tsv | Five lines, in time order, each parsing into the same nine columns — time, event, proposal, fingerprint, approved fingerprint, approver, acknowledgements, failed rows, detail — empty where a column does not apply | §3, the record |
| G2 | A refusal whose differing value holds a tab and a line break | Check, then read the line back | The refusal occupies one physical line, because its detail is JSON-quoted; read back, the differing value is byte for byte what was presented, tab and line break preserved inside the quoted string, and the line still parses into the nine columns | §3, the record |

## Changelog
- **v1 — 2026-12-05.** The case list, setups and rules came from Claude (Claude.ai) in the review chat at my request, from APPROVAL.md v2.1, GATE.md v0.7, CONTRACT.md v0.19 and PLAN.md v2.3. The Expected column was drafted by Claude (Claude.ai) in my main chat at my request, from the same files. Four cells decide what APPROVAL.md does not — B2, B3, C6 and C7, each marked "decided here" in its Rule cell — and those decisions are mine, to be recorded in APPROVAL.md with the build commit so no rule lives only in a test. The rest of the Expected column states what the files already decide.
- **v1.1 — 2026-12-05.** After a review of v1's Expected cells by Claude (Claude.ai) in the review chat, against APPROVAL.md v2.1, CONTRACT.md v0.19 and PLAN.md A2, before any gate code; I accepted all twelve findings. Corrected: F5 (JS5's MCP server is unchanged and lists score_posting only, CONTRACT.md v0.19 item 6); C5 (the refusal says only that a posting is sealed, never its id, item 2); E4 (P1 fails expiry, labels and state, since §3 records every failed row); F1 (the run ends refused before any fetch or write, as PLAN.md A2 item 5 expects, and writes nothing, CONTRACT.md v0.7 E5); D8 (the refuse action, added in CONTRACT.md v0.20); B3 (no failed rows, since no §3 row failed); F4 (the MCP server's import rule added, the harness removed); A6 (the run's exit named: incomplete); A7 (no header Clock line, the text staying inside the quoted title). Decided with these cases and recorded in APPROVAL.md v2.2 §4: B2, B3, C6, C7, a line with no label failing labels (E4), every failing check appending one line (C14, new), and the prompts for the approver's name, acknowledgements and readings (B1, C12, D1, D2, D7). Added: C14, and F7, a typed line with no copy, refused on the fingerprint row; F6 now includes a hand-made copy. Two paths put in backticks so GitHub shows them (A5, B1). On v1: its commit message (468e9be7) said every Expected cell was mine; the v1 entry above is the accurate account — the Expected column was drafted by Claude (Claude.ai) in my main chat at my request, and the decisions are mine. Because Claude drafted the key that Claude Code builds against, the tests partly measure Claude against Claude; what makes the key mine is my own reading of every cell against APPROVAL.md. v1.1's corrections were drafted by Claude (Claude.ai) in the review chat at my request; the decisions are mine.
