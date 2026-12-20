# Job-Search Agent 5: the gate, the register and the supervised run

Pavithra Prasad · INFO 7375 · JS5 · persona: Rohan Mehta (fictional, `data/rohan-mehta.resume.json`)

The JS4 agent watches four public job boards for Rohan and shortlists postings. In JS5 its shortlist is only a proposal. Nothing reaches Rohan's file unless a decision entered at my terminal approved that exact shortlist by its fingerprint, before it expired, and a separate check at release finds each approved posting still listed with the same title and location (and, for Greenhouse and Lever, its own URL still answering).

Acceptance check, in one sentence: a release passes only if the proposal file still hashes to the fingerprint in my decision, the decision is unexpired, unrevoked and unused, the scope hashes the proposal carries still match, and the independent check finds every approved posting open, all checked once in that order, under the trust limits in APPROVAL.md section 14 (nothing proves who wrote a decision; the last look for pause, revocation, expiry and a changed file after the live check was added after L2, PLAN.md A8, and L1 and L2 ran without it); anything else ends STALE, EXPIRED, REFUSED, BLOCKED or PAUSED and writes no shortlist (APPROVAL.md section 6). approvals/releases.jsonl shows RELEASED, STALE, REFUSED and BLOCKED; EXPIRED came in the drill's stage 1 (C11), and PAUSED only in tests.

Limits the audit found, kept in view (packet/audit-note.md): nothing proves a person typed a decision; the expiry trusts the time in the raw file names; the scope hashes were not recomputed at release until a recheck was added after the audit (PLAN.md A6), and only L2's release has used it, with nothing changed; and for Ramp (Ashby) "open" only means "still in the board list". Found later, by a ChatGPT grading pass and repeated in memory with PLANTED inputs (evidence/js5/two-gaps-planted.md): a decision line edited by hand from refuse to approve passes the gate, and on Ashby and Lever a change from US to Canada with the same cities was not caught. The country gap, a missing scope hash, and a pause, revoke, expiry or file change during the live check are fixed in code after L2 (PLAN.md A8), shown by offline tests only; L1 and L2 ran without them. The edited-record gap is not fixed.

Claude Code wrote all the code and tests and drafted the documents from my decisions and the records; who did what is in `SOURCES.md`.

Started from: my JS4 agent at commit `f7b22a6` (`fall-2026/pavithra-p/js4-plan-evidence-memory/`), copied unchanged into `agent/` and `agent4/`. `MANIFEST.sha256` lists the 158 copied files; all match JS4 byte for byte (claim C01). Everything new for JS5 is in `agent5/`, `independent/`, `evalset/` and the documents below.

## Language and toolchain

* Python 3.13, standard library only (no packages to install)
* Claude Code CLI (`claude -p`), signed in through the university account, only for a live run (steps S6 and S9 of the JS4 plan). `release` also makes live GET requests (the independent check). Everything else runs offline.
* git, macOS. `review` needs a real terminal (it reads `/dev/tty`), so run it in Terminal, not through Claude Code.

## What to read first

| File | What it is |
|---|---|
| `packet/` | The ten packet documents the course validator asks for, in its order: brief, data-boundary, action-surface-map, plan, gates, pre-mortem, evidence, artifact, audit-note, transfer-reflection |
| `PREDICTIONS.md` | My predictions, committed alone (`9b1993f6`, 18:05 UTC Dec 12), 11 minutes before the first JS5 code ran; git cannot show which was drafted first. Section 6 is my Expected for L2, committed alone (`d5c4a66e`) 11 seconds before L2 ran |
| `PLAN.md`, `review/` | Plan v1.1 with amendments A1 to A7, both reviews of v1.0 and my response to each point |
| `APPROVAL.md` | The approval protocol: fingerprint, scope, expiry, who may decide, release, stale, recovery |
| `REGISTER.md` | The data register: what each kind of data is, where it goes, who can read and write it |
| `audit/` | My audit prediction (committed first), the fresh Claude audit, and the two grading passes, each as returned |
| `FAILURE.md` | The failure casebook: the gone Spotify posting the gate stopped at release |
| `CLAIMS.md`, `claims/claims.json` | Every claim in the final report, with its record and what is still unproven |
| `evalset/` | The 20 evaluation cases (expected results committed before the run) and the results |
| `SIGNOFF.md`, `SOURCES.md`, `FRICTIONAL.md` | The sign-off, what Claude and others contributed, my honest log |
| `proposals/`, `approvals/`, `out/`, `drills/` | The records: every proposal, decision, check and release |
| `agent/`, `agent4/`, `filters/`, `prompts/`, `serve.py`, `data/` | From JS4, unchanged (`MANIFEST.sha256`) |

