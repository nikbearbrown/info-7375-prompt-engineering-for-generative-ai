# Job-Search Agent 4: the plan, the evidence, and the memory

**Mayank Bhadrasen (mayank-b)** · INFO 7375 · Fall 2026 · Chapters 10–12 · 2026-11-30

## Executive summary

**What this is.** My JS2/JS3 agent now plans before it acts, checks what it claims, and remembers across days without fooling itself. It does this for Priya Nair, a fictional F-1 OPT job seeker who **needs sponsorship**.

1. **The plan was written, reviewed and approved before any run.**
   - `PLAN.md` v0.1 was committed at 04:25 ET (`4c430e24`) with no code.
   - Claude Opus 5.5 reviewed it as a first reviewer, read-only, at 09:25Z, and found 14 counterexamples.
   - Claude Code checked each one against the files, and I gave my verdicts (`review/VERIFY.md`).
   - **The counterexample that changed the plan is C1.** "We do sponsor visas!" appears in 635 of 635 Anthropic postings, and the next sentence hedges it. v0.1's quote-in-text check would have stored "sponsors" as a fact for someone who needs sponsorship. v0.2 checks the value with separate phrase rules.
   - I approved v0.2 at about 05:20 ET. S0 refuses to run if the four approved files change.
2. **The runs.**
   - **Day 1 was a REPLAY** of the real responses my JS3 run saved on 2026-11-25, SHA-checked against JS3's trace: 635 Anthropic, 141 HubSpot and 174 Notion postings, and the deliberate bad board as a 404 error.
   - **Day 2 was live**, on 2026-11-30: 632 / 140 / 173.
   - **Fresh is not true:** 5 Greenhouse postings that memory listed as live returned **404** on day 2, and Notion lost 1 (list recheck, not independent).
   - **"New" is new to memory, not newly posted.** The one new HubSpot posting was first published on 2026-07-02.
3. **The tool evidence matrix** (`EVIDENCE-MATRIX.md`).
   - **Generator:** Claude Haiku 5.5 made 60 real claim calls (30 postings × 2 days) on location, remote, sponsorship and pay.
   - **Checks:** each claim was checked by Python lookups against the posting's text and structured fields, never by Claude.
   - **Ran:** liveness, sponsorship phrase rules, pay amounts, location and remote fields, and the summary check.
   - **The planted error** (632 → 699 in a copy of the summary) **was caught.**
   - **The checks failed differently, but not never.** On day 1, all 4 pay "contradictions" and the 1 sponsorship "contradiction" were the *checker's* mistakes. The remote check found the source contradicting itself.
4. **Memory with a revision rule** (`STATE.md`).
   - **Versions:** v0 → v4, each kept, each pointing to its parent's SHA-256.
   - **Stale writes rejected:** two. One happened naturally on day 1; the other was triggered on purpose on day 2.
   - **Provenance:** every fact says where it came from: `board-list`, `board-list-REPLAYED`, `detail-get`, `list-recheck` or `claude-claim-checked`.
5. **Two watchers, one notes file** (`WORKERS.md`).
   - **Independence:** W-GH (Greenhouse) and W-AS (Ashby) run as separate processes. They are independent in input only: same code, same model, same rules. They are not two opinions.
   - **Premortem P1** (lost update) was predicted in the approved plan, then triggered. Without the version check, the sandbox memory kept Notion only and silently lost 776 Greenhouse postings. With it, the write was rejected, re-merged, and all 950 were kept.
   - **Injection:** a planted instruction-voice injection was ignored, and stored as a string in `data.quote`. A planted **employer-voice lie passed**, which is a limit I name in the sign-off.

**Started from:**
- my JS2 loop, policy and network code, and my JS3 filter (v0.2);
- the Reallocation Engine's liveness check (`scripts/ats/liveness-core.mjs`: active / expired / uncertain, 404 = expired), ported to the Greenhouse per-posting API;
- the Reallocation Engine's Priya profile (`needs_sponsorship: true`);
- the Chapter 10 `order()`, the Chapter 11 tool-result discipline and the Chapter 12 versioned `Memory`.

Details are in `SOURCES.md`.

## Language, toolchain, commands

- **Python 3, standard library only**, with no install. Run with Python 3.9.6 on macOS. The course validator rejects `.js`/`.ts`.
- `claude` (Claude Code 2.1.323) is used only by S6 (the claims), S10 (the narration), the plan review, and P2. Each call is `claude -p --model claude-haiku-5-5 --tools "" --no-session-persistence --strict-mcp-config`, and the response is saved verbatim with its UTC time.
- Network: GET only, to `boards-api.greenhouse.io` and `api.ashbyhq.com` (allow-list in `src/js4/policy.py`).

```bash
cd fall-2026/mayank-b/js4-plan-evidence-memory
python3 -I -m unittest discover -s tests                 # 60 offline tests (fixtures; no network, no Claude)
bash review/run-review-commands.sh                       # everything below that is offline, in one go

python3 -I js4.py plan-check                             # S1: order + runnable (probes claude; --no-probe offline)
python3 -I js4.py init-state                             # memory v0 + notes v0 (refuses if they exist)
python3 -I js4.py day --label day1-replay --mode replay  # what ran on day 1 (S0..S11, both watchers)
python3 -I js4.py day --label day2-live-p1 --mode live --hold W-AS   # what ran on day 2 (P1 triggered on purpose)
python3 -I js4.py verify-run --run <run-id>              # every PLAN §3 edge, checked on the run's files
python3 -I js4.py summary-check --run 2026-11-30T10-28-55Z-day2-live-p1 --summary runs/planted/summary-PLANTED-632-to-699.md  # exit 1
python3 -I js4.py memory-diff 2 4                        # the two-day diff
python3 -I scripts/recheck_v03.py                      # PLAN §10 v0.3: re-check the saved claims of both days offline
python3 -I scripts/p1_sandbox.py --sandbox <empty dir>   # P1 with and without the version check (replay data, no Claude)
python3 -I scripts/p2_injection.py --sandbox <empty dir> # P2 on PLANTED postings (2 real Claude calls)
```

## Where each part of the brief is

| Brief | File |
|---|---|
| Step 1: the plan, its review, the counterexample, approval, later changes | `PLAN.md` (§8 review, §9 approval, §10 changes), `review/` |
| 2.1: the tool evidence matrix and the checks' output | `EVIDENCE-MATRIX.md`; `runs/*/W-*/checks.jsonl`, `liveness.json`, `summary-check.json`; `runs/planted/` |
| 2.2: versions, the stale-write rejection, the two-day diff, fresh-is-not-true, sources | `STATE.md`; `state/versions/`, `state/rejections.jsonl`, `runs/diffs/` |
| 2.3: two workers, independence, the premortem and the triggered failure, injection | `WORKERS.md`; PLAN §7; `runs/*P1-SANDBOX`, `runs/*P2-INJECTION-PLANTED` |
| Step 3: the sign-off and driver's seat | `SIGNOFF.md` |
| My own reading of ten claims | `labels/hand-check-sheet.md` |
| SOURCES, FRICTIONAL | `SOURCES.md`, `FRICTIONAL.md` |

## Privacy and boundaries

- **Persona:** Priya Nair is fictional. There are no real résumés, contacts or transcripts here.
- **Network:** the agent sends only GETs to the two allow-listed hosts. It never applies, emails, messages or logs in.
- **Raw responses:** they are stored gzipped under `runs/`. Day 1 reads JS3's saved files read-only.
- **Keys:** none are in this folder. Claude runs through my Claude Code login.
