# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

**Om Raut** · INFO 7375, Fall 2026 · Job-Search Agent 4 (Chapters 10–12) ·
GitHub folder: `fall-2026/om-r/js4-plan-evidence-memory/`

This agent runs on postings collected by Job-Search Agent 2's loop, which it
imports unchanged. The candidate is Priya Nair from JS1's `resume.json`, a
fictional persona. It adds four things:

- **A plan written and self-reviewed before any code** (PLAN.md). The review
  found that the draft's "still live" check could essentially never fail.
  The fix is what found 88 real stale postings.
- **A Tool Evidence Matrix** (EVIDENCE.md): five claims the agent makes, the
  check that supports each, the failure it catches, and why the check is
  independent of the claim's producer. It was run on real postings, with a
  planted pay error and a real Claude work-authorization run.
- **Versioned memory** (MEMORY.md): stale writes are rejected under a lock.
  There are two live collections and the real diff between memory versions,
  plus a real "fresh is not true" case.
- **Two workers writing one notes file** (PREMORTEM.md,
  NOTES-INDEPENDENCE.md). The predicted failure was committed first, then
  triggered with 160 real processes. There is also a prompt-injection test,
  and a hand-judged comparison against the model worker.

## Starting point

- **JS1** (`$JS1_ROOT`, default `~/Desktop/js1-contract-and-watch`): the
  persona only. `resume.json` is read in place, not copied.
- **JS2** (`$JS2_ROOT`, default `~/Desktop/js2-loop-tools-diff`): these are
  **reused unchanged**, imported from JS2's own folder:
  - `agent.loop`, for collection (`js4/collect.py`). JS4 sets only `root=` to
    this project, so JS2's WritePolicy confines writes to this project's
    `evidence/`, `state/` and `logs/`;
  - `agent.permissions` (`js4/permissions.py` subclasses its WritePolicy to
    allow the two versioned stores, and adds `api.anthropic.com` to the
    allow-list);
  - `agent.boards`;
  - JS2's `tests/fakes.py`, which is loaded by path and used only in tests.
- **JS3** (`$JS3_ROOT`, default `~/Desktop/js3-filter-tool-score`): these are
  **read, none modified**:
  - `js3.filter_v110`, the FILTER.md v1.1.0 filter. Its `VERSION` string is
    `"1.1.0-candidate"`, which JS3 kept deliberately (JS3 EXPERIMENT.md
    section 8);
  - `js3.filter` (its `field_text`), `js3.rule4`, `js3.grounding` and
    `js3.postings`;
  - `js3.shortlist`, the Claude judge (`judge`, `build_user_message`,
    `get_client`; `claude-opus-5-5`, `shortlist-v1`);
  - `js3.reject_audit` (its `render_text`, for the hand worksheet).
  - JS3's committed run `20261121T132140Z` and its shortlist outputs are
    read in place from JS3's folder.
- **The one exception is `js4/boundary.py`.** It is new JS4 code, not a JS3
  change. It is a sanitizer at JS4's own input boundary, defending against
  a forged-`</posting>` weakness in JS3's `shortlist.py` that was found
  during this build (`logs/25`). JS3's own code is untouched.
- **Proof the siblings are untouched:** `tools/sibling_fingerprint.py`
  hashes all three. `logs/32` (end) is byte-identical to `logs/02` (start),
  and so was a re-run after the fresh-clone check below.

## Language and toolchain

- **Python 3.11** (tested on 3.11.15).
- **Standard library everywhere except one lazy import.** I checked this by
  parsing every import in `js4/`, `tests/` and `tools/` with `ast` and
  comparing against `sys.stdlib_module_names`.
  - Standard-library modules used: `argparse`, `collections`, `copy`,
    `datetime`, `fcntl`, `hashlib`, `importlib`, `io`, `json`, `os`,
    `pathlib`, `re`, `subprocess`, `sys`, `tempfile`, `threading`, `time`,
    `unittest`, `urllib`.
  - Other imports:
    - the project's own packages (`js4`, `tests`);
    - `agent`, which is JS2's package, imported in `js4/permissions.py`
      and loaded through `js4/deps.py`;
    - JS3's `js3` modules, loaded through `js4/deps.py` with `importlib`;
    - `anthropic`.
