# REGISTER — data, owners, the never-list, and the people in the data

Written after APPROVAL.md and before the supervised run. It covers what this agent
touches, who answers for it, what it is never allowed to do, and the people who are in
the data without having agreed to be.

## 1. Data

Every source and every file this folder reads or writes, with the label the real policy
gives it rather than the label that would be convenient.

| what | source | label | where it is stored | how long it is kept | how it is deleted |
|---|---|---|---|---|---|
| Greenhouse board capture, 2026-10-31, 163 postings | `GET boards-api.greenhouse.io/v1/boards/reddit/jobs`, captured by JS1 | **public** | `js2-loop-tools-diff/evidence/fixtures/`, in the repository | as long as the repository exists | deleting the file deletes it from my laptop; the repository is public on GitHub, so the history keeps it until the history is rewritten, which is not in my control |
| Ashby and Lever board captures, 2026-11-11, 452 postings with bodies | `GET jobs.ashbyhq.com` and `GET api.lever.co` public endpoints, captured by JS2 | **public** | `js2-loop-tools-diff/evidence/raw/`, in the repository | same | same |
| `resume.persona.json` — Avery Quill | written by me | **synthetic** | `js3-filter-tool-score/data/`, in the repository | same | same |
| My real résumé, my real contacts, my real application tracker | mine | **personal** | **my laptop only.** Not in this repository, not in any capture, not in any prompt I sent to a model for this assignment | until I delete them | deleting the files |
| The proposal | derived from the 2026-11-11 capture | **public**, derived | `proposal/proposal.json` | with the repository | same as the captures |
| Approval records and the spent log | typed by me | **personal (mine), low sensitivity** — my name and timestamps of when I was at my desk | `approval/approval.json`, `approval/spent.jsonl` | with the repository | same as the captures |
| The one downstream artifact | written by the gate | **public**, derived | `out/apply_later.md` | with the repository | same |
| Posting bodies | the boards | **public, but about other people** — see §4 | with the captures | same | same |

### 1.1 What "deleted" honestly means here

Deleting a file from my laptop deletes it from my laptop. This repository is public and
its history is not mine to rewrite, so anything committed is effectively permanent from
my side. Saying "deleted in 30 days" would be a retention policy I cannot enforce. The
real answer is: public data goes in and stays; personal data never goes in.

## 2. Owners

| role | who | what they can do |
|---|---|---|
| decides what the agent proposes | Weiting Wang | writes APPROVAL.md, sets the field list, sets the budget |
| approves or refuses a proposal | Weiting Wang | the only name in `approval/approvers.txt` |
| can pause it | Weiting Wang | there is nothing running on a schedule; the agent only runs when a command is typed, so "pause" means "stop typing the command" |
| could halt it from outside | the instructor or a TA for this course | by telling me to stop, which I would do |

There is one person in the first three rows and no separation of duties. The person who
writes the rule approves the thing the rule governs, so the rule can be bent by the one
person it constrains and nobody would see it. That is recorded here, in
`packet/09-audit-note.md`'s Gap Account, and in SIGNOFF.md's "Not claiming".

## 3. The never-list

Split into what code actually prevents and what is only my rule, because presenting the
second as the first would be the exact overclaim this course is about.

### 3.1 Enforced in code **in this folder**

Corrected on 2026-12-13 after a read-only review (finding 4) checked this table and
found four of its six rows citing enforcement that does not exist here. The original
rows pointed at JS4's `plan/netguard.py` and `plan/caps.py`, and nothing in
`js5-gate-register-run` imports either of them — no `R-CAP` can be raised, no budget
can bind. That is borrowed enforcement dressed as a control, in the very table built
to keep the two apart, and it is the worst single finding in the review because the
citation looked checkable.

What is actually enforced, by code in this folder:

| never | enforced by | what breaks if it is violated | checked by |
|---|---|---|---|
| never act on a proposal without an approval | `approval/gate.py` P1–P8; the write of `out/apply_later.md` is inside the `APPROVED` branch and nowhere else | nothing downstream is produced | `tests/test_gate.py` |
| never let an approval cover a proposal it was not given for | P4 (field-list digest) and P5 (byte digest), both over the file as it is now | `R-FINGERPRINT` or `R-BYTES` | `tests/test_fingerprint.py`, `tests/test_gate.py` |
| never let a new proposal field escape the digest unnoticed | `approval.fingerprint.coverage_gaps` over items **and** top-level keys; canonicalisation refuses on a gap | `ProposalShapeError`, and `proposal.build` exits non-zero | `tests/test_fingerprint.py` |
| never spend one approval twice | P7 against `approval/spent.jsonl`, which the gate only ever opens with `"a"` | `R-REPLAY` | `tests/test_gate.py` |
| never show a reviewer a list longer than one review holds | `tools/review_sheet.py` truncates at the budget and writes the rest to `out/unreviewed.json`; P8 refuses an over-budget proposal as a backstop | the sheet is truncated, the remainder is `unreviewed`; `R-BUDGET` at the gate | `tests/test_attention_budget.py` |

