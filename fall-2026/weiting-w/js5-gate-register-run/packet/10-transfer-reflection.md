# 10 — Transfer reflection

The decision itself is in [`../DECISION.md`](../DECISION.md). This is what transfers out
of it.

## One task I now hand to an agent more readily

**Recomputation and cross-checking of things I have already defined.**

Four digests, 3,210 claims over six checks, 452 postings against a signal-word list, a
link checker that opens 60-odd targets and confirms each says what the citation claims:
every one of those is a task where being tireless beats being clever, and where my own
error rate is the binding constraint. In JS4 I transcribed a SHA-256 by eye and got one
hex digit wrong — `…9f000454ea…` for `…9f000464ea…` — and a script I had written to
recompute all four caught it. In JS5 two of my link assertions named strings that were
not in the files, and the checker caught both, including one that named `scorer.py`
where the file is `score.py`.

What makes this safe to hand over is not that the agent is accurate. It is that the
task has an independent check available: a second digest over different bytes, a test
that reads the file, a grep. Where I can write the check, I can delegate the work.

## One task I am keeping, and practising

**Deciding what a check must cover.**

The defect this whole assignment turns on is a coverage decision, twice over. JS3's
amendment A1 replaced a job-family allow-list with a denylist to stop good postings being
dropped — a decision about coverage, correct in its aim, which silently removed the
location gate from the path for every posting it rescued. And JS5's fingerprint covers a
hand-written list of fields with `location` outside it, which is the same shape of
mistake made deliberately so I would have to watch it happen.

Both failures were invisible to every test that existed, because a test checks that a
check does what it was built to do and cannot tell you what it was never asked about.
Reachability is not visible in a list of checks. `G4_location` stopping 2 postings out of
452 in JS4 was a number I read as a statistic and should have read as a symptom.

I am not handing this over, and the reason is not that an agent would be bad at it. It is
that I would not be able to tell. I could not check a coverage argument I had not made
myself, and this assignment is the evidence: I made the coverage argument in APPROVAL.md
§3.2 in writing, before any code, and I still walked into P3's failure and wrote
"because every proposal has to pass the gate, no posting outside the persona's locations
can reach a reviewer" into the claim graph. The gap between stating a limit and believing
it is the thing I need the practice on.

## What carries forward

- A check that has never bound has not been shown to work. JS3 learned it, JS4's
  two-column matrices formalised it, JS5 extends it to reachability: a check that has
  never *run* has not been shown to work either, and nothing in a passing test suite
  tells you which is which.
- *I don't know* is a value. JS3's `cannot_score`, JS4's `insufficient`, JS5's
  `unreviewed` and `defer` are the same idea at three different layers, and the fourth
  place it belongs — a location the gate could not read — is in
  [`../REGISTER.md` §5](../REGISTER.md).
- A gate guarantees that a person saw something. It guarantees nothing about what they
  saw. The reviewer's attention is the scarce thing, and a budget of ten items is a claim
  about my attention that I measured once and should re-measure.

## Links out of this document

- `../DECISION.md` — contains `One task handed to an agent more readily`
- `../REGISTER.md` — contains `stop and ask a person`
- `06-premortem.md` — contains `I predicted the error and then made it anyway.`
- `../../js4-plan-evidence-memory/FRICTIONAL.md` — JS4's record of the transcribed digest