- **Third-party: `anthropic==0.39.0`, needed only for the [key] steps.** It
  is imported inside `js4/authz_judge.py` after the key check, and inside
  JS3's `shortlist.get_client()`, and nowhere else. So every [offline] and
  [live] step runs without it installed. There is no `requirements.txt`;
  install it with `pip install anthropic==0.39.0` before a [key] step.
- **`fcntl` makes the stores POSIX-only.** The versioned stores lock with
  `fcntl.flock`, so they run on macOS and Linux, not Windows. Tested on
  macOS.
- **Hosts:** `boards-api.greenhouse.io` and `api.lever.co` (collection,
  through JS2's loop and the 3-request confirmation tool), and
  `api.anthropic.com` (the [key] steps only). `js4/permissions.py` enforces
  this.
- **Bytecode:** the code sets `sys.dont_write_bytecode`, so no `.pyc`
  files are written into the sibling folders.

## The evidence-commit exception

The raw board responses for JS4's two live runs, `20261130T091131Z` and
`20261130T121146Z`, are committed in `evidence/` (12 files, about 30 MB).
This follows JS3's precedent (FRICTIONAL.md entry 5): checks 1–5 re-read the
posting text from these files, and the boards drift, so a later fetch
cannot reproduce them. The exceptions are listed by name in `.gitignore`.
Also committed:
- the two versioned stores, `state/memory.json` and `state/notes.json`;
- every version snapshot (`logs/memory_history/`, `logs/notes_history/`);
- the store event log (`logs/store_events.jsonl`).

## Exact commands to reproduce everything, in order

These are the commands behind this submission, in the order they were first
run. The order follows the numbered `logs/` files and the git history.

Tags:
- **[offline]**: no network.
- **[live]**: fetches the real boards.
- **[key]**: calls the Claude API. It needs `ANTHROPIC_API_KEY` and is
  billed.

> **Run these in a fresh clone, not in this folder.** Several steps
> regenerate the versioned stores from empty, or rewrite committed outputs,
> and step 21 overwrites Worker B's real results. In a clone, `git status`
> then shows what changed.
>
> **Verification.** Every [offline] and [live] command below was run end to
> end, in this order, in a fresh `git clone` of this repository on
> 2026-11-30 (UTC). Each worked as written. The script that ran them
> compared every regenerated log against the committed one.
>
> **The [key] commands were not re-run in that check.** They are the
> commands Om ran in Om's own terminal (logs 39, 40, 41). In the clone,
> without a key:
> - `authz_judge` and `injection_test.py --judge` stop with
>   `MissingAPIKey` and make no call.
> - `notes worker --who B` makes no call, but it does write
>   `blocked_on_key` into Worker B's slots.
>
> **Fresh-clone differences, all expected:**
> - **Steps 4 and 15 are new live runs.** They write new
>   `logs/run_<stamp>.json` files and new `evidence/`, with counts that
>   drift from the committed runs: the clone's baseline fetched 244 / 765 /
>   298 postings, against 244 / 770 / 301. Every later step names the
>   committed run files explicitly.
> - **Logs 06, 07, 11, 14, 25, 34, 36 and 38 came out byte-identical.** So
>   did the BLANK worksheet and both sibling fingerprints.
> - **Logs 20 and 30, and memory v1, v2 and v3, differ only in their
>   `written_at` timestamps.** The checks and filter JSON differ only in the
>   absolute `source_run` path.
> - **Steps 12 and 14 are races, so their exact outcomes vary.** In the
>   clone, the naive store lost silently in 40 of 40 trials. The committed
>   run had 36 silent losses, 2 loud losses and 2 with no loss. The real
>   store kept both workers' notes in 40 of 40, both times. In step 14
>   Worker A wrote first and Worker B was rejected and re-applied; the
>   committed run had the opposite order.

Set up once:

```
git clone js4-history.bundle js4 && cd js4     # or a clone of this repository
# The siblings must exist at ~/Desktop/<name>, or set JS1_ROOT / JS2_ROOT / JS3_ROOT.
```

**1. The plan, before any code, and its self-review.** [offline]
```
git ls-tree -r --name-only 0b3dcf6          # draft: PLAN.md only
git ls-tree -r --name-only 5098b65          # self-review revision: still PLAN.md only, no .py
git diff 0b3dcf6 5098b65 -- PLAN.md         # the revision (section 10: R1, R2, R3)
```

**2. Full test suite.** [offline] 82 tests (`logs/37`).
```
python3 -m unittest discover -s tests -t .
```

**3. Sibling fingerprint, start.** [offline] → `logs/02`
```
python3 tools/sibling_fingerprint.py
```

**4. Live collection, run 1.** [live] → `logs/03`, `logs/run_20261130T091131Z.json`
```
python3 -m js4.collect --approve-new-boards
```

**5. Checks 1–5: failing first, then against 3 wrong implementations.** [offline] → `logs/04`, `logs/06`
```
mv js4/checks.py js4/checks.py.off; python3 -m unittest tests.test_checks; mv js4/checks.py.off js4/checks.py
python3 tools/run_vs_wrong_stubs.py
```

**6. The evidence matrix on the committed run 1.** [offline] → `logs/07`
(checks 3/4/5 on 1,315 postings, JS3's real Claude claims, and the planted
pay error)
```
python3 tools/evidence_matrix_run.py
```

**7. The 29 naive-`sponsor` contexts.** [offline] → `logs/11` (an inline
script, reproduced exactly)
```
python3 - <<'EOF'
import sys,json,re; sys.dont_write_bytecode=True
from js4 import postings, checks
print("All 29 run-1 postings where bare 'sponsor' matched but no narrow work-authorization pattern did.")
print("First 'sponsor' match per posting, 45 chars before / 30 after (read by Claude Code, 2026-11-30):")
d=json.load(open("logs/evidence_matrix_20261130T091131Z.json"))
ids={tuple(x) for x in d["check4"]["locate"]["naive_only_ids"]}
_,ps,_,_=postings.load_run("logs/run_20261130T091131Z.json",".")
for p in ps:
    if (p["board"],p["id"]) in ids:
        for _,t in checks.segments(p):
            m=re.search(r"\bsponsor\w*",t,re.I)
            if m: print(p["board"],p["id"],"|",t[max(0,m.start()-45):m.end()+30].replace("\n"," ")); break
EOF
```

**8. The versioned store: failing first, then against 2 wrong stores.** [offline] → `logs/12`, `logs/14`
```
mv js4/store.py js4/store.py.off; python3 -m unittest tests.test_store; mv js4/store.py.off js4/store.py
python3 tools/store_vs_wrong_stubs.py
```

**9. Memory v1 (JS3's 2026-11-21 collection) → v2 (run 1), from an empty
store, and the diff.** [offline] → `logs/18`, `logs/19`, `logs/20` (88
live → gone)
```
rm -f state/memory.json logs/memory_history/v*.json      # clone only: start from an empty store
python3 -m js4.pipeline --import-js3
python3 -m js4.pipeline logs/run_20261130T091131Z.json
python3 tools/memory_diff.py 1 2
```

**10. Confirm 2 "gone" ids and 1 live control at the single-job endpoint.** [live] 3 requests → `logs/21` (404, 404, 200)
```
python3 tools/confirm_gone.py gitlab:8638232002 gitlab:8621733002 gitlab:8704363002
```

**11. The premortem was committed before any notes or trigger code.** [offline]
```
for f in PREMORTEM.md js4/notes.py tools/notes_race.py; do echo "$f: $(git log --diff-filter=A --format='%h %cI' -- $f | tail -1)"; done
```

**12. Trigger the predicted failure: 160 real processes.** [offline] → `logs/24`, `logs/notes_race/`
```
python3 tools/notes_race.py --trials 20
```

**13. The prompt-injection test, offline parts.** [offline] → `logs/25`
```
python3 tools/injection_test.py
```

**14. Two workers as two processes on a real `state/notes.json`.** [offline] → `logs/26`
```
rm -f state/notes.json logs/notes_history/v*.json        # clone only: notes did not exist yet at this point
B=$(mktemp -d)
python3 -B -m js4.notes worker --who A --run logs/run_20261130T091131Z.json --sync start --barrier $B > $B/A.out 2>&1 &
python3 -B -m js4.notes worker --who B --run logs/run_20261130T091131Z.json --sync start --barrier $B > $B/B.out 2>&1 &
while [ ! -e $B/ready_A ] || [ ! -e $B/ready_B ]; do sleep 0.01; done; touch $B/go; wait
cat $B/A.out $B/B.out; tail -3 logs/store_events.jsonl
```

**15. Live collection, run 2** (3 hours after run 1). [live] → `logs/28`, `logs/run_20261130T121146Z.json`
```
python3 -m js4.collect
```

**16. Memory v3 from the committed run 2, and the diff.** [offline] → `logs/29`, `logs/30`
```
python3 -m js4.pipeline logs/run_20261130T121146Z.json
python3 tools/memory_diff.py 2 3
```

**17. Sibling fingerprint, end.** [offline] → `logs/32` (compare it with `logs/02`)
```
python3 tools/sibling_fingerprint.py
```

**18. The forged-delimiter defense: failing first, 2 wrong sanitizers, and
the INJ-5 demo.** [offline] → `logs/33`, `logs/34`, `logs/36`
```
mv js4/boundary.py js4/boundary.py.off; python3 -m unittest tests.test_boundary; mv js4/boundary.py.off js4/boundary.py
python3 tools/boundary_vs_wrong_stubs.py
python3 tools/boundary_demo.py
```

**19. The BLANK hand worksheet for Worker B's 7 postings.** [offline] → `logs/38`, `logs/worker_b_hand_worksheet_BLANK.md`
```
python3 tools/hand_worksheet.py
```

**20. The hand verdicts were committed before Worker B ran.** [offline]
```
git log -1 --format='%h %cI' ea98622; git log -1 --format='%h %cI' cf6399a   # 16:33:52Z, 16:35:44Z
git ls-tree -r --name-only cf6399a logs/shortlist | wc -l                     # 0: no Worker B output yet
grep -o '"at": "2026-11-30T16:40:[0-9]*' state/notes.json | sort -u | sed -n '1p;$p'   # Worker B's call times (committed file)
```
Run the last line before step 21 in a clone; step 21 overwrites these
entries.

**21. The three [key] runs** (14 + 7 + 5 = 26 calls), run by Om with Om's own key. [key]
```
python3 -m js4.authz_judge logs/run_20261130T091131Z.json 2>&1 | tee logs/39_authz_judge_key.txt
python3 -m js4.notes worker --who B --run logs/run_20261130T091131Z.json 2>&1 | tee logs/40_worker_b_key.txt
python3 tools/injection_test.py --judge 2>&1 | tee logs/41_injection_judge_key.txt
```
Never run these in this folder. With a key, they re-bill and overwrite the
committed results. Without a key, the Worker B line overwrites the real
verdicts with `blocked_on_key`. The real outputs and every request and
response are committed: `logs/authz/`, `logs/shortlist/transcripts/` and
`logs/injection_judge_transcripts/`.

## What actually ran vs. what's constructed

Everything above actually ran on 2026-11-30 (UTC). The [offline] and [live]
steps ran again end to end in a fresh clone the same day. The real output is
in `logs/`.

**Real data:**
- Two live collections from gitlab, stripe and palantir: `20261130T091131Z`
  (244 / 770 / 301 postings) and `20261130T121146Z` (243 / 772 / 301).
- JS3's real 2026-11-21 collection (1,332 postings), read in place.
- 3 real single-job endpoint requests (`logs/21`).

**Real Claude output** (`claude-opus-5-5`, 26 calls, run by Om):
- 14 work-authorization judgments (`logs/39`, `logs/authz/`);
- 7 Worker B shortlist judgments (`logs/40`, `logs/shortlist/`);
- 5 injection judgments (`logs/41`, `logs/injection_judge_transcripts/`).
- JS3's real shortlist claims are also read in place.

**Real human input:** Om's 7 hand verdicts and reasons
(`logs/worker_b_hand_worksheet_judged.md`).

**Constructed or seeded, and labeled so wherever it appears:**
- **Deliberately wrong implementations,** each used only to show that a
  test can fail:
  - 3 wrong checks (`js4/wrong_stub_checks.py`, `logs/06`);
  - 2 wrong stores, no-lock and last-writer-wins (`js4/wrong_stub_store.py`,
    `logs/14`). The no-lock store is also the "naive" configuration in the
    160-process trigger;
  - 2 wrong sanitizers, a no-op and a naive raw-string replace, defined in
    `tools/boundary_vs_wrong_stubs.py` (`logs/34`).
- **The 5 injection postings INJ-1 to INJ-5** (`js4/injection_fixtures.py`).
  They are not board data. No real posting in either run contains a
  delimiter pattern or an injected instruction (`logs/25` part 4).
- **The planted pay error:** a hand-written summary of real posting gitlab
  `8532272002`, saying `$99,000` where the posting says `$59,000`. It is not
  model output (`logs/07`).
- **The race in `tests/test_store.py` is constructed and in-process.** It
  makes the window between read and replace deterministic. The **real**
  race is separate:
  - 160 OS processes in `tools/notes_race.py` (`logs/24`);
  - the one two-process run on the real `state/notes.json` (`logs/26`).
- **A constructed fake Anthropic client** (`tests/fake_anthropic.py`) is
  used only in offline tests.
- **Not done, deliberately:** sending the unsanitized INJ-5 prompt to the
  real API (FRICTIONAL.md entry 11).

## Files in this submission

| Path | What it is |
|---|---|
| `PLAN.md` | The plan, written and self-reviewed before any code (`0b3dcf6`, `5098b65`); the budget table, tested against the code |
| `EVIDENCE.md` | The Tool Evidence Matrix (5 claims), the real runs, the Worker B input boundary, the real [key] results |
| `MEMORY.md` | The versioned store, stale-write rejection, the two diffs, and the real "fresh is not true" case |
| `PREMORTEM.md` | The prediction, committed alone before any notes code (`92553dc`), with its outcome appended |
| `NOTES-INDEPENDENCE.md` | The two workers, why they are not independent, the triggered failure, prompt injection, and the hand-vs-Worker-B comparison |
| `FRICTIONAL.md` | What broke, and every decision made with or without Om (entries 1–11) |
| `STATUS.md` | The build log: what was done, with commits and evidence, and the [key] steps |
| `js4/` | `collect.py` (JS2's loop, unchanged), `checks.py`, `postings.py`, `authz_judge.py`, `store.py`, `memory.py`, `edges.py`, `pipeline.py`, `notes.py`, `boundary.py`, `permissions.py`, `budgets.py`, `deps.py`, `injection_fixtures.py` (CONSTRUCTED), and the wrong stubs |
| `tests/` | 82 `unittest` tests, including a constructed fake Anthropic client |
| `tools/` | Wrong-stub harnesses, the evidence-matrix run, memory diff, single-job confirmation, the 160-process race, the injection test, the boundary demo, the hand worksheet, the sibling fingerprint |
| `evidence/` | Raw board responses for the two JS4 live runs only (the exception above) |
| `state/` | The two versioned stores: `memory.json` (v3) and `notes.json` (v3) |
| `logs/` | Every test and run output in order (`00`–`41`). Also: run reports, filter, check and judgment files, version histories, `notes_race/`, the hand worksheets (BLANK and judged), the [key] transcripts, and `first_pass_no_snapshots/` (FRICTIONAL.md entry 4) |
| `SIGNOFF.md` | Om's sign-off (also reproduced below). Its scaffold, `SIGNOFF-DRAFT.md`, is kept locally and uncommitted, as in JS1 |
| `SOURCES.md` | What I used, what I wrote and decided, what Claude contributed, and the AI use disclosure (Claude Code and a claude.ai chat) |
| `js4-history.bundle` | The build's full git history (every commit hash cited in these files), for `git clone js4-history.bundle js4` |

# Sign-off — Job-Search Agent 4

## Checked

- Whether the checks could actually fail. The first version of the plan
  compared postings that had just been fetched twice. That gave the
  "still live" check little chance of finding anything. The revised
  check compared remembered postings with a later fetch. The
  before-and-after logs show the evidence tests caught three
  deliberately wrong implementations. The full suite recorded 82 passing
  tests. (PLAN.md §10, logs 04-07 and 37)
- Whether a wrong number and a misleading word got caught. For the pay
  test, a constructed summary gave $99,000-$84,000 for a posting that
  said $59,000-$84,000. The check flagged $99,000 and supported the
  correct range. The 318 copied ranges were controls. In the
  work-authorization run I ran, all 14 calls completed. The judge
  returned four hard requirements, five false friends, and five unclear
  cases. "Visa" the card network was one of the false friends.
  (EVIDENCE.md, logs 07 and 39)
- Whether a stale write could wipe out a note. The two-process exercise
  recorded 36 silent losses and two loud failures in 40 trials with the
  naive store. The versioned store caught 40 of 40 conflicts, with a
  logged rejection and a re-applied write each time. The regular Worker
  A/B run also recorded a rejected write that was re-applied. (PREMORTEM.md,
  NOTES-INDEPENDENCE.md §3, logs 24 and 26)
- Whether a remembered posting was still live. The Nov. 30 run marked 88
  postings from the Nov. 21 collection as gone: 20 GitLab, 60 Stripe, and
  eight Palantir. Two were confirmed at the single-job endpoint. The run
  three hours later marked one gone, two added, and 1,314 refreshed.
  (MEMORY.md §§4-5, logs 20-21 and 28-30)
- What the posting boundary did on a live call. I ran the five defended
  cases. The inserted text stayed data in all five, and the recorded
  INJ-5 request matched what the boundary code built. (NOTES-INDEPENDENCE.md
  §4, log 41)
- Where my worksheet and Worker B agreed. The worksheet entries were
  committed at 16:33:52Z and 16:35:44Z, before the Worker B calls began
  at 16:40:05Z. The two sets of verdicts agreed on 6 of 7, and both
  pointed to Stripe's two-year minimum on H07. The write-up lists H02 as
  known prior exposure and H04, H06, and H07 as uncertain for the earlier
  JS3 model verdicts. The count was 3 of 3 on postings with no earlier
  JS3 verdict. I used a template from my own earlier JS3 work for the
  worksheet's structure, not its content -- every verdict and reason is
  my own judgment. The 3 of 3 with no prior Claude verdict to see is the
  closest thing to a clean comparison in this set. (NOTES-INDEPENDENCE.md
  §5, commits ea98622, cf6399a, 0be4def, and d3d78e9)
- What changed outside JS4. The before-and-after records for the sibling
  agents were byte-identical. The budget test also checked that PLAN.md
  and the code both used 14 after the budget change. (logs 02 and 32,
  tests/test_budgets.py, ff7fb8c)

## How

I specified the five evidence claims, the planted pay error, the race
exercise, the stale-posting case, and the requirement to commit the
premortem before building the trigger. I also specified the INJ-5
boundary test, the strict location standard, the budget change, and what
went into the blank worksheet. Claude Code wrote the tests and harnesses
and chose the deliberately wrong implementations. For those results, I'm
relying on the logs and committed outputs.

I personally ran the three live commands in logs 39-41. Claude Code ran
both collections, the endpoint confirmations, the 160-process exercise,
and the offline tests. I used the JS3 labeling rule and worksheet
template for structure, wrote all seven verdicts and reasons myself with
no AI drafting, and recorded them before the Worker B calls. I disclosed
what I knew about earlier exposure to JS3's prior verdicts.

## Not checked

- I left the undefended prompt out of the live run. There was one try
  per case on the five constructed, defended requests.
- I didn't confirm all 88 removals individually. Two were checked at the
  single-job endpoint, and the one removal from the second run was left
  unconfirmed.
- I didn't test whether the pay check could spot a parser error shared
  by both sides. The same parser reads the summary and the posting.
- I didn't test a separate evidence category for ATS location metadata.
  The strict text check found the ATS location in 0 of 244 GitLab
  postings, so I expected an insufficient result for claims based on
  that field.
- I didn't have independent labels for the 14 work-authorization calls.
  The prompt already included an example of one of the false friends,
  and two of the extracts were whole sections.
- I didn't repeat the comparison with another persona, another set of
  boards, or more collection windows.

## Not claiming

The 6/7 is the agreement on these seven postings. Worker B only saw jobs
that Worker A passed, and my worksheet used a template for structure
only, with the content entirely my own. I can't use that number as
independent human validation or as an accuracy estimate for the whole
collection.

The 0/5 result is for the defended requests we actually sent. The
stale-write result is for the races we actually ran. And the 88 removals
show how a remembered live status can go stale between collections. A
fresh check can still miss things.

Signed or withheld: Om Raut, 2026-11-30

## Driver's seat

| Task | Where I had help | What I did | Why I kept that decision | Evidence |
|---|---|---|---|---|
| Overnight spec | Claude Code built Steps 1-5 and logged its decisions. | I wrote the steps, constraints, and five deliverables. | I wanted the scope and stopping points written down before anything ran unattended. | FRICTIONAL.md, STATUS.md, logs 02 and 32 |
| Plan and self-review | Claude Code drafted and reviewed the plan, then fixed three issues before implementation. | I required the plan and self-review before code. | The first live check shows why I wanted that review. It could pass without telling me whether an old posting was still live. | 0b3dcf6, 5098b65, PLAN.md §10 |
| Tool Evidence Matrix | Claude Code implemented the checks, wrote the wrong stubs, and ran the tests. | I specified the five claims and asked for a planted pay error. | I wanted to see what happened when the summary was actually wrong. | c7afb09, bee0865, logs 04-07 and 11 |
| Work authorization | Claude Code wrote the prompt and harness and reconciled the counts against the output. | I ran the 14 calls and asked for the three-category breakdown. | A word like "Visa" can mean something completely different in a job posting, and I wanted that to show up in the results. | ffefa68, ba24759, log 39 |
| Versioned memory | Claude Code implemented the store and ran the stale-write tests. | I specified the race exercise. | I wanted to know whether two workers could quietly overwrite each other's notes. | 8b0db1f, b70cebc, 75bd744, logs 12-21 and 28-30 |
| Remembered postings | Claude Code found the 88 changes and ran the endpoint confirmations. | I specified the case where a posting remembered as live disappeared from a later fetch. | A job that was live last week can be gone today. I wanted the agent to check again before carrying that status forward. | MEMORY.md §4, logs 20-21 |
| Premortem | Claude Code wrote and committed the prediction before building and running the exercise. | I required the prediction to be committed first and specified two workers sharing one notes file. | I wanted to be able to go back and see what we expected before we knew the answer. | 92553dc, 3d1af66, logs 24 and 26 |
| Posting boundary | Claude Code found the weakness offline, implemented the JS4 defense, and verified the live request. | I chose to put the fix in JS4, leave JS3 closed, and require a string-level check. | I wanted to see what text actually went into the live request. | 27f7b3c, c055f62, logs 33-36 and 41 |
| Live injection check | Claude Code built the constructed cases and the harness. | I ran the five defended calls and left the unsanitized version out of the live run. | I wanted the live run to answer what happened with the defense in place. | e43ed42, c055f62, b28c777, FRICTIONAL.md entry 11 |
| Worker B comparison | Claude Code made the blank worksheet and compared the results. | I used the JS3 rule, recorded the seven entries before the calls, disclosed prior exposure, and ran Worker B. | I wanted to use the same rule across both audits and be clear about what I'd seen going in. | e7a28ac, ea98622, cf6399a, 0be4def, d3d78e9 |
| Location evidence | Claude Code ran the text check and reported 0 of 244 for GitLab. | I kept the requirement for location evidence in the posting text. | If someone asks where a claim came from, I want to point to the line the check used. | 7f62fc5, EVIDENCE.md check 3 |
| Judgment budget | Claude Code updated the plan and code together and flagged that the plan had no written reopening rule. | I chose 14 and wrote the reason for the change. | I wanted the cap in the plan to match the one the code actually enforces. | ff7fb8c, FRICTIONAL.md entry 10 |
| This sign-off | I worked from the evidence scaffold and had a claude.ai chat help draft and polish this sign-off's wording. | The final review and signature are mine. | The signature is my call. | This document |
