# Evidence

**The claim-to-evidence graph** is [CLAIMS.md](../CLAIMS.md). It is generated from
[`claims.json`](../claims.json) and checked by [`tools/check_claims.py`](../tools/check_claims.py). Every
claim the README makes is traced to its evidence. Unsupported claims are marked, and the removed
orphan claim is recorded with its reason.

**The evidence, by part of the brief.**

- **Gate:**
  - [APPROVAL.md](../APPROVAL.md);
  - the tests, run after the code: [`evidence/js5/tests-after-code-2026-12-13.txt`](../evidence/js5/tests-after-code-2026-12-13.txt),
    87 JS5 tests plus 274 inherited, after they had failed on import before the code existed
    ([`tests-before-code`](../evidence/js5/tests-before-code-2026-12-13.txt));
  - the [fingerprint demo](../evidence/js5/fingerprint-demo-2026-12-13.json);
  - the [refuse demo](../evidence/js5/refuse-demo-2026-12-13.json);
  - the [real expiry](../evidence/js5/case14-real-expiry-2026-12-13.txt);
  - the [evaluation set](../evidence/js5/evalset-20261213T083154Z.md).
- **Register:**
  - [REGISTER.md](../REGISTER.md) and [`register.json`](../register.json);
  - the [cleanup dry run](../evidence/js5/cleanup-dry-run-2026-12-13.json);
  - the [E5 case](../evidence/js5/deferral-case-E5-2026-12-13.json).
- **Controlled failure:** [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md), and its outputs in
  [`evidence/js5/controlled-failure/`](../evidence/js5/controlled-failure/).
- **The Day 4 run:**
  - [`runs/20261213-day4-LIVE/report.md`](../runs/20261213-day4-LIVE/report.md); its check report
    passed;
  - the [review file](../gate/review/20261213-day4-LIVE-4c91d50b32ba.md) Shreyash decided on.

**Checks that fail differently from what they check.**

- [`tools/check_single_use.py`](../tools/check_single_use.py) imports nothing from the agent and
  recomputes the hash chains itself.
- JS4's [`js4/check_report.py`](../js4/check_report.py) recounts the report from the saved bytes.
- The evaluation set runs the rules on real bytes and on planted copies with one change each.

The method comes from JS4's tool evidence matrix
([EVIDENCE.md](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/blob/90b599126efe0d2053affdbce4ca7fc7d7c5bcc6/fall-2026/shreyash-y/js4-plan-evidence-memory/EVIDENCE.md)).

**Evidence that several claims rest on**, which deserves extra scrutiny:

- `gate/audit.jsonl` supports claims G3, G4 and G9.
- `tools/check_single_use.py` and `js5/gate.py` were both written by Claude Code, so they may share
  assumptions about the file formats.