## Commands

Run from this folder.

```bash
python3 -m unittest discover -s tests
```

267 tests (222 from JS4, 45 for JS5, 5 of them for the fixes made after L2, PLAN.md A8), offline, no Claude call, no network. Out of scope and tested: a host off the allow-list is never fetched, by the agent (`test_03_host_off_allow_list_refused` in tests/test_policy.py) or by the independent check (`test_a_host_off_the_allow_list_is_never_fetched`), and a posting with a sponsorship or relocation condition goes to the candidate, not to my review (evaluation cases P05, P06).

```bash
python3 -I independent/check_claims.py
```

Recomputes every claim from the records, without importing any agent code. Exit 0 only if none fails: supported and narrowed ones recompute, and the six unsupported ones are marked so where they are stated. From a clone all 28 check out. C02 and C24 need the git history, so from an extracted zip they print NOT CHECKED HERE and the other 26 are checked.

```bash
python3 -m agent5 eval
```

The evaluation set (filter and triage only, offline). It rewrites `evalset/results.json` and `evalset/results.md` with a new time; `git diff evalset/` shows whether anything else changed.

A supervised live run, in order:

```bash
python3 -m agent5 run
```

```bash
python3 -m agent5 propose <run id>
```

```bash
python3 -m agent5 review proposals/<fingerprint>.json
```

```bash
python3 -m agent5 release proposals/<fingerprint>.json
```

`run` is the JS4 run (LIVE FETCH, calls Claude), after the pause check. `propose` builds the proposal, triages it and splits it into batches of at most 4. `review` shows one batch and records my decision only if I type it at my own terminal. `release` checks the approval, runs `independent/recheck_live.py` as a separate process, and writes `out/shortlist-<run>-b<k>.md` only if every approved posting is open.

The drill (FAILURE.md):

```bash
python3 -m agent5 drill --id s2 --stamp now
```

It prints the next command (a REPLAY run with `--no-claude` on a throwaway memory). To recover after a blocked release:

```bash
python3 -m agent5 recover proposals/<fingerprint>.json --drop <posting key> --why "<reason>"
```

Other commands: `view`, `status`, `revoke`, `pause`, `unpause` (`python3 -m agent5 -h`). Since amendment A6, `revoke`, `pause` and `unpause` ask for your name at the terminal, like `review`.

## What ran

Times are UTC (ET is 5 hours behind).

