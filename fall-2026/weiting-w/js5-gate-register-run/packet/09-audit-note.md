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

*Empty until the review has happened. The review's exact prompt and the reply's date go
in `../SOURCES.md`, and the reply is quoted rather than summarised where it is judged.*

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
