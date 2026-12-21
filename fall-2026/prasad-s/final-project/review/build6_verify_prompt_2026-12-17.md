You are working in my course repo, in this folder only:
/Users/prasadshinde/Documents/Code/info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
Run every command from that folder. Use python3.13 -B unless a step says otherwise. Standard library only.

This is Build 6 of my final project: one offline command, tools/verify.py, that checks the whole folder, plus three wording fixes in tools/approve.py for packets. My expected outcomes are tests/expected/verify_cases.md, cases V1 to V10 and the dated amendment of 2026-12-17 at its end, written and committed by me before this build. Implement what they say. Where they are silent, ask me before choosing. Do not write or edit README.md; that is a separate step.

THE SEAL AND THE RECORDS. Read this first.
- Never open, print, cat, head, grep, sort or count the contents of vault/*.tsv, eval/judge_replies/* or the corpus files in the sibling folders. Programs may read and hash them internally and print only a status, a count or a file name.
- Never write to approvals.tsv, outbox/, packets/, proposals/ or eval/ in the real folder. packets/packet-constructed-6.md has an open escalation: never approve, refuse or check it in the real folder; I refuse it myself after another person answers.
- Tests build their own fixtures in temporary directories. Any demonstration on real files runs in a temporary copy outside the project, deleted afterwards.
- Your report contains no sealed ids, titles, posting text or reply text.
If any step would need you to break one of these, stop and tell me.

STEP 0. Checks before any edit. Read-only. Stop and report if any fails.
a. git log -1 --format='%h %s' -- . shows a commit whose subject starts with FINAL-CP64b.
b. git status --short . prints nothing, or only this prompt, review/build6_verify_prompt_2026-12-17.md, as untracked.
c. tests/expected/verify_cases.md exists. List its case IDs, and quote its amendment in full.
d. shasum -a 256 -c vault/final_heldout_ids.sha256 prints OK.
e. python3.13 -B -m unittest discover -s tests: record the count and result (expect 749, OK).
f. Report the exact versions of python3.11, python3.12, python3.13 and /usr/bin/python3 on this Mac.

STEP 1. Read, then tell me your plan. Do not edit yet.
Read tests/expected/verify_cases.md, tools/approve.py, tools/gate.py, tools/eval_final.py (its rebuild modes), tools/pair.py (its rebuild), tools/seal_draw.py (its verify), tools/handoff.py, tests/test_packets.py and any test that asserts approve.py's prompt or help text. Then tell me in plain language:
- Every check verify runs, in order: what each reads, what counts as passing, and how it is reported (passed, failed, or skipped with a reason). How failures are collected so one failure never stops the others (V2 and V3 together). The summary, and the exit codes (0, 1, 2).
- How the test suite runs in a temporary copy with the same interpreter, how its count and result are read, and how the copy is removed (V7).
- How "writes nothing" is guaranteed, for verify itself and every process it starts (bytecode caches included), and how V6's before-and-after comparison will be tested.
- Which of the checks depend on git or on the sibling folders today, including eval_final.py rebuild, pair.py rebuild and seal_draw.py verify. For each, how verify behaves with no .git and no sibling folders (V4 and its amendment): what still runs, what is skipped, and the exact wording that tells a reader it was skipped, not passed. If honoring V4 would need a change to eval_final.py, pair.py or seal_draw.py, describe the change and ask me before making it; the sealed evaluation's and the pair's rebuilds must stay byte-identical.
- How /usr/bin/python3 (3.9) gets exactly the one refusal line of V5: how verify.py stays readable by 3.9, and checks the version before importing anything newer.
- The three wording fixes (V8 to V10): the packet fingerprint prompt; the help text naming proposals and packets, all four actions, APPROVAL.md v2.6 and FINAL_CONTRACT.md section 3; and refusing a packet without asking which posting. What the refused line records in place of that answer. Confirm that proposals behave exactly as before.
- Which existing tests, if any, would need changing. None should; if one does, ask me.
- Which case maps to which new test. Every test checks one example that works and one that must refuse or be caught.
Wait for my reply before editing.

STEP 2. Build, after my go-ahead.
1. tools/verify.py and the approve.py changes, as agreed.
2. Tests: a new file, tests/test_verify.py, with one test per case V1 to V10, named after the case ID, on fixtures in temporary directories. Every existing test passes unchanged.
3. Update docstrings for changed files. Do not edit any .md file except your report.

STEP 3. Verify and report. No staging, no commit.
- Run the full suite on python3.11, python3.12 and python3.13, and give me the last 3 lines of each.
- Run python3.13 -B tools/verify.py on the real folder, and give me its full output and exit code.
- Run /usr/bin/python3 -B tools/verify.py, and give me its output and exit code.
- Make a zip-like copy: git archive of this folder's HEAD only, extracted under /tmp, with no .git and no sibling folders. Run python3.13 -B tools/verify.py there, give me its full output and exit code, then delete the copy.
- Run git status --short . and give me its output.
- Write your report to review/build6_verify_report_2026-12-17.md: what you changed and why, file by file; a table mapping each case to its test; the test count before and after, per interpreter; the outputs above; anything my cases did not cover; and what you did not check. No sealed ids, titles, posting text or reply text.
Do not stage or commit. I run the tests myself and commit.