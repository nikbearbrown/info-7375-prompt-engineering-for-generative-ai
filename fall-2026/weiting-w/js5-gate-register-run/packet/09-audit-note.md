# 09 — Audit note, and the Gap Account

Three parts, in this order, and the order is checkable in `git log`: what I predicted a
reviewer would find, written and committed **before** anyone looked; what the reviewer
actually found; and what a reviewer of that kind could never reach.

## 1. What I predict a reviewer will find

Written before the review. If a prediction below turns out wrong, it stays, marked.

### 1.1 Predictions

| # | what I think they will say | how confident |
|---|---|---|
| R1 | The approver cannot be authenticated — anyone who can write to the tree can type the name — and the documents repeat this so often it reads like a hedge rather than a fix | near-certain. It is the biggest hole and I have said so five times |
| R2 | One person writes the rule, approves the proposal and audits the result. No separation of duties anywhere | near-certain |
| R3 | The controlled failure was chosen, predicted, implemented and triggered by the same person, so it demonstrates that one known gap is caught by one check built to catch it, and nothing about unknown gaps | likely |
| R4 | The fingerprint's `location` omission is presented as a deliberate teaching device, and a reviewer may read it as a bug reframed after the fact. The defence is commit order, and a reviewer should be told to check it rather than take my word | likely |
| R5 | `_location_passes_g4` in `proposal/build.py` duplicates JS3's `G4` logic instead of calling it, so the narrowing rule and the gate rule can drift | likely. I wrote the duplication knowingly and said so in the commit, which is not the same as it being a good idea |
| R6 | The evaluation set is seven cases, which is too few to support a rate, and 57% is quoted as though it were one | possible |
| R7 | Two of the seven evaluation cases are SEEDED and the skip rate includes them, so the headline rate mixes real and constructed inputs | possible, and if raised it is correct |
| R8 | The 24-hour expiry is arbitrary and does nothing about liveness, which is the risk it looks like it addresses | possible |
| R9 | `out/apply_later.md` carries no provenance, so the artifact most likely to be read alone is the one with the least context | possible |
| R10 | The tests pass in two Linux environments and the write-up should not be read as covering macOS | unlikely to be noticed, but it is true |

### 1.2 What I think they will *not* find

- The G3/G4 short-circuit itself. I expect a reviewer to accept it as reported, because
  it is reported prominently and with tests, and to spend their attention on whether my
  framing of it is fair rather than on whether it is real.
- Anything about JS1–JS3's own correctness. The packet links to them; a reviewer given
  this folder will read the links as context, not as subjects.

## 2. What the reviewer found

Reviewer: Claude (Opus 5), a separate read-only session, 2026-12-13. The exact prompt is
[`../reports/review-prompt.txt`](../reports/review-prompt.txt), saved before the reply
arrived; the reply is [`../reports/review-reply.md`](../reports/review-reply.md),
uncut, including the parts I think are wrong.

Fourteen findings. My judgement on each, and what I did:

| # | subject | genuine? | what I did |
|---|---|---|---|
| 1 | APPROVAL.md §10 and two packet documents said the controlled failure had been **run**, naming a report file that did not exist | **genuine, and the worst one** | §10 rewritten to say plainly that a unit test over a constructed proposal is not the run, and that nothing should be read as saying the demonstration happened until `reports/controlled-failure.md` exists. `packet/06` P1 and `packet/07` likewise |
| 2 | DECISION.md, SIGNOFF.md, FRICTIONAL.md and the approval record did not exist, and six documents referred to them | **genuine** | all written. The sign-off is the approver's and may be withheld; not writing it at all earns nothing, which is the finding's actual point |
| 3 | the packet and the claim graph were untracked | **partly genuine, and about me** | they *were* committed, on my Mac, and not in the container clone the reviewer read. I had been committing in two repositories, which is how a reviewer came to read a tree where my ordering claim was false. Judged genuine as a process finding and false as a statement about the submitted history; `../FRICTIONAL.md` records it |
| 4 | REGISTER.md §3.1 cited JS4's `netguard` and `caps` as enforcing rules in JS5, and nothing here imports them | **genuine** | §3.1 rewritten to list only what this folder's own code enforces, with a new §3.1a naming each borrowed claim and what is actually true. `packet/02` and `packet/03` rows A5 and A7 corrected the same way |
| 5 | §6.1 described truncation, a withheld count and an `unreviewed` state, none of which existed; and P8 runs *after* the reviewer reads the list | **genuine** | implemented in `tools/review_sheet.py` where attention is actually spent, with `out/unreviewed.json`; §6.1 rewritten to say the claim was backwards; `tests/test_attention_budget.py` exercises both columns |
| 6 | `--approver` defaulted to the one name on the allow-list, so P2 passed with nobody typing a name | **genuine** | `--approver` is now required. It buys exactly one thing: "a name on the list was typed" is now true. It is still not authentication |
| 7 | "fails closed on disagreement" was a label on a report field; any failing check already refused, and only one direction was detected | **genuine** | the block now detects both directions and says in a comment, in the code, that failing closed is a property of the loop and this block is diagnostic. The claim was never that it changed an outcome, but the wording invited that reading |
| 8 | `coverage_gaps` looked only at items, so the top-level `"narrowed"` escaped the fingerprint silently — falsifying PREDICTION §6.1's "addresses the class rather than the instance" | **genuine, and the most expensive** | amendment A1: top-level fields declared and hashed, version to v1.1, eight new tests. `reports/a1-predicted-effect.txt` was written before the code and `reports/a1-observed.txt` records that its own test-count prediction was wrong |
| 9 | the committed review sheet quoted a byte digest the proposal no longer had | **genuine** | regenerated, and A1 changed every digest anyway. The deeper point stands: the stale/live split the controlled failure dramatises happened for real in the committed record and nothing caught it |
| 10 | §5 declares six cases, the run reports seven; E3 and E4 do not test what §5 says they test | **genuine** | new §5.0 states all three discrepancies, keeps the seven-case denominator, and says the split changed the denominator after the table was written, which is what the early commit was bought to prevent |
| 11 | three copies of the G4 rule, one with dead code; and the drift test `proposal/build.py` names did not exist | **genuine** | one copy now, imported by the other two call sites. The named test exists: `test_js5_location_rule_agrees_with_js3s_own_rule`, plus a second showing it can report a difference |
| 12 | "615 postings" double-counts the 140 present on both days; `greenhouse:reddit` was not captured on a different day; `ashby:linear` unmentioned | **genuine** | 475 in REGISTER.md §4.1 with the arithmetic shown; APPROVAL.md §1.3 rewritten with all four boards and their counts; `packet/07` likewise |
| 13 | "three of the seven never ran" contradicts the table above it (one did not); the Python versions claimed had no evidence and were not the ones in the folder | **genuine** | corrected to one, with the P1–P8 row's "yes" qualified too. `reports/environments.txt` now holds captured output; the 3.14 figure was JS4's macOS Python carried into a sentence about JS5 |
| 14 | claims labelled `measured` were supported by a function *name* appearing in a file | **genuine** | behavioural claims now cite a line of captured output from `reports/pytest.txt`, and `graph/graph.md` states what "supported" does and does not mean |