| When | What | Label | Result |
|---|---|---|---|
| 2026-12-12 18:17:01 | a development check of the Day 2 shortlist with `independent/recheck_live.py` | LIVE FETCH | the Spotify drill posting's URL answered 404 (`evidence/js5/dev-recheck-day2-postings.json`) |
| 2026-12-12 18:18:53 | a rehearsal of drill stage 2 on a scratch copy | REPLAY | the Pinterest posting was escalated before review (amendment A1; `evidence/js5/dev-drill-rehearsal.txt`) |
| 2026-12-12 19:00:55 | the evaluation set, 3 seconds after its expected results were committed (`33030649`) | 13 saved REAL postings, 7 PLANTED, offline | 16 of 20 matched: 9 of 13 real, 7 of 7 planted. The agent5 code it ran was committed only on Dec 13 (`afc0c93a`) |
| 2026-12-13 18:16:49 | L1, run `20261213T181649Z`, 5 seconds after the code commit (`afc0c93a`) | LIVE FETCH, SEEDED MEMORY | finished, 1 expected failure (the made-up board); 462 listed, 8 shortlisted, memory v5 to v7, C6 accepted |
| 19:29:03 and 19:30:12 | my reviews of L1 batches 1 and 2, at `/dev/tty` | | approved 2 of 7, refused 5; triage had held back 1 for Rohan |
| 19:30:45 and 19:30:46 | release of both batches | LIVE FETCH (independent check) | both RELEASED |
| 19:30:59 | a changed copy of batch 1, then batch 1 again | PLANTED | STALE, then REFUSED (used once) |
| 19:31:22 | drill stage 1, run `20261213T193500Z-drill-s1` | REPLAY of Nov 25 data | EXPIRED, no batch offered |
| 19:31:40 to 19:36:29 | drill stage 2, run `20261213T193140Z-drill-s2`, my review, release, recovery | TRIGGERED ON PURPOSE, REPLAY | BLOCKED (the posting's URL answered 404), then the recovery RELEASED; the recovery file out/shortlist-20261213T193140Z-drill-s2-b1.md comes from REPLAY data, which its header does not say |
| 19:38:26 | curl of Spotify's board list, outside the agent | LIVE FETCH | still an empty list (C18, unsupported: the output was not saved) |
| 20:14:50 and 20:17:10 | after the audit: I revoked the unused drill approval in my Terminal, then the drill batch was released again | | REFUSED, "was revoked", before any live check (C22) |
| 22:11:05 | my Expected for L2, committed alone (`d5c4a66e`, PREDICTIONS.md section 6) | | committed before L2 |
| 22:11:16 | L2, run `20261213T221116Z`, 11 seconds later, on the code whose file hashes are in `evidence/js5/l2-code-before-run.txt` | LIVE FETCH | finished, 1 expected failure; the same 7 postings in the same 2 batches as L1, 1 held back for Rohan; memory v7 to v9, C6 accepted (C24) |
| 22:32:31 and 22:35:44 | my reviews of L2 batches 1 and 2, at `/dev/tty`, 432.1 and 135.4 seconds on screen | | approved 1 of 7 (Figma Full Stack), refused 6 (C25) |
| 22:35:59 and 22:36:00 | release of both L2 batches | LIVE FETCH (independent check) | batch 1 RELEASED after the scope recheck, its first use; batch 2 REFUSED, nothing approved (C26, `evidence/js5/l2-release.md`) |
| about 23:57 | two checks after a ChatGPT grading pass, in memory, nothing written | PLANTED | an edited decision line passed the predicate; a same-city US to Canada change on Ashby and Lever gave no difference (`evidence/js5/two-gaps-planted.md`) |
| 00:33 to 00:35 (Dec 14) | PLAN.md A8: four gate fixes after L2, their expected results written first in PLAN.md, then 5 new offline tests | constructed, offline | all pass, 267 in all (`evidence/js5/a8-tests.txt`, C28); the gap check run again catches the country change, and the edited line still passes (`evidence/js5/two-gaps-planted.md`) |

The run id `20261213T193500Z-drill-s1` is only a label; that run started at 19:31:22. Each run's report is `runs/<run id>/report.md`.

Changed during the run, after the code commit (PLAN.md amendment A5): Claude Code fixed `agent5/review.py` at 19:21:53, after my first real review was refused by the terminal, and wrote the `recover` command at 19:33:47, 15 seconds before it was used. Both are in the final commit with their tests. The A6 changes were made after the audit and before L2, which ran them before they were committed; the file hashes recorded just before L2 are in `evidence/js5/l2-code-before-run.txt`. After L2, PLAN.md A8 changed `agent5/__main__.py`, `proposal.py`, `release.py` and `independent/recheck_live.py`, so the exact files L2 ran are kept in `evidence/js5/l2-code/` and hash to those values (C27).

## Licence, style and who wrote the code

The repository's MIT licence (`LICENSE` at the repository root) covers this folder. Style: Python standard library only, PEP 8 as the reference with lines up to about 170 characters; no linter was run. Code contribution: Claude Code wrote all of the code and tests (my estimate: 100% of the lines). My part was the five test lines in PREDICTIONS.md section 4, every decision and approval, and reviewing the results.

## Boundaries

GET requests only, to the three allowed API hosts (`config/hosts.json`). The agent never applies, emails, messages or logs in. It writes only where `agent5/paths.py` and the JS4 write policy allow. The persona is fictional; my real résumé, credentials and chats are not in this folder. Approvals rest on one stated trust assumption: nothing here can prove that a person typed a decision (APPROVAL.md section 11).
