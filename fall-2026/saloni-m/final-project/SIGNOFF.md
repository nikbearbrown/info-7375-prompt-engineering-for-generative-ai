# SIGNOFF: the three devices

## 1. The gate: the contract and the tests, before the implementation

- `CONTRACT.md` and `tests/test_contract.py` were committed in `a362a8ba` (2026-12-20). At that point the tests
  could not run: 49 of 56 errored, because `optc/rules.py`, `loop.py`, `memory.py`, `gate.py`, `check.py` and
  `evaluate.py` did not exist ([raw output](evidence/raw/01-contract-tests-before-implementation.txt)). The
  implementation came after, in `c61790cb`.
- **Honest limit:** Claude drafted both the contract and the tests, from my pitch, my film brief and my JS5 gate.
  I directed it and accepted them. A test suite written by the same agent that then implements the code is a weaker
  gate than one written by me. All 56 passed on the first implementation run, which is consistent with that weakness.
- SALONI-WRITES: optional but strong. Write `tests/test_saloni.py` from CONTRACT.md alone, without opening `optc/`: 3–4 tests of properties you care about. Run them, commit them, and name them here with the result.

## 2. The sign-off

### What I checked, and how

SALONI-WRITES: list what YOU checked and how (e.g. "opened all 40 URLs on 2026-12-20 and labelled them", "read the rendered report before each gate decision", "ran the clean-clone script and read its output", "opened each posting that changed in the controlled-failure recovery").

### Not checked

These are true today. Keep the ones you did not check, and delete only those you did:

- I did not read every line of `optc/`. I read SALONI-WRITES (name the files you read).
- I did not check the H-1B extract against USCIS records. A wrong row would give a wrong tier.
- I did not check that the regex years extraction is right on every posting. On 8 of 31 open postings the saved key sentences lost the years phrase, so years come from the first full-text extraction.
- There is no second labeller. My labels are one person's judgment on one day.
- The hiring-lag guesses are not checked against anything. No data exists in this project.
- I did not test on any operating system other than macOS, or on a Python older than 3.13.
- The policy guards the agent's tools only. I did not check what another script on this machine could do.

### What I am not claiming

- Not that the tool helps anyone get hired. It measures screening accuracy on 20 held-out postings from 11 Massachusetts Greenhouse boards on one day.
- Not that "no refusal phrase" means a company will sponsor.
- Not immigration advice.
- Not that the independent check is independent of the extractor. It reads the same facts ([Gap Account](packet/audit-note.md#4-gap-account)).

### Signed or withheld

SALONI-WRITES: "Signed" or "Withheld", your name, the date and time, the final commit you are signing, and one sentence on why.

## 3. The driver's seat

| who | what |
|---|---|
| Claude | Wrote the code, the tests, the collection and split, the failure cases, the scripts and the first drafts of the docs. It ran the offline and live commands. It found the Ginkgo regex miss and proposed the I3 change. |
| me | SALONI-WRITES: (labels, gate decisions, predictions, verdicts, the decision, what you changed in the drafts) |

**Why my parts stay mine:** SALONI-WRITES: 2–4 sentences in your own words.
