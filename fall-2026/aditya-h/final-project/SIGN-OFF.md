# Sign-off and driver's seat: ProductLens AI

Aditya Hasija · INFO 7375 final project · links: [evidence](packet/evidence.md), [audit note](packet/audit-note.md), [roadmap](ROADMAP.md)

> **How this was made:** Claude Code proposed the factual lists in sections 1–3 and 5 from the evidence files, on 2026-12-20. Aditya accepted them as written on 2026-12-20. Sections 4 and 6 are Aditya's own words.

## 1. What was checked, how, and by whom

| Checked | How | By |
|---|---|---|
| 67 offline tests pass: 50 contract tests T01–T50, plus 17 more | `python3 -m unittest discover -s tests -t .`, run in a fresh clone on 2026-12-20 | Claude Code; repeated by the reviewer |
| The tests catch deliberately wrong code | `python3 tools/mutation_check.py`: the control passes, and 12/12 mutants are caught | Claude Code; repeated by the reviewer |
| Corpus excerpts match the saved source pages, and the frozen files are unchanged | `python3 corpus/verify_corpus.py`: 44 sources, 0 failures, 15/15 frozen | Claude Code |
| Prompts and code unchanged since before the held-out runs | `shasum -a 256 -c eval/PROMPT-CONFIG-FREEZE.sha256`: 25/25 OK | Aditya before the held-out runs; Claude Code after, and again after the audit |
| The preserved evidence has not been altered | `shasum -a 256 -c SHA256SUMS` in each evidence folder | Claude Code; repeated by the reviewer |
| The live system worked end to end | Live F9 and F3 controlled failures, the planted-failure suite, and 20 A vs C runs | **Aditya ran them**; Claude Code read the logs |
| Brief quality, A against C | Blind grading of 20 briefs against the grading guide | **Aditya**, with ChatGPT consulted on the guidelines and failure cases |
| Grades fixed before anyone saw the key | Commit order 683b00b → ffc5228 → 1cfe146 → 351d0a2; key hash matched `4a11ff37…` | Claude Code; confirmed by the reviewer |
| Results computed correctly | Pre-registered `eval/analyze_results.py` | Claude Code; the reviewer's recomputation matched exactly |
| An outside look at the whole project | A fresh Claude reviewer, without Aditya's predictions: 18 findings | Claude subagent; **judged by Aditya** |
| The quick start works from a fresh clone | Clone, tests, mock run, both gates, `verify` | Claude Code and the reviewer; the stranger run is in [STRANGER-RUN.md](STRANGER-RUN.md) |
| Links between documents work | Link script over every tracked `.md` file: 0 missing | Claude Code |
| Signed before any code was written | Transcript timestamps: sign-off 67 s before the first implementation file | Claude Code ([sequencing evidence](evidence/audit/contract-sequencing.md)) |

## 2. Not checked

- **Repeat runs:** each live run was done once. Variation between runs was not measured.
- **Local CLI configuration:** whether `claude -p` loads the user's `CLAUDE.md`, settings or MCP servers in live mode.
- **Raw evaluator output:** whether any live evaluator response was silently dropped by the severity filter. The raw output is not logged.
- **Excerpts since the freeze:** the excerpts were not re-checked against the live web pages after the corpus freeze (2026-12-19).
- **Other Python versions and systems:** compatibility with Python 3.11 (only 3.13.3 was tested), and Windows or Linux.
- **A second grader:** none graded the briefs.
- **Individual grading judgements:** which claims were judged unsupported. The notes column is empty.
- **ChatGPT:** what was shared with it during grading.
- **Review depth:** how closely the gate content was read before each approval. The records cannot show this.
- **Roadmap fixes:** none of the fixes in ROADMAP.md has been written or tested.
- **Final submission copies:** the course-repo copy and the zip, from a fresh checkout (to be updated at submission).

## 3. What is not claimed

- **Better decisions:** that ProductLens helps product managers make better decisions, or that its briefs are better than a single well-written prompt.
- **Significance:** any statistically significant difference between A and C.
- **Unknown errors:** that the evaluator detects unknown real-world errors. The planted faults were templated and named in its prompt.
- **Gate 2 and review:** that Gate 2 binds the whole export, or that the approvals show thorough review.
- **Safety under attack:** no refusal, budget stop or injection attempt happened live.
- **Production readiness:** that the system is production-ready, secure, or fit to use on real company data.
- **Tests before code:** that the test code was written before the implementation. Aditya's test list was.
- **Detection by Aditya:** that Aditya independently detected the planted errors at Gate 2.

## 4. Signed or withheld (Aditya)

**Decision (Aditya, typed in chat on 2026-12-20, copied word for word):**

Signed: Aditya Hasija, 2026-12-20. I sign for what sections 1–3 say, and for nothing beyond it.

He accepted the lists in sections 1–3 and 5 as written, in the same message.

**The "not checked" item that concerns me most:**

*Aditya's own words, typed in chat on 2026-12-20 and copied word for word.*

What concerns me most is the effectiveness of human approvals. Having an approval gate does not necessarily mean that everything has been thoroughly reviewed. I want to make sure that the person approving has all the relevant information and understands what they are approving.

## 5. Driver's seat: who did what

**Claude Code did:**
- proposed narrowing the November PRD to this command-line design;
- wrote all of the code, the agent, baseline and evaluator prompts, and the test code for Aditya's test list;
- collected the corpus excerpts and checked the publishers' terms;
- automated the fetching of two sites that forbid it, a mistake it recorded;
- proposed the budget numbers, the five tools and blind grading;
- found and fixed the empty-grading-sheet bug and the dishonest mutation check;
- wrote the history-rewrite plan, the evidence documents, the blind packet, the analysis script and the failure-case root causes;
- made the documentation corrections after the audit.

**Aditya did:**
- wrote the six gate documents and the contract (T01–T50) in his own words, and signed the gate;
- set every threshold, the held-out split and the pre-mortem, and added F9, the failure mode the evaluation is built around;
- set the terms-first rule, approved the corpus with corrections, and authorised the history rewrite;
- ran every live run, typed every live confirmation and made every gate decision;
- graded all 20 briefs blind, chose the five failure cases and ran the unblinding;
- wrote the audit predictions, judged all 18 findings and wrote the Gap Account;
- made the ship / narrow / defer / stop decision;
- did the stranger run and the demo.

**A fresh Claude subagent did:** the independent audit.

## 6. Why that part stays mine (Aditya)

*Aditya's own words, typed in chat on 2026-12-20 and copied word for word.*

As a product manager, I believe AI should help me make better decisions, not make those decisions for me. I should remain responsible for defining what success looks like, evaluating the results and deciding what is acceptable.

The final evaluation was a good example. I expected ProductLens to perform better, but the actual results forced me to reconsider some of my assumptions. It would have been easy to focus only on the positive metrics and overlook the shortcomings.

One of my biggest takeaways from this project is that using AI effectively requires being more involved and critical, not less. Ultimately, I am responsible for the product and its outcomes.
