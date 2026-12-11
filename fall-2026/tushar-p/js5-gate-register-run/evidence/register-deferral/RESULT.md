> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# REGISTER.md deferral case: Stripe 7981587 through the gate

**Label: POST-FREEZE EXTRA CASE, synthetic-test mode.** It is not part of the frozen manifest (`256b8755`), the 24-case rate, or any earlier result. Claude Code ran it at Tushar's request on 2026-12-09 at 19:54:59Z, offline. No code was changed. The build hash was `e1b5834dd1ce5d5216bb934d9290709cf3e26d3ddfc2fd9fe5f4336f4fc46ed9` (62 files) both before and after the run.

**Command** (from `js5-gate-register-run/`):

```bash
.venv/bin/python -m agent.gate propose --mode synthetic-test --proposal-id js5-register-deferral-7981587 --revision 1 --postings greenhouse/stripe/7981587
```

**Files**

| File | What | sha256 |
|---|---|---|
| [propose-run.txt](propose-run.txt) | Console output, the build hash before and after, and exit code 3 | `36392f63…5352` |
| [js5-register-deferral-7981587-r1.json](js5-register-deferral-7981587-r1.json) | The packet, copied unchanged from `out/synthetic-test/packets/`. It contains no home path | `80e34606…c1c0` |

**Input.** The saved day-2 Stripe text, observed 2026-12-04T17:51:13.541801Z, from the raw file with sha256 `f724adeb…`.

## Result

- Packet fingerprint: `66ac55d61f3c84f6dad78bb9e49be2ea1723cbc5d4f7e2a78d95154c887acf91`.
- **Machine decision: refuse** (primary `eligibility_fail`). Every reason:
  - [refuse] `eligibility_fail`: G1 fail. The title "Technical Customer Support Associate - Product Support Operations (CDMX)" names no target role.
  - [refuse] `eligibility_fail`: G3 fail. Every listed location is outside the US (`MX- Mexico City`). The office field `Mexico Locations` agrees.
  - [escalate] `sponsorship_ambiguous`: "work-authorization wording that does not settle employer sponsorship".
- **Sponsorship check:** `ambiguous`, offset 3526. Exact quote: "Applicants are personally responsible for obtaining and maintaining the right to work in Mexico." G5 passed, and the comparison shows agreement. This matches the frozen label `ambiguous` in `labels/sponsorship-labels.csv`.
- **Nothing was written.** `out/synthetic-test/approved/shortlist-js5-register-deferral-7981587-r1.json` does not exist. Because the machine decision is not allow, the gate would not show an approval prompt for this packet (`agent/gate/prompt.py`).

## What this shows and does not show

- **Shows:** the gate reads the REGISTER.md sentence and records the stop-and-ask reason, `sponsorship_ambiguous` (escalate), with the exact quote and offset.
- **Does not show:** an isolated escalation. Two eligibility failures also apply, and under refuse > escalate > defer the displayed decision is refuse. As REGISTER.md and APPROVAL.md §5 require, the case counts as **blocked upstream**, not as an isolated test of the escalation. No fixture was built to isolate it.
