# Artifact · Job-Search Agent 5

*Claude Code drafted this page on 2026-12-11.*

## What was shipped

- [approved/P-2026-12-11-2.md](../approved/P-2026-12-11-2.md): the list the gate published after the student's decision. It holds one Databricks posting, AI Engineer – Forward Deployed Engineering (AI FDE), for the student to check by hand, and it says "The agent applies to nothing."
- The code that produced it. JS5 added eight modules to `jobwatch/` (`lookup`, `postingfacts`, `postingchecks`, `evalscore`, `propose`, `gate`, `decide`, `recheck`), five checks to `checks/` (`lookup_check`, `select_eval_candidates`, `claim_graph`, `validate_packet`, `packet_links`) and fifteen test files to `tests/`, and changed one inherited module, `jobwatch/__main__.py`, for PAUSE. The rest comes from JS1 to JS4.

## How to reproduce it offline

From the JS5 folder, with nothing to install. The suite was run on Python 3.10.19, 3.12.7, 3.13.3 and 3.14.6.

```bash
python3 -B -W error -m unittest
```

```bash
python3 -I checks/lookup_check.py runs/2026-12-11-shortlist-1
```

```bash
python3 -I checks/claim_graph.py claims/graph.json
```

```bash
python3 -I checks/validate_packet.py packet
```

```bash
python3 -I checks/packet_links.py packet
```

The exact commands of every step, and what each printed in JS5: [README.md](../README.md).

## What it shows, and what it does not

What the run shows, claim by claim, and what it does not show: [REPORT.md](../REPORT.md). How each claim was traced, and the limits of that trace: [CLAIMS.md](../CLAIMS.md).

## Who wrote what

- Claude Code wrote the Python in this folder, both JS5's and what JS5 inherited from JS1 to JS4, and every test except two, which the student wrote: `tests/test_gate_student.py`, in JS5, and `tests/test_review_empty_board.py`, in JS2 ([JS2's SOURCES.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/9c1db189e1d5bff23827971314e870ecd8fb1bc7/fall-2026/suketh-p/js2-loop-tools-diff/SOURCES.md)). In JS5 it also wrote the logs, REPORT.md, CLAIMS.md and these packet drafts. The tools and sources are listed in [SOURCES.md](../SOURCES.md).
- The student wrote `tests/test_gate_student.py`, before any gate code; `tests/test_review_empty_board.py`, in JS2; APPROVAL.md; REGISTER.md; the failure prediction; the recovery review, `failure/RECOVERY.md`; the audit predictions and the choice of reviewer, in `packet/audit-note.md`; the confirmation of the changed brief; the transfer reflection with the decision, `packet/transfer-reflection.md`; the 12 eval labels; the replies approving R1 to R6; the gate decisions; FILTER.md's rules, in JS3; and FRICTIONAL.md.
- The student also wrote the audit note's rulings on the review's findings, the Gap Account and the sign-off.

## Student, course and code

- Suketh Reddy Produtoor (GitHub `sukethrp`), INFO 7375, Assignment 10.
- Code, in lines of the 115 Python files in this folder (17,800 lines): the student wrote 157, in `tests/test_gate_student.py` and `tests/test_review_empty_board.py`; Claude Code wrote the other 17,643. No external code is copied in. The code uses Python's standard library only, and Claude Code's packet checks import the course's reference validator from the course repository when they run ([the count](../evidence/packet/2026-12-11-code-estimate-and-style.txt)).

## Style

PEP 8, except line length, which the code does not keep to 79 characters. pycodestyle 2.11.1 with its defaults reports 4,576 issues, 4,542 of them lines over 79 characters; with `--max-line-length=120` it reports 170, of which 136 are lines over 120 characters and the rest other layout issues (several statements on one line, continuation-line indents, blank lines). The code is left as it ran in JS5 ([the check](../evidence/packet/2026-12-11-code-estimate-and-style.txt)).

## License

The course repository's MIT license ([LICENSE](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/75a49e4abf6ee1857030f7c8749eea98b12ce3b9/LICENSE)).

## Decisions revised after testing

- The report's times. REPORT.md v0 gave EST times that Claude Code had converted by hand from UTC records. Tracing the claims showed that no record states a converted time, and four claims failed the check. v1 quotes each time as its record has it ([CLAIMS.md](../CLAIMS.md)).
- PAUSE. REGISTER.md gives the student a PAUSE for "collection and publication", but only the gate read it. Two tests written first, then a check before any request, make both live commands refuse while a PAUSE file is present (commits `02a13c08` and `b4566bbd`).
