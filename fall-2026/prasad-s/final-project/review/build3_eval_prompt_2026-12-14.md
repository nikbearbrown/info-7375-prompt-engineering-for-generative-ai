You are working in my course repo, in this folder only:
/Users/prasadshinde/Documents/Code/info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
Run every command from that folder. Use python3.13 -B. Standard library only.

This is Build 3 of my final project: the commands for the sealed-set evaluation. My contract (FINAL_CONTRACT.md section 5 and its dated amendments, section 6), my judge prompt (eval/judge_prompt_v2.txt) and my expected outcomes (tests/expected/eval_final_cases.md, cases E1 to E11) were written and committed before this build. Implement what they say. Where they are silent, ask me before choosing.

You build the commands and test them on constructed fixtures. You do NOT run the evaluation. I run every real step myself, after this build, and commit after each one.

THE SEAL. Read this first. It overrides everything below.
- vault/final_heldout_ids.tsv, the two JS3 set files and the corpus postings they name are sealed. You may compute hashes. You must never open, print, cat, head, grep, sort or count their contents yourself, and never print an id, title or text of a sealed posting.
- My labels live outside the repo in ~/final-vault/. Never open, copy, hash or list that folder. Only vault/final_labels.sha256, which holds a hash, is in the repo.
- On the real repo, run the new commands only in ways that must refuse before reading any sealed content (Step 3 says which). Never run the rules arm, the judge-set draw, prep_chat or the reveal on real data.
- Tests use constructed fixtures in temporary directories, built by the tests themselves. Never the real vault, corpus, labels or replies.
- Your report must contain no posting ids, titles or text.
If any step would need you to read sealed content, stop and tell me.

STEP 0. Checks before any edit. Read-only. Stop and report if any fails.
a. git log -1 --format='%h %s' -- . shows a commit whose subject starts with FINAL-CP13.
b. git status --short . prints nothing, or only this prompt, review/build3_eval_prompt_2026-12-14.md, as untracked.
c. tests/expected/eval_final_cases.md exists. List its case IDs.
d. shasum -a 256 -c vault/final_heldout_ids.sha256 prints OK.
e. vault/final_labels.sha256 exists and is exactly one line in shasum's format. Do not open anything it names.
f. python3.13 -B -m unittest discover -s tests: record the count and result (expect 711, OK).

STEP 1. Read, then tell me your plan. Do not edit yet.
Read tools/filter_run.py, tools/label_view.py (final mode), tools/show_posting.py, tools/prep_chat.py, tools/save_reply.py, tools/chat_common.py, tools/score_replies.py, agent/replies.py, agent/filter.py, tools/seal_draw.py, eval/judge_prompt_v2.txt, FINAL_CONTRACT.md sections 5 and 6, SEAL.md's 2026-12-13 amendment and its clarification, and tests/expected/eval_final_cases.md. Then tell me in plain language:
- the commands you will add, with their names and arguments, and where each writes (create-only, never overwriting): the rules arm (E2), the judge-set draw (E3), prep_chat and save_reply in final mode (E4, E5, E7), the reveal (E9), the report (E10) and the rebuild (E11);
- how you guarantee that the rules arm, the judge's posting block and label_view.py --set final show all use the same corpus copy of each posting and the same F1 cleaning, so all three judge the same text;
- how the rules arm uses FILTER v2's conditions (C1 to C4) with no liveness check, and how it maps verdicts (relevant to worth, not_relevant to not_worth, cannot_tell to unclear);
- how the judge set is drawn: risky cases first, then random from the remaining rejected postings, with seed 35c8b2b0, saved before any chat;
- how prep_chat --set final refuses outside the judge set and before the labels' hash exists, and shows only a position number;
- how save_reply --set final records the model name, the prompt version, the time, a retry, and an abstention after a failed retry (E7);
- how the reply checker accepts cannot_tell and max_years_required for judge-v2 only, leaving v1's checking unchanged;
- how the reveal checks my labels file against vault/final_labels.sha256 and refuses unless the rules output and a reply or recorded abstention for every judge-set posting already exist; where the revealed labels go;
- how the report and the rebuild stay byte-identical (for example, no current time inside the report);
- which existing tests, if any, would need changing. None should; if one does, ask me;
- which expected case maps to which new test.
Wait for my reply before editing.

STEP 2. Build, after my go-ahead.
1. The commands as agreed in Step 1. Every write is create-only.
2. Tests: a new file, tests/test_eval_final.py, with one test per case E1 to E11, named after the case ID, on constructed fixtures. Every existing test passes unchanged.
3. Update docstrings for changed files. Do not edit any .md file.

STEP 3. Verify and report. No staging, no commit.
- Run python3.13 -B -m unittest discover -s tests and give me the last 3 lines.
- On the real repo, only these, each of which must refuse before reading sealed content: prep_chat in final mode with position 1 (no judge set exists yet), and the reveal with the path /nonexistent/labels.tsv. Give me the exact refusal text of each.
- Run git status --short . and give me its output.
- Write your report to review/build3_eval_report_2026-12-14.md: what you changed and why, file by file; a table mapping each case ID to its test name; the test count before and after; the exact commands I will run, in order, for the real evaluation; anything my contract or expected cases did not cover; and what you did not check. No ids, titles or posting text anywhere.
Do not stage or commit. I run the tests myself and commit.