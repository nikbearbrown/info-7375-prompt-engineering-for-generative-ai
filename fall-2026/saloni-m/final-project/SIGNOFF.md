# SIGNOFF: the three devices

## 1. The gate: the contract and the tests, before the implementation

- `CONTRACT.md` and `tests/test_contract.py` were committed in `a362a8ba` (2026-12-20). At that point the tests
  could not run: 49 of 56 errored, because `optc/rules.py`, `loop.py`, `memory.py`, `gate.py`, `check.py` and
  `evaluate.py` did not exist ([raw output](evidence/raw/01-contract-tests-before-implementation.txt)). The
  implementation came after, in `c61790cb`.
- **Honest limit:** Claude drafted both the contract and the tests, from my pitch, my film brief and my JS5 gate.
  I directed it and accepted them. A test suite written by the same agent that then implements the code is a weaker
  gate than one written by me. At the implementation commit (`c61790cb`, 4 tests added), the commit message records 60/60 passing, which is consistent with that weakness.
- I did not write an independent test of my own.

## 2. The sign-off

### What I checked, and how

**Checked by me:**

- **Labels.** I reviewed and corrected the labels file, which was drafted with AI assistance
  ([SOURCES](SOURCES.md#what-i-did-saloni), commit `cfeb8531`).
- **PathAI.** I opened PathAI postings 8696752002 and 8696764002 in a normal browser; both were open, and I
  corrected them to open=yes (commit `67a7d098`). No screenshot or saved page was kept.
- **The live proposal.** I read it with `gate show` and checked its fingerprint (`5259a61c…`, shown 2026-12-20T23:28:42Z,
  [shown.jsonl](evidence/gate/shown.jsonl)), and opened all five network-first postings before approving it. My approval
  reason says "I verified that all five postings are accessible"
  ([record](evidence/gate/P-20261220T231802Z-live--approve--20261220T233040Z.json)).
- **My two formal gate decisions.** I refused the controlled-failure proposal at 2026-12-20T23:28:27Z (6:28:27 PM EST) and approved
  the live proposal as leads only at 23:30:40Z (6:30:40 PM EST) ([decisions.jsonl](evidence/gate/decisions.jsonl)).
- **The recorded refusal.** I checked that my formal refusal decision was recorded in `out/decisions.jsonl` at 6:28:27 PM EST
  (committed copy: [evidence/gate/decisions.jsonl](evidence/gate/decisions.jsonl)). I did not verify that the earlier [A5] gate
  refusal was logged; it was not ([CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md)).

**Run and checked by Claude, not by me:** the unit tests, the deliberate failure cases, the dev and held-out evaluations,
the live run, the independent check, `gate verify` and `gate export` on my approval, the controlled-failure trigger and
recovery scripts, the clean-clone script, the packet check and the audit reviewer. Their outputs are saved in `evidence/`
and `review/`. I did not run those commands myself.

### Not checked

These are true today. Keep the ones you did not check, and delete only those you did:

- I have not read the implementation files in `optc/`.
- I did not check the H-1B extract against USCIS records. A wrong row would give a wrong tier.
- I did not check that the regex years extraction is right on every posting. On 8 of 31 open postings the saved key sentences lost the years phrase, so years come from the first full-text extraction.
- There is no independent second labeller. The labels were drafted with AI assistance and reviewed and corrected by me, on one day.
- The hiring-lag guesses are not checked against anything. No data exists in this project.
- I did not test on any operating system other than macOS, or on a Python older than 3.13.
- The policy guards the agent's tools only. I did not check what another script on this machine could do.

### What I am not claiming

- Not that the tool helps anyone get hired. It measures screening accuracy on 20 held-out postings from 11 Massachusetts Greenhouse boards on one day.
- Not that "no refusal phrase" means a company will sponsor.
- Not immigration advice.
- Not that the independent check is independent of the extractor. It reads the same facts ([Gap Account](packet/audit-note.md#4-gap-account)).

### Signed or withheld

**WITHHELD.** Not signed yet: the final commit does not exist, and I have not reviewed the final packet.

## 3. The driver's seat

| who                                                                                                             | what                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| --------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Claude                                                                                                          | Wrote the code, the tests, the collection and split, the failure cases, the scripts and the first drafts of the docs, including CONTRACT.md. It ran the offline and live commands, `gate verify` and `gate export`, the clean-clone check and the audit reviewer. It found the Ginkgo regex miss, proposed the I3 change and proposed the second liveness check (v1.2). At my request it drafted the FRICTIONAL Evidence and Next step lines and the STRANGER-RUN section.                                                                                                                                                                                                                                                                                                                                                                   |
| AI-assisted drafting | Helped draft the initial labels file, which I subsequently reviewed and corrected ([SOURCES.md](SOURCES.md#what-i-did-saloni)). |
| me                                                                                                              | **Labels:** reviewed and corrected the draft; the PathAI browser check. **Choices put to me:** Python over Node 20; approving Claude's proposal of the second liveness check after the dev FAIL ([CONTRACT changes](CONTRACT.md#changes-after-the-contract-was-committed)). **Predictions, committed before each run:** held-out ([premortem](packet/premortem.md#predicted-on-2026-12-20-before-the-held-out-run)), controlled failure (`9bec433f`), audit (`9be7fde8`). **Gate:** the approval attempt the check refused [A5]; the refusal of the controlled-failure proposal; the approval of the live proposal as leads only. **Review and writing:** the 12 audit verdicts and the §5 controlled-failure review, the Narrow decision and the transfer reflection, the audit gap sentence, SOURCES "What I did", the FRICTIONAL entries. |

**Why my parts stay mine:** The decisions and judgments that are mine are the ones I made throughout this project: reviewing and correcting the labels, making the gate decisions, evaluating the audit findings, and deciding to narrow the system rather than treat it as ready for autonomous use. I personally checked the recommended job postings, reviewed the evidence, and took responsibility for the final decisions and reflections recorded under my name. I received assistance with implementation, testing, execution and documentation, but I have made sure to distinguish that work from the decisions, reviews and contributions that were my own.
