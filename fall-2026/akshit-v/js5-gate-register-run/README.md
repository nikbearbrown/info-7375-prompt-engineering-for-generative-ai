# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

> Drafted by Claude Code from the record (2026-12-13). The decisions, reasons and judgments quoted from me are mine; the sign-off's signature is mine.

My agent produces a shortlist for a fictional persona, Jack Spencer, who needs visa sponsorship. **A shortlist is a proposal.** This layer adds:
- **APPROVAL.md**: a human approval gate. The yes is bound to a fingerprint of the exact shortlist, with an expiry and a scope, and the gate can say no, not yet, or "this needs someone else". All my decisions were written before the gate was built.
- **REGISTER.md**: who owns the agent, what data it holds and for how long, what it may never do, and whose data touches it.
- **One supervised run on 2026-12-13**: an evaluation set that tried to embarrass it, a controlled failure I predicted and then triggered, a claim-to-evidence graph, and the ten-document packet.

**Started from:** my own Job-Search Agents 1–4. The JS1 contract and persona; the JS2 loop and permission policy; the JS3 filter v1.2; the JS4 evidence checks, memory and plan. All carried into `agent5/`. I did not use the Reallocation Engine, and I did not use Madison: its repository link in the assignment reads "instructor to confirm", and the persona is fictional, so nothing here is written about me.

## Language and toolchain
- **Python 3.12.10**, standard library only. Nothing to install. Tests use `unittest`.
- **Claude Code CLI 2.1.316** (`claude -p`), model `claude-opus-5-5`. Fresh, tool-less sessions for the agent's readings of postings, and one fresh session as the audit reviewer.
- **Network:** read-only GETs to `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com` (`agent5/policy.py`).
- Windows 11; PowerShell or Git Bash, from this folder. **The gate's decision commands need an interactive terminal.**

## Exact commands

```bash
python -B -m unittest discover -s tests -t . -v          # 16 tests, no network, no Claude

python -B -m agent5.run                                  # one live run: writes out/proposals/<run id>.json
python -B -m agent5.gate review  out/proposals/<run id>.json
python -B -m agent5.gate approve out/proposals/<run id>.json --by "Akshit Verma"   # type the fingerprint's first 8 characters
python -B -m agent5.gate refuse  out/proposals/<run id>.json --by "Akshit Verma" --reason "..."
python -B -m agent5.gate check   out/proposals/<run id>.json                       # the predicate now, re-checking every URL

python -B scripts/run_eval.py results_run2.json          # the evaluation set (eval/cases.json); 14 Claude sessions
python -B experiments/controlled_failure.py before|trigger|after|restore out/proposals/<run id>.json
python -B scripts/claim_graph.py                         # claims/claims.json -> claims/GRAPH.md
python -B scripts/check_links.py                         # every packet link opened and checked -> packet/LINKS.md
```

## What ran (2026-12-13; commit times ET, gate decisions UTC)