**False positives: none that I can defend calling one.** Finding 3 is the only one where
the reviewer's statement about the repository was wrong, and it was wrong because of
something I did. The honest count is fourteen genuine findings out of fourteen, which is
not a result I expected and is worse than my prediction table in §1.1 allowed for.

### 2.1 How my predictions did

Of the ten in §1.1: **R1, R2, R3, R5 and R9 were found** (as findings 6, and in the
Gap Account's terms, 11, 9). **R4, R6, R7, R8 were not raised at all** — the reviewer
spent its attention on things that were broken rather than on framings it found
arguable, which is the better use of it. **R10 was found**, as finding 13, and more
precisely than I predicted it: I expected "the macOS claim is loose" and got "the
version numbers are not in the record at all".

What I got badly wrong is §1.2. I predicted a reviewer "will not find" the G3/G4
short-circuit and would "spend their attention on whether my framing of it is fair
rather than on whether it is real". That is exactly what did not happen: the reviewer
took the finding as given, as predicted, and then found nine things wrong with the
machinery I had built around it. My prediction assumed the documents were the strong
part and the code was the weak part. It was the other way round: the code mostly did
what it said, and the documents claimed more than the code did, which is the failure
mode this course is named for.

## 3. Gap Account — what a reviewer of this kind could never reach

A review is bounded by what the reviewer can see and by what they are. This section is
about the second.

### 3.1 Any reviewer reading this folder

- **Whether the commit order is real.** `git log --name-status --reverse` is the whole
  defence of "the rule came before the code", and a reviewer who reads the files without
  reading the history has no way to tell a rule written first from a rule written last
  and dated carefully. A reviewer in a different repository, or reading a zip, cannot
  check it at all.
- **Whether I am the approver.** No reviewer can establish this, because the gate
  cannot. The name in `approval/approval.json` is a string.
- **Whether the evaluation set is representative.** They can see that seven cases were
  chosen; they cannot see the cases I considered and dropped, because I did not write
  those down. That omission is mine and I noticed it too late to fix honestly.
- **Whether the postings are live.** Nothing in this folder touched a network. A
  reviewer would have to open four URLs themselves, and whatever they found would be
  about today, not about 2026-11-11.

### 3.2 A reviewer who is Claude

- **It cannot run anything.** The review is read-only, so every number it accepts, it
  accepts from a report I generated. A fabricated `reports/evalset.json` would read
  exactly like a real one. The defence is that the numbers are reproducible by running
  the commands, and the reviewer is not the one reproducing them.
- **It cannot refuse to be helpful.** Asked to find problems, it finds problems, and
  some of them will be problems because that is what was asked for. §2's job is to judge
  each finding, which means the judging is done by the person the findings are about.
- **It has no stake.** It will not be the one who opens four links, finds two of them
  are in cities I cannot work in, and loses the evening. The cost of the defect is
  invisible to it, so its sense of which findings matter is not calibrated to mine.
- **It wrote most of this code.** A reviewer auditing its own output is not independent
  in the way the word usually means, however the prompt is phrased.
  [`../SOURCES.md`](../SOURCES.md) says what it contributed.

### 3.3 A reviewer who is a classmate or a TA

- **Time.** Honestly auditing this folder is the better part of an hour. Nobody has that
  for a classmate's homework, so what a real classmate review reaches is the documents'
  surface — and the documents are the part I am best at making look careful.
- **The thing that would actually help.** Someone who has never seen this code reading
  `out/apply_later.md` cold and saying what they think it is claiming. That is the one
  audit that would have caught the location problem in JS3, and it is the one nobody
  performs because it looks too simple to be worth doing.

### 3.4 What no reviewer in any of these categories can reach

Whether the agent is worth having. Every document here argues about whether the machinery
is honest. None of them asks whether a scored list of four postings, two of which were
wrong, beats twenty minutes of reading a board by hand. I do not know the answer and this
packet is not evidence either way.

## Links out of this document

- `../SOURCES.md` — contains `what Claude contributed`
- `../graph/graph.md` — contains `stated-by-me`
- `03-action-surface.md` — contains `The approval surface is guarded against malformed
  approvals and not against unauthorised ones.`
