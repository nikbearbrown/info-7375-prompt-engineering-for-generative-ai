# Commit map: hashes before and after the rebase onto the class repo (2026-12-14)
*Written by Claude Code.* My JS5 commits were made on my laptop, then rebased onto the class repository before pushing, which gives every commit a new hash. The content did not change: `git diff` between the pre-rebase branch and the pushed one is empty for this folder.

- **Updated to the new hashes:** README.md, FRICTIONAL.md, the packet and the logs.
- **Kept with the OLD hashes on purpose:**
  - `tests/test_gate.py`, which is frozen by sha256; editing it would break the freeze;
  - `review/prompt.txt` and `review/claude-review-2026-12-14.*`, which are the exact prompt and reply;
  - the docstrings of `js5/gate.py` and `tools/trigger_failure.py`.
- **To follow an old hash, look it up here.** The order of the commits is the same before and after.

| Before rebase | Pushed | Commit |
|---|---|---|
| `5307b35` | `b000b81` | JS5: folder from my JS4 code (js4/ copied unchanged, memory v3 carried over), and an EMPTY APPROVAL.md with qu |
| `a8f96c6` | `e80bd05` | JS5: live run 2026-12-13 (5/5 boards ok, 233 new, 35 gone by 404, memory v3 -> v4; filter v1.2 keeps 3 of 1,71 |
| `c69818a` | `4c2f2f0` | JS5: EMPTY FRICTIONAL.md (heading only); I write every entry myself after each sitting |
| `a7e9214` | `6645bcb` | JS5: my 20 must-skip labels (typed by me, blind: the agent's decisions are not shown), frozen by sha256 BEFORE |
| `df60179` | `3d39dec` | JS5: APPROVAL.md answers, typed by me, committed BEFORE any gate code (scope = 5 boards, 2026-12-13 run; expir |
| `a83da8d` | `9310330` | JS5: EMPTY gate scenarios sheet (11 situations from my APPROVAL.md); I fill the expected answers before any ga |
| `e0024f2` | `5b61d56` | JS5: my FRICTIONAL entry for sitting 1 (typed by me; moved under its heading by Claude Code, words unchanged) |
| `df8ba8f` | `2fcbd65` | JS5: my expected gate answers for 11 scenarios (typed by me), committed BEFORE any gate test or code |
| `6a9a021` | `5a225b4` | JS5: gate tests from MY expected answers (11 scenarios + fingerprint), BEFORE js5/gate.py exists (logs/01: 13/ |
| `b3d6407` | `f1421b9` | JS5: the gate (js5/gate.py) built from my APPROVAL.md: 13/13 of my scenario tests pass, frozen tests unchanged |
| `07bb0ce` | `2bb5c0c` | JS5: my own runs (2026-12-14 ~03:00 IST): js5.evaluate (agent skip 17/20 = 85%, mine 18/20 = 90%, agree 17/20, |
| `f775d2b` | `78ea2b7` | JS5: scenario #12 added EMPTY (the equal-opportunity 'citizenship' false alarm found in my approval run); I fi |
| `ecf08af` | `61a53cb` | JS5: my expected answer for scenario #12 (APPROVE: an equal-opportunity mention of citizenship is not a work-a |
| `3a101e4` | `681ea26` | JS5: regression test from my scenario #12, BEFORE the fix (logs/04: fails), frozen |
| `9a0e037` | `bde292e` | JS5: fix the equal-opportunity false alarm (work-authorization words inside an equal-opportunity sentence are  |
| `92da884` | `8699f18` | JS5: my narrowed approval run (2026-12-14 03:11 IST, --only greenhouse:stripe:8194291): live by direct GET, GA |
| `1096a24` | `1143cb9` | JS5: my run of tools/change_one_posting.py: unchanged -> APPROVE; location changed -> REFUSE; requirement adde |
| `347099c` | `a8a6068` | JS5: EMPTY REGISTER.md (facts columns by Claude Code, my columns blank) and EMPTY FAILURE_PREDICTION.md (quest |
| `d58a9f3` | `1d1f682` | JS5: my FRICTIONAL entry for sitting 2 (typed by me; heading and commit references added by Claude Code) |
| `5c8f47f` | `e49f6f5` | JS5: my REGISTER.md answers (labels, retention, deletion, owners, never-list, people and consent, deferral) an |
| `ce063bd` | `841a9e5` | JS5: report (each sentence names its record), claim checker (separate code, recomputes from records: SUPPORTED |
| `b661023` | `879c109` | JS5: my runs (2026-12-14 ~03:25-03:30 IST): draft report + claim check (C13 'good fit for Nadia' UNSUPPORTED,  |
| `0fd7828` | `7054acc` | JS5: every JS5 write now goes through js4/policy.py check_write (js5/io.py); before this, js5/ and tools/ wrot |
| `443db7a` | `9e3a4ce` | JS5: the dec13 live run STOPPED at S11 (Claude Code had not copied fixtures/ into the JS5 folder; its filtered |
| `36231c6` | `f81bb31` | JS5: my FRICTIONAL entry for sitting 3, and my prediction of what the reviewer will find (09-audit-note §1), t |
| `dd4bb49` | `4837b53` | JS5: the review (fresh claude -p, opus, no tools, $0.393): prompt and raw reply saved unedited in review/; 09- |
| `a38df85` | `6ba6455` | JS5: 09-audit-note: facts the reviewer could not see (Claude Code, labelled), and EMPTY lines for my judgments |
| `6a7c559` | `ea08b6b` | JS5: README (who did what, commands, what ran, requirement map; sign-off left EMPTY for me) and SOURCES (every |
| `de44047` | `4f99b64` | JS5: my judgments of the 10 review findings and my Gap Account (typed by me; a duplicated heading and a duplic |
| `67fe359` | `f8d421e` | JS5: tests for review findings #3 (record age) and #4 (time in the claim), which I judged genuine and chose to |
| `6d43333` | `7cd5a53` | JS5: fix review findings #3 and #4 (my choice C): the claim checker now CONTRADICTS a 'live' claim whose oldes |
| `610eab1` | `d94aea4` | JS5: my re-runs with the fixed checker (2026-12-14 ~03:43 IST): final report 12/12 supported (C7 now 'live as  |
| `6f48394` | `02bc359` | JS5: my brief, my decision (NARROW) and transfer reflection, and my sign-off (signed 2026-12-14), typed by me  |
| `6097442` | `24fccf1` | JS5: packet 08 now quotes the dated live claim (after the #4 fix); links 46/46 |
| `74cff00` | `a7466c3` | JS5: my FRICTIONAL entries for sittings 4 and 5 (typed by me; commit references for sittings 3-5 added by Clau |
| `8ef2cf7` | `9e90d94` | JS5: README 'What ran' brought up to date (review judgments, findings #3/#4 fix, re-runs, my sign-off) and the |
| `d16fa06` | `4110171` | JS5: fixes from a strict self-audit (Claude Code's part, facts and labels only): the orphan claim labelled as  |
| `eab8d46` | `3a7e7e6` | JS5: EMPTY sections for my own words after the self-audit (my plan in 04, my premortem in 06, my review of the |
| `30057d3` | `9c705fd` | JS5: my own words after the self-audit: my plan (04), my premortem (06), my review of the recovery (unfinished |
| `f24dcec` | `69ef3ae` | JS5: my review of the recovery completed (typed by me) |
| `2d994d3` | `04fd72c` | JS5: second self-audit, Claude Code's part (facts/labels): 04 and 06 labelled as written after the runs; recov |
| `5782c1e` | `6945522` | JS5: my 3 constructed fool-the-agent postings and my KEEP/SKIP predictions (typed by me), committed BEFORE run |
| `6b1d5c9` | `ca8d9bc` | JS5: my fool-the-agent run (2026-12-14): 0 of 3 constructed postings fooled filter v1.2; my predictions were w |
| `ac8e808` | `35b1eed` | JS5: what I found when I tried to fool my agent (typed by me; moved below the table by Claude Code, words unch |
| `3667c5c` | `21f8f3a` | JS5: my REGISTER fixes: honest deletion (laptop + removal request; GitHub history not in my control) and the n |
| `62d8a96` | `aee00e4` | JS5: my sign-off: 'Cleared by' now includes my 03:00 approval of the 3-job list (refused by the gate); 'How' s |
| `96c5d62` | `535e9a0` | JS5: my Gap Account made concrete (the job's liveness now, what I saw before labelling, who typed the name), t |
| `0913b42` | `edbb31a` | JS5: my FRICTIONAL sitting 7 (typed by me; commit references for sittings 6-7 added by Claude Code) |
| `61c4e6f` | `73512f4` | JS5: README 'What ran' brought up to date (self-audit, my answers, fool test, my last fixes) |
| `cf5fb62` | `808b178` | JS5: README times corrected to the commit times |
| `23bc3ff` | `d476a17` | JS5: two missing spaces fixed (formatting); EMPTY dated addendum section at the end of APPROVAL.md for my note |
| `fa78aaf` | `91d39d2` | JS5: my addendum to APPROVAL.md on the escalation target after review finding #7 (typed by me) |
| `e66f459` | `ee58230` | JS5: my 10 finding judgments expanded with what each means for the agent (typed by me) |
| `25862d3` | `50c0792` | JS5: my FRICTIONAL sittings 4 and 5 made specific (6 genuine / 4 partly genuine; the evidence behind NARROW),  |
