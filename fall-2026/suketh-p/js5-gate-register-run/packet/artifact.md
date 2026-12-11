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

- Claude Code wrote the Python in this folder, both JS5's and what JS5 inherited from JS1 to JS4, and every test except one. In JS5 it also wrote the logs, REPORT.md, CLAIMS.md and these packet drafts. The tools and sources are listed in [SOURCES.md](../SOURCES.md).
- The student wrote `tests/test_gate_student.py`, before any gate code; APPROVAL.md; REGISTER.md; the failure prediction; the 12 eval labels; the replies approving R1 to R6; the gate decisions; FILTER.md's rules, in JS3; and FRICTIONAL.md.
- Still to come from the student: `failure/RECOVERY.md`, the audit note's predictions, rulings and Gap Account, the transfer reflection with the decision, the confirmation of [brief.md](brief.md), and the sign-off.

## License

The course repository's MIT license ([LICENSE](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/75a49e4abf6ee1857030f7c8749eea98b12ce3b9/LICENSE)).

## Decisions revised after testing

- The report's times. REPORT.md v0 gave EST times that Claude Code had converted by hand from UTC records. Tracing the claims showed that no record states a converted time, and four claims failed the check. v1 quotes each time as its record has it ([CLAIMS.md](../CLAIMS.md)).
- PAUSE. REGISTER.md gives the student a PAUSE for "collection and publication", but only the gate read it. Two tests written first, then a check before any request, make both live commands refuse while a PAUSE file is present (commits `02a13c08` and `b4566bbd`).