### 3.1a Not enforced here, and previously claimed as enforced

| never | what the earlier version of this table said | what is actually true |
|---|---|---|
| never connect to the network | JS4's netguard and a `network_connections: 0` budget enforce it | **no code in this folder imports them.** What is true is narrower and still useful: this folder contains no fetch path at all, so there is nothing to enforce against. That is an absence, not a control, and §3.2 is where absences belong |
| never write outside this folder | JS4's `plan/caps.py` path globs | **not imported.** Every write in this folder is to a path hard-coded under it. Nothing stops a future commit writing elsewhere |
| never scrape beyond the allow-list | the endpoints in §1 | true, and for the same reason: no fetch path exists here |
| the spent log is "append-only" | enforcement | it is a plain file that `gate.py` opens with `"a"`. Anyone with an editor can rewrite it, and on a fresh clone it does not exist at all, so P7 starts with an empty set |

### 3.2 My rule only — not enforced by anything

| never | why code does not stop it |
|---|---|
| never apply to a posting | there is no apply code, which is not the same as a prevention. Nothing stops me adding one |
| never email, message, or DM anyone | same: no such code exists, no check forbids it |
| never log in to a board | same |
| never store another person's data | **this is the honest gap.** The posting bodies in §1 contain other people's writing, and sometimes names and contact details of recruiters. Nothing greps for that, nothing removes it, and nothing warns me. §4 is what I can say about it instead of a control |

A never-list whose second half has no enforcement is still worth writing down. Writing
it down is what makes the asymmetry visible; claiming the second table is as strong as
the first would not.

What §3.1 got wrong on its first attempt is worse than a plain overclaim: it cited a
real file in a real sibling folder, so the claim read as verifiable and was never
verified. Opening a citation to see whether it says what it is cited for is the whole
of `packet/linkcheck.py`, and I did not apply it to my own prose.

## 4. People

### 4.1 Whose data is in here

Not the persona's. Avery Quill is fiction and consents to nothing, and a fictional
applicant protects **me** — it keeps my real résumé and contacts out of a public
repository. It does nothing whatsoever for the other people in the data. Simulated
people are not consent.

The people actually in the data are the ones who wrote the **475 distinct**
postings: recruiters,
hiring managers and whoever at each company writes job descriptions. (163 on 2026-10-31 and 452 on 2026-11-11, with 140 present on both days, so 615
would be double-counting and the review on 2026-12-13 was right to say so.) Their
words are in this repository verbatim. They published them on a public board for candidates to read.
They did not publish them to be parsed, scored, diffed across two days, quoted in six
assignments and committed to a public student repository, and no reading of "public"
turns that into agreement.

### 4.2 What I actually do about it

- No posting body is reproduced in any document in this folder beyond a short quoted
  span that is being analysed, and each quoted span is there because a claim depends
  on it.
- No recruiter is named anywhere in this folder.
- Company names appear, because the boards are the companies' own and the point of the
  evidence is that it can be rechecked.
- The captures stay as the boards returned them. Editing them to look tidier would
  break every digest and every claim built on them.

### 4.3 How someone affected could contest it

A person who finds their writing in this repository and wants it gone can open an issue
on the repository or email me at the address on my GitHub profile. What I can actually
do: delete the file from my working copy and stop citing it. What I cannot do: remove it
from the repository's history, because the repository is the course's and rewriting its
history is not mine to do. I would forward such a request to the instructor, and I would
say plainly to the person that the history is outside my control rather than promising a
deletion I cannot perform.

That is a weak remedy. It is the true one.

## 5. One case where the responsible output is "stop and ask a person"

**A posting whose location field is empty, or says something the persona's list cannot
be compared against.**

The filter's location gate asks whether any phrase in `locations_ok` occurs in the
location string. For `""`, for `"Multiple locations"`, for `"EMEA"`, the answer is "no
phrase occurs", and the gate would reject — which looks like a decision and is actually
a coin landing on its edge. The posting might be in Boston. The gate cannot tell, and a
rejection recorded as `G4_location` would be an unsupported claim with a refusal code
attached to make it look supported.

The responsible output is `defer`, with `recheck_after` and the reason "location
unreadable, a person has to open the posting". APPROVAL.md §4.2 defines deferral so that
this has somewhere to go: the item leaves the automated path, nothing downstream runs,
and the deferral never ripens into an approval on its own.

This case is not hypothetical in shape — JS3 found 157 of 452 postings with
`body is None`, and `cannot_score` exists as a bucket for exactly that reason: *I
don't know* is a value, not a failure. §5 extends the same discipline from the body to
the location.

### 5.1 What this register changed after the run

*Filled in after the supervised run, dated, with the commit it followed. Left empty
here so that a change made because of the run can be told apart from a rule written
with the answer already known.*