| When | What | Result | Commit / record |
|---|---|---|---|
| 08:48 | **APPROVAL.md**, my decisions and reasons, committed alone, before the gate | | `81dc409` |
| 08:52 | gate, proposal, eligibility, run; tests (three bugs in my new rules caught before any run) | | `668d546` |
| 08:55 | **the evaluation set**, committed before it ran | 16 cases (10 real, 6 CONSTRUCTED); **a 17th was appended after run 1** (labeled in `eval/cases.json`), so run 2 is not wholly pre-committed (changed after the audit review, packet/09 finding 8) | `1c77abf` |
| 08:56 | **live run** `20261213T135509Z` | 558 evaluated, **99.3% skipped**, **4 shortlisted**, all 4 live (200) and pay-checked; 4 board requests, 4 liveness checks, 4 Claude sessions | `544e959` |
| 08:58 | evaluation run 1 | 13/16 as expected; found that `cannot_tell` was wrongly skipped (JS3's WV3), fixed | `ceddf40` |
| 08:59 | evaluation run 2 | 17 cases, **53% skipped**, 15/17 as expected, 16/16 components | `d2c5f01` |
| 14:02 UTC | **my approve** | fingerprint `7f111bc9…` | `9c7d1e7` |
| 09:04 | **my controlled-failure prediction**, before the trigger | | `b6b0039` |
| — | TRIGGERED → the gate said **no**; **my refuse** 14:09:15 UTC; restore; **my re-approve** 14:10:12 UTC → **cleared** | | `5745bc3` |
| 09:11 | **claim graph**: draft with an orphan, then the orphan removed | 12/12 supported | `97cb413`, `33ebf1c` |
| 09:13–09:31 | the packet; REGISTER.md | | `523032f`, `93b69aa` |
| 10:55 | **my audit prediction**, committed before the review | | `9b03bb2` |
| 11:00 | **audit review** by a fresh Claude session | 10 findings + 4 smaller | `15d04f4` |
| 11:28– | **my judgments and Gap Account**; fixes after the review, each marked in place | findings 1, 2, 3, 5, 7, 8, 9, 10 and the deletion date | `53a1c1b`, `739fdb6`, `80a6c2c`, `b0f4655` |

## Results (each traced in `claims/GRAPH.md`)
- The live run evaluated **558** postings (C1) and skipped **99.3%** (C2). **4** reached the shortlist (C3), all at Figma.
- Every shortlisted posting was **live (HTTP 200)** at the final gate check (C4), and its **pay was checked against the posting's own text** (C12).
- The approval on record is mine (C5). When the shortlist was changed after my yes, the gate answered **no** (C6), because it recomputed the fingerprint rather than trusting the stored one (C7). After my refusal and re-approval it cleared again (C8).
- The evaluation set skipped **53%** of what it evaluated (C9), **15 of 17** decisions matched my rules (C10), and **all 16** component checks passed (C11).
- **Removed as an orphan:** "using the agent saves me about two hours per search". No record measures time.

## Where each deliverable is

| The assignment asks for | File |
|---|---|
| APPROVAL.md, the gate code and tests | **APPROVAL.md**, `agent5/gate.py`, `agent5/proposal.py`, `agent5/eligibility.py`, `tests/test_gate.py` |
| the evaluation set and the skip rate | `eval/cases.json`, `out/eval/results_run1.json`, `results_run2.json`; the run's skip rate in `out/proposals/20261213T135509Z.json` |
| REGISTER.md | **REGISTER.md** |
| the controlled-failure record | **CONTROLLED_FAILURE.md**, `out/controlled_failure/record.jsonl`, `out/approvals/20261213T135509Z.jsonl` |
| the claim-to-evidence graph | **claims/GRAPH.md**, `claims/claims.json` |
| the ten-document packet | **packet/01-brief.md … 10-transfer-reflection.md**, links checked in `packet/LINKS.md` |
| the audit note and Gap Account | **packet/09-audit-note.md**, `review/` |
| the decision and transfer reflection | **packet/10-transfer-reflection.md** |
| sign-off | below |
| SOURCES, FRICTIONAL | **SOURCES.md**, **FRICTIONAL.md** (written by me) |

## Sign-off: Job-Search Agent 5

> Claude Code drafted the lists below at my request from the record. "Cleared by" is from the approval log. The signature is mine, and I sign only if the record supports it.

**Checked:**
- **A yes is bound to the exact shortlist:** one changed posting changes the fingerprint and the old yes stops counting; the stored fingerprint is never trusted (`Fingerprint::*`). Shown on the real proposal (`CONTROLLED_FAILURE.md`).
- **The predicate** refuses on expiry, on the wrong approver, on a dead posting or a failed claim, and says "not yet" when liveness can't be confirmed (`Predicate::*`).
- **Claude cannot record a decision:** a process without a terminal is refused (`Predicate::test_a_process_without_a_terminal_cannot_decide`).
- **The attention budget** shows the top 25 and holds the rest for a second review (`AttentionBudget::*`, on a CONSTRUCTED queue).
- **The skip, escalation and deferral rules** behave as APPROVAL.md says, **in the unit tests and the evaluation set only**: the real run of 2026-12-13 exercised only the scope and filter skips (`Rules::*`, `Decide::test_order_and_outcomes`; `out/eval/results_run2.json`: 15/17, 16/16) (changed after the audit review, packet/09 finding 1).
- **Every number in the report** is supported by a record (`scripts/claim_graph.py`, 12/12), and every packet link says what it claims (`scripts/check_links.py`).

**How:**
- **By hand:** every decision in APPROVAL.md and REGISTER.md, with my reasons; my approve, refuse and re-approve, typed in my own terminal; my controlled-failure prediction (chosen from Claude's three drafts); my review of the recovery; my judgment of the audit findings, the Gap Account, and the decision.
- **By a test I wrote before reading Claude's code:** none.
- **By recomputation:** the gate recomputes the fingerprint; the claim graph re-reads each record; the link checker opens each target.
- **With Claude's help:** all code, tests, the evaluation cases, the harnesses, the factual parts of REGISTER.md and the packet, and this draft.

**Cleared by:**

| Gate | Cleared by | When (UTC) | Record |
|---|---|---|---|
| APPROVAL.md decisions | me | 2026-12-13, committed 13:48 | `81dc409` |
| approval of proposal `20261213T135509Z` | **Akshit Verma**, typed in my terminal | 14:02:12 (approve), 14:09:15 (refuse, changed proposal), 14:10:12 (re-approve) | `out/approvals/20261213T135509Z.jsonl` |
| the audit review | a fresh Claude session (`claude -p`, no tools, packet only), 16:00 UTC; **each finding judged by me** | prediction `9b03bb2` before the review; judgments `53a1c1b` | `review/claude_review_20261213T160006Z.md`, packet/09 |

**Not checked:**
- **The live check on a kept Lever posting:** no Lever posting was kept on 2026-12-13, so the TA's "live check on kept Greenhouse and Lever postings" was met for Greenhouse only.
- **The location skip and the location "not yet" on real data:** every real skip that day was scope (411) or filter (143). The location rules ran only in the evaluation set and the unit tests, and the "location cannot be placed" case deferred for too little text, not through the location rule.
- **The attention budget on a real queue:** 4 postings were proposed against a budget of 25. The overflow path ran only on a CONSTRUCTED queue.
- **Sponsorship on a real shortlisted posting that states it:** none of the 4 does. Real statements were checked only in the evaluation set.
- **Names of people inside postings:** only email addresses were searched.
- **My own run of the test suite**, and a test written by me before reading the code.

**Known failure** (changed after the audit review, packet/09 finding 8):
- **A keyword-stuffed job gets through.** It was tested (evaluation set) and failed, as predicted: no rule of mine catches a sales job that uses every data-engineering word. It was listed under "Not checked" before the review; it was checked, and it fails.

**Numbers that look inconsistent but are not** (changed after the audit review, packet/09 finding 8):
- **14** Claude sessions = one evaluation run; **18** = the sponsorship readings of the three fooling cases across **both** runs (3 cases × 3 trials × 2 runs); **15** = the agent's own per-run cap (`agent5/run.py`), a different budget.

**Not claiming:**
- That these 4 postings are worth applying to. The gate says they are live, in the US, with pay checked and no claim failed; whether a job is worth my time is my judgment, not the gate's.
- That the evaluation set covers what could go wrong. It is 17 cases I could think of, and the keyword-stuffed job still gets through.
- That the gate stops a determined person. It stops a changed shortlist and a process without a terminal; it does not stop someone typing at my keyboard.
- That anything was learned across days, or that Claude's readings are right because they agreed with themselves.

**Signed or withheld:** Akshit Verma, 12/13/2026 (name, date)
