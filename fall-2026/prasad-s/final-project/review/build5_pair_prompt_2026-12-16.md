You are working in my course repo, in this folder only:
/Users/prasadshinde/Documents/Code/info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
Run every command from that folder. Use python3.13 -B. Standard library only.

This is Build 5 of my final project: the "prefers" vs "requires" pair. JS3's development row 31 states its years as preferred; its constructed twin, eval/constructed/required-8204227.json, states them as required. My expected outcomes (tests/expected/prefers_requires_cases.md, cases R1 to R6) and my predictions (PREDICTIONS.md) were written and committed before this build. The judge prompt is eval/judge_prompt_v2.txt, frozen since FINAL-CP12, and replies are checked by agent/replies.py under judge-v2 with DECISIONS.md D6's rule. Implement what the cases say. Where they are silent, ask me before choosing.

You build and test on constructed fixtures. You do NOT run the pair's real steps (the R1 check, the rules, the judge chats, the report). I run every real step myself after this build.

THE SEAL AND THE SEALED EVALUATION. Read this first.
- vault/final_heldout_ids.tsv, the two JS3 set files and the corpus postings they name are sealed. Never open, print, cat, head, grep, sort or count their contents, and never print an id, title or text of a sealed posting. You may compute hashes.
- Never open the corpus files directly: they also hold sealed postings. Reach row 31 only through code that selects exactly that one posting by board and id, after checking that it is not in a sealed set.
- You may read eval/constructed/required-8204227.json and tests/expected/eval_set.md; neither is sealed.
- Never open eval/judge_replies/, eval/final/ or vault/final_labels.tsv. The sealed evaluation is finished and must stay byte-identical: eval_final.py rebuild and rebuild --from-corpus must still print "identical" after this build.
- Tests build their own fixtures in temporary directories. Never the real vault, corpus or replies.
- Your report contains no sealed ids, titles or posting text.
If any step would need you to read sealed content, stop and tell me.

STEP 0. Checks before any edit. Read-only. Stop and report if any fails.
a. git log -1 --format='%h %s' -- . shows a commit whose subject starts with FINAL-CP38.
b. git status --short . prints nothing, or only this prompt, review/build5_pair_prompt_2026-12-16.md, as untracked.
c. tests/expected/prefers_requires_cases.md exists. List its case IDs.
d. shasum -a 256 -c vault/final_heldout_ids.sha256 prints OK.
e. python3.13 -B -m unittest discover -s tests: record the count and result (expect 743, OK).
f. Row 31's board and id, as tests/expected/eval_set.md records them, and the twin file's format, described in words (its fields, not its text).

STEP 1. Read, then tell me your plan. Do not edit yet.
Read tests/expected/prefers_requires_cases.md, the prefers/requires entries in tests/expected/eval_set.md, eval/constructed/required-8204227.json, FILTER.md section 5, DECISIONS.md D5 and D6, eval/judge_prompt_v2.txt, tools/eval_final.py, tools/prep_chat.py, tools/save_reply.py, tools/label_view.py, agent/replies.py, agent/filter.py and tests/test_eval_final.py. Then tell me in plain language:
- The commands: their names and arguments, every refusal in order, what each reads and writes. Every write is create-only. Prefer a new small tool that reuses the evaluation's functions over changing tools/eval_final.py; if you must change shared code, say exactly what and why, and how the sealed evaluation stays byte-identical.
- R1: how row 31 is found (board, id, which corpus copy), how both sealed sets are checked for each id before anything is read or shown, and how the printed diff shows exactly what differs between the two texts. What happens if they differ in more than the years sentence.
- R2: how the report gets my hand verdicts without them being written into code (for example, a small file I write and commit before the run). Propose it; I decide.
- R3: how the rules arm judges the pair with FILTER v2 (C1 to C4), the same code as the sealed set's rules arm.
- R4 and R5: how each judge block is built (the same cleaning as label_view); how the twin's block carries no "constructed" marker the judge can read, while its file names, records and the report do; how prep copies the prompt and block to the clipboard and what it prints; how save records the model, my typed --chat statement, the prompt's SHA-256, the time, the attempt and the checker's result under judge-v2 with D6's rule; one retry, then abstain (E7).
- R6: the report's table and its exact wording of the limits: two development postings, one matched case, not a rate, not held-out evidence.
- Which existing tests, if any, would need changing. None should; if one does, ask me.
- Which case maps to which new test. Every test checks one example that works and one that must refuse or be caught.
Wait for my reply before editing.

STEP 2. Build, after my go-ahead.
1. The changes as agreed in Step 1.
2. Tests: a new file, tests/test_pair.py, with one test per case R1 to R6, named after the case ID, on constructed fixtures. Every existing test passes unchanged.
3. Update docstrings for changed files. Do not edit any .md file except your report.

STEP 3. Verify and report. No staging, no commit.
- Run the full suite on python3.11, python3.12 and python3.13 and give me the last 3 lines of each.
- On the real repo, only these: python3.13 -B tools/eval_final.py rebuild, and python3.13 -B tools/eval_final.py rebuild --from-corpus (both must print "identical"); and one refusal from each new command that must refuse before reading any posting (for example, an unknown name, or --from-file /nonexistent). Give me the exact output of each.
- Run git status --short . and give me its output.
- Write your report to review/build5_pair_report_2026-12-16.md: what you changed and why, file by file; a table mapping each case to its test; the test count before and after, per interpreter; the exact commands I will run next, in order, with a commit after each: my hand-verdict file (if we agree on one), the R1 check, the rules, the two judge chats (each in its own fresh incognito chat), and the report; anything my cases did not cover; and what you did not check. No sealed ids, titles or posting text anywhere.
Do not stage or commit. I run the tests myself and commit.