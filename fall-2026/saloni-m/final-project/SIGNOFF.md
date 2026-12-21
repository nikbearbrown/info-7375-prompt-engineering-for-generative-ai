# SIGNOFF: The Three Devices

## 1. The gate: the contract and tests, before the implementation

- `CONTRACT.md` and `tests/test_contract.py` were committed in `a362a8ba` (2026-12-20). At that point, the tests could not run: 49 of 56 tests errored because `optc/rules.py`, `loop.py`, `memory.py`, `gate.py`, `check.py`, and `evaluate.py` did not yet exist ([raw output](evidence/raw/01-contract-tests-before-implementation.txt)). The implementation came later, in `c61790cb`.

- **Honest limit:** Claude drafted both the contract and the tests from my pitch, my film brief, and my JS5 gate. I directed the work and accepted the resulting documents. A test suite written by the same agent that subsequently implements the code is a weaker gate than one written independently by me. At the implementation commit (`c61790cb`), four tests were added, and the commit message records 60/60 passing. This is consistent with that limitation.

- I did not write an independent test suite of my own.

## 2. The sign-off

### What I checked, and how

**Checked by me:**

- **Labels.** I reviewed and corrected the labels file, which was initially drafted with AI assistance ([SOURCES](SOURCES.md#what-i-did-saloni), commit `cfeb8531`).

- **PathAI.** I opened PathAI postings `8696752002` and `8696764002` in a normal browser. Both were open, and I corrected their labels to `open=yes` (commit `67a7d098`). I did not save screenshots or copies of the pages.

- **The live proposal.** I read the proposal using `gate show`, checked its fingerprint (`5259a61c…`, shown at `2026-12-20T23:28:42Z` in [shown.jsonl](evidence/gate/shown.jsonl)), and opened all five Network First postings before approving the proposal. My approval reason states: "I verified that all five postings are accessible" ([approval record](evidence/gate/P-20261220T231802Z-live--approve--20261220T233040Z.json)).

- **My two formal gate decisions.** I formally refused the controlled-failure proposal at `2026-12-20T23:28:27Z` (6:28:27 PM EST) and approved the live proposal as leads for further human review only at `2026-12-20T23:30:40Z` (6:30:40 PM EST) ([decisions.jsonl](evidence/gate/decisions.jsonl)).

- **The recorded refusal.** I checked that my formal refusal was recorded in `out/decisions.jsonl` at 6:28:27 PM EST. The committed copy is [evidence/gate/decisions.jsonl](evidence/gate/decisions.jsonl). I did not verify that the earlier A5 gate refusal was logged; it was not ([CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md)).

**Run and checked by Claude, not by me:** the unit tests, deliberate failure cases, development and held-out evaluations, live run, independent check, `gate verify` and `gate export` on my approval, controlled-failure trigger and recovery scripts, clean-clone checks, packet checks, and audit reviewer. Their outputs are saved in `evidence/` and `review/`. I did not run those commands myself.

### Not checked

- I have not read the implementation files in `optc/`.
- I did not check the H-1B extract against USCIS records. An incorrect row could produce an incorrect sponsorship tier.
- I did not verify that the regex years extraction is correct for every posting. On 8 of 31 open postings, the saved key sentences lost the years phrase, so the years information comes from the first full-text extraction.
- There was no independent second labeller. The labels were drafted with AI assistance and reviewed and corrected by me, on one day.
- The hiring-lag estimates are not validated against data. The project contains no data establishing their accuracy.
- I did not test on an operating system other than macOS or on a Python version older than 3.13.
- The policy guards the agent's tools only. I did not check what another script running on this machine could do.

### What I am not claiming

- I am not claiming that this tool helps anyone get hired. The evaluation covers 20 held-out postings from 11 Massachusetts Greenhouse boards on one day; it does not establish real-world employment outcomes.
- I am not claiming that the absence of a sponsorship-refusal phrase means a company will sponsor an applicant.
- I am not presenting this project as immigration advice.
- I am not claiming that the independent check is independent of the extractor. It reads the same underlying facts ([Gap Account](packet/audit-note.md#4-gap-account)).

### Signed or withheld

**SIGNED.** Saloni Mathure, 2026-12-20, 21:00 EST. I reviewed the submission at commit `a3dc14b0275207836a61251b2ae7e94e17604aa4` on branch `saloni-m/final-project`. The signing commit that follows it changes only this paragraph. I sign because the packet states what I checked, what I did not check and what I am not claiming, and I accept responsibility for the decisions recorded under my name within those limits.

## 3. The driver's seat

| Who                  | What                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Claude               | Wrote the code, tests, collection and split, failure cases, scripts, and first drafts of the documentation, including `CONTRACT.md`. Ran the offline and live commands, `gate verify`, `gate export`, clean-clone checks, and audit reviewer. Found the Ginkgo regex miss, proposed the I3 change, and proposed the second liveness check (v1.2). At my request, drafted the FRICTIONAL Evidence and Next step lines and the STRANGER-RUN section.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| AI-assisted drafting | Helped draft the initial labels file, which I subsequently reviewed and corrected ([SOURCES.md](SOURCES.md#what-i-did-saloni)).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Me                   | **Labels:** reviewed and corrected the draft; performed the PathAI browser check. **Choices put to me:** Python over Node 20; approving Claude's proposal for the second liveness check after the development evaluation failed ([CONTRACT changes](CONTRACT.md#changes-after-the-contract-was-committed)). **Predictions, committed before each run:** held-out evaluation ([premortem](packet/premortem.md#predicted-on-2026-12-20-before-the-held-out-run)), controlled failure (`9bec433f`), and audit (`9be7fde8`). **Gate:** attempted to approve the controlled-failure proposal, but the gate refused it under A5; formal refusal of the controlled-failure proposal; approval of the live proposal as leads for further human review only. **Review and writing:** the 12 audit verdicts, the §5 controlled-failure review, the Narrow decision and transfer reflection, the audit gap sentence, SOURCES "What I did", and the FRICTIONAL entries. |

**Why my parts stay mine:** The decisions and judgments that are mine are the ones I made throughout this project: reviewing and correcting the labels, making the gate decisions, evaluating the audit findings, and deciding to narrow the system rather than treat it as ready for autonomous use. I personally checked the recommended job postings, reviewed the evidence, and took responsibility for the final decisions and reflections recorded under my name. I received assistance with implementation, testing, execution, and documentation, but I have distinguished that work from the decisions, reviews, and contributions that were my own.
