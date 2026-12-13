# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

**Lavanya R** · INFO 7375 · Fall 2026 · Chapters 13–15.

**What JS5 adds.** My agent (JS2 collects, JS3 filters and scores, JS4 plans, checks claims and remembers) ends with a shortlist. JS5 puts a human gate in front of that shortlist, writes down the rules about data and people, and runs the whole thing once under supervision:

1. **The gate:** [APPROVAL.md](APPROVAL.md) (my rules) and `agent/approval.py`: a yes is bound to a fingerprint of the exact shortlist, scope and a 24-hour expiry; the gate can say no, not yet, or "ask someone else".
2. **The register:** [REGISTER.md](REGISTER.md): data, owners, never-list, people and consent, a deferral case.
3. **The supervised run:** a live run on 2026-12-13, the evaluation set, a [controlled failure](CONTROLLED-FAILURE.md), the [claim-to-evidence graph](claims/graph.md), and the [ten-document packet](packet/).

**Persona:** Priya Nair (fictional, `persona/priya-nair.resume.json`). The agent never applies, emails, messages or logs in, and reads only the public job-board feeds on its allow-list.

**Started from:** my own JS4 folder (`../js4-plan-evidence-memory`, signed at `391432db`), copied unchanged in `130e959` (JS4's write-ups stay in JS4 and are linked from the packet). I did not use the Reallocation Engine or Madison.

**Read in this order:**
1. [APPROVAL.md](APPROVAL.md) and [REGISTER.md](REGISTER.md)
2. [out/eval/results.md](out/eval/results.md) (evaluation set) and [out/proposal/2026-12-13.check.json](out/proposal/2026-12-13.check.json) (today's gate decision)
3. [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md)
4. [claims/graph.md](claims/graph.md)
5. The [packet](packet/), starting with [packet/audit-note.md](packet/audit-note.md) and [packet/transfer-reflection.md](packet/transfer-reflection.md)
6. [SIGN-OFF.md](SIGN-OFF.md), [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md)

## Language and toolchain

| Tool | Version | Needed for |
|---|---|---|
| Python | 3.11.5, **standard library only** (no `pip install`) | everything |
| git | 2.50.1 | the JS4 run gate (clean tree), commit history the documents cite |
| Network | `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`: https GET only | the live day, liveness GETs, the controlled-failure recovery; everything else is offline |
| Claude Code CLI | 2.1.312, signed in with my NEU claude.ai login (`claude -p`) | only to re-run worker B and the claims step. Every reply is committed, so the checks re-run without it. |
| OS | macOS 26.5.2 | — |

## Commands (from a fresh clone)

```bash
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/lavanya-r/js5-gate-register-run
```

Run every command from this folder.

**1. Tests (offline).** The suite passes from this folder alone (JS4's one outside-folder read is now a fixture in `tests/data/`).
```bash
python3 -B -m unittest discover -s tests -t . -v
```

**2. The gate on today's proposal (offline).** Exit 0 approve, 3 refuse, 4 not yet, 5 ask someone else.
```bash
python3 -B -m agent.approval check --proposal out/proposal/2026-12-13.json
```

**3. Approve (only on a real terminal, only the owner).** Shows the shortlist and fingerprint and asks for its first 8 characters; the CLI refuses when stdin is not a terminal. **Limit (review finding 5):** this guards only the CLI. A script that calls `approval.make_approval(...)` directly, or writes a JSON file into `approvals/`, is not stopped, and the approver name is free text. I declined today's real shortlist, so no approval exists for it. **Added after the review:** I recorded one real approval at my terminal on a labelled demo proposal of 2 SEEDED postings (step 7b below), so fingerprint binding is now shown with a real approval as well as by the tests.
```bash
python3 -B -m agent.approval approve --proposal out/proposal/2026-12-13.json --approver "Lavanya R"
```

**4. The evaluation set (offline, no Claude).**
```bash
python3 -B -m agent.evalset --set eval/set.json
```

**5. The claim-to-evidence graph and the packet links (offline).** Both exit non-zero on an unsupported claim or a broken link.
```bash
python3 -B -m agent.claimgraph --claims claims/claims.json
```
```bash
python3 -B -m agent.linkcheck --dir packet
```

**6. Re-check today's claims from the committed files (offline).** Writes `out/recheck/` and `out/claims-wide/checked.*`.
```bash
python3 -B -m agent.checks --diff v2-to-v3 --no-gets
```
```bash
python3 -B demos/claims_wide.py --diff v2-to-v3 --check-only
```

**7. The controlled failure.** `trigger` is offline (SEEDED stale copy); `recover` makes one allow-listed GET to OpenAI's Ashby board and rewrites `out/controlled-failure/`.
```bash
python3 -B demos/controlled_failure.py trigger
```
```bash
python3 -B demos/controlled_failure.py recover
```

**7b. Fingerprint change with a real approval (SEEDED demo, offline).** `prepare` builds a demo proposal from seed-07 and seed-08 of `eval/set.json` (both labelled fit) in `out/fingerprint-demo/`. I approved it at my terminal (`out/fingerprint-demo/approvals/ecf924e1c513.json`, 2026-12-13T22:08:37Z, expires 24 h later). `change` checks the unchanged proposal against that approval, then changes one word in posting 2's description ("new graduates" → "experienced engineers") and checks again. After the approval expires, the first check says "not yet" (expired) instead of approve.
```bash
python3 -B demos/fingerprint_change.py prepare
```
```bash
python3 -B -m agent.approval approve --proposal out/fingerprint-demo/demo-proposal.json --approver "Lavanya R" --dir out/fingerprint-demo/approvals
```
```bash
python3 -B demos/fingerprint_change.py change
```

**8. The live day from zero (network + Claude).** As run on 2026-12-13; needs a clean tree (the JS4 gate), and rewrites `runs/`, `memory/` and `out/`.
```bash
python3 -B -m agent.js4 day --live
```
```bash
python3 -B -m agent.workers A --diff v2-to-v3
```
```bash
python3 -B -m agent.workers B --diff v2-to-v3
```
```bash
python3 -B -m agent.claims --diff v2-to-v3
```
```bash
python3 -B -m agent.checks --diff v2-to-v3
```
```bash
python3 -B -m agent.propose --run runs/2026-12-13T202124Z-live --boards-config config/boards.json --out out/proposal/2026-12-13.json
```

## What ran (2026-12-13; past tense only for what is recorded)

| What | Result | Record |
|---|---|---|
| My first attempt at the worker/claims/checks steps | all four failed ("No module named …") because of a quoting bug in Claude's shell loop; nothing ran; re-run correctly a minute later | `logs/js5-01-live-day-2026-12-13.log` lines 11–20 |
| Live day, 6 boards | all ok; 259 new postings since 2026-12-06 | `logs/js5-01-live-day-2026-12-13.log`, `runs/2026-12-13T202124Z-live/` |
| Worker A (rules) | kept 4 of 259 (skipped 98%) | same log |
| Worker B (Claude, 14 judged) | yes to 1 | same log, `out/judge/` |
| Independent checks | withdrew 2 of the agent's own summary counts (OpenAI 75 vs 76; Databricks 44 vs 46) | `out/summary-checked.md` |
| Today's proposal | 1 posting (OpenAI, Software Engineer, Workplace Systems). Gate before the review: **ask someone else** (no sponsorship wording, `.check-before-review.json`); after the review fixes: **no**, the location is outside Boston and not remote within the US (`.check.json`). I declined the shortlist by hand (CONTROLLED-FAILURE.md §4). | `out/proposal/2026-12-13.json` |
| Evaluation set (10, all SEEDED) | filter alone skipped 30%; with the gate 50%; one false keep: the closed posting. **Honest limits (review finding 3):** the "with gate" layer was added to the runner after the filter-only 30% was seen (commit `581b8d7`), and Claude wrote the seeded texts from the same wording that became the gate's phrase list, so the set could not embarrass the gate's sponsorship rules | `out/eval/results.md` |
| Controlled failure (SEEDED trigger) | the agent read a stale copy as live and approvable; my hand check of the live page caught it; recovery restored today's fingerprint | `CONTROLLED-FAILURE.md`, `out/controlled-failure/` |
| "hybrid" claim check (JS4 gap) | Ashby's `workplaceType` is now read; Claude's "remote: not stated" on the shortlisted posting is withdrawn (it is Hybrid) | `out/recheck/summary-checked.md` |
| Claims widened (JS4 gap) | Claude's claims on all 4 worker-A-kept postings, not just the shortlisted one: 16 claims, 14 checked, 1 withdrawn (OpenAI "remote: not stated"; Ashby says Hybrid), 1 unchecked (4 Claude calls; 22 of 40 used). Before the review fix to C4 it read 13/2/1: Claude's correct "does not offer" on a citizenship-only Databricks posting had been wrongly withdrawn | `out/claims-wide/checked.md`, `logs/js5-03-claims-wide.log` |
| Fingerprint change, real approval (SEEDED demo) | I approved the 2-posting demo proposal at my terminal (fingerprint `ecf924e1…`). Unchanged: **approve** (exit 0). After one word in posting 2's description changed: **not yet** (exit 4), "shortlist changed since approval: #1 seeded://eval/seed-08 (description)". This matches my APPROVAL.md §3 prediction | `out/fingerprint-demo/check-unchanged.json`, `out/fingerprint-demo/check-changed.json` |
| Fixes after the review | location rule, citizenship wording, negated "will sponsor", per-posting refusal, "not yet" for expired/changed approvals, C4 citizenship quotes (findings 2, 4, 9) | commit `adf49d9`, [packet/audit-note.md](packet/audit-note.md) |
| Tests | 311 pass, offline | `python3 -B -m unittest discover -s tests -t .` |

**Labels.** Every seeded posting and the controlled-failure trigger are marked SEEDED in their files. Every Claude reply committed under `out/` is one actually returned through `claude -p`, with its date in the file: the JS5 replies are dated 2026-12-13; `out/judge/` also still holds 11 JS4 replies from 2026-12-06, and `out/claims/greenhouse__databricks__8910846002.json` and `out/injection/reply.json` are JS4's (2026-12-06). *(Corrected after review finding 7; the earlier README said all were from 2026-12-13.)*
