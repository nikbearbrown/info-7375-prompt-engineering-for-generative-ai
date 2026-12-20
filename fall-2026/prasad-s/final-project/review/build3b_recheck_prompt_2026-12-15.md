You are working in my course repo, in this folder only:
/Users/prasadshinde/Documents/Code/info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
Run every command from that folder. Use python3.13 -B. Standard library only.

This is Build 3b of my final project. Two problems came up when I ran the evaluation today:
1. All 17 first judge replies failed the reply checker. Each one cited target_titles, locations and skills as the whole list, exactly as the CANDIDATE block of eval/judge_prompt_v2.txt shows it, while the checker accepts only a single entry (a rule from judge v1 that v2's wording never states). My decision is DECISIONS.md D6, and the rule is the dated amendment of 2026-12-15 at the end of tests/expected/eval_final_cases.md. Implement exactly what they say. Where they are silent, ask me before choosing.
2. tools/save_reply.py --set final fails as a plain command ("ModuleNotFoundError: No module named 'tools'"). I saved the 17 replies with PYTHONPATH=. in front of it. The tests did not catch this because they call the code in-process.

You build and test on constructed fixtures. You do NOT run the re-check on real data. I run it myself after I commit this build.

THE SEAL. Read this first. It overrides everything below.
- vault/final_heldout_ids.tsv, the two JS3 set files and the corpus postings they name are sealed. You may compute hashes. Never open, print, cat, head, grep, sort or count their contents, and never print an id, title or text of a sealed posting.
- My labels live outside the repo in ~/final-vault/. Never open, copy, hash or list that folder.
- eval/judge_replies/ holds my 17 real replies. Never open, cat, head, grep, hash or diff any file in it (SEAL.md's 2026-12-14 and 2026-12-15 clarifications). You may count its tracked files with git ls-files.
- On the real repo, run new or changed commands only in the two ways Step 3 names, both of which refuse before reading any posting or reply.
- Tests build their own fixtures in temporary directories. Never the real vault, corpus, labels or replies.
- Your report contains no posting ids, titles, posting text or reply text.
If any step would need you to read sealed content or a real reply, stop and tell me.

STEP 0. Checks before any edit. Read-only. Stop and report if any fails.
a. git log -1 --format='%h %s' -- . shows a commit whose subject starts with FINAL-CP19b.
b. git status --short . prints nothing, or only this prompt, review/build3b_recheck_prompt_2026-12-15.md, as untracked.
c. shasum -a 256 -c vault/final_heldout_ids.sha256 prints OK.
d. git ls-files eval/judge_replies | wc -l prints 34. git ls-files eval/final prints rules.tsv and judge_set.tsv only.
e. python3.13 -B -m unittest discover -s tests: record the count and result (expect 722, OK).

STEP 1. Read, then tell me your plan. Do not edit yet.
Read DECISIONS.md D6, the 2026-12-15 amendment in tests/expected/eval_final_cases.md (and the cases above it), SEAL.md's 2026-12-14 and 2026-12-15 clarifications, agent/replies.py, tools/eval_final.py, tools/prep_chat.py, tools/save_reply.py, tools/chat_common.py, tests/test_eval_final.py and review/build3_eval_report_2026-12-14.md. Then tell me in plain language:
- The import bug: why save_reply.py fails as a plain command while prep_chat.py works, and your fix. Then: how the new tests run every command in the report's run order exactly as I type it (python3.13 -B tools/..., as a separate process, no PYTHONPATH) against a fixture project, and how those tests behave outside a git repo.
- The checker rule (E6 as amended): exactly how a judge-v2 RESUME_FIELD value for target_titles, locations or skills is split and matched (one entry; or entries joined by " | ", every piece exactly an entry). What happens to commas, extra spaces, a repeated entry, an empty piece, and one piece not on the résumé. Confirm max_years_required, POSTING_FIELD citations and judge v1 are unchanged.
- The re-check command: its name; every refusal, in order (including: the reveal has already happened; the checker code, the evaluation code, the judge set, the prompt or any reply not committed and unchanged; a re-check record already exists; any retry or abstention already exists); what it reads; what it writes (create-only records beside the originals, which it never touches); what each record holds; and what it prints (counts only, never a verdict).
- How each of these treats a re-check record: judge_result, prep_chat's refusal for a position with a valid reply, save_reply --retry (when a first reply that failed on re-check may be retried), the draw, the reveal's checks (including the committed-file check), the report (E10: verdicts that came from a re-check are marked, and re-check records are listed among the inputs), plain rebuild, and rebuild --from-corpus (which must compare the current checker with the re-check record where one exists, not with the original record).
- Which existing tests, if any, would need changing. None should; if one does, ask me.
- Which new test covers which part of the amendment, and which covers the import bug.
Wait for my reply before editing.

STEP 2. Build, after my go-ahead.
1. The changes as agreed in Step 1. Every new write is create-only. The original reply files and records are never changed.
2. Tests: add them to tests/test_eval_final.py, each named after what it covers. Every existing test passes unchanged.
3. Update docstrings for changed files. Do not edit any .md file except your report.

STEP 3. Verify and report. No staging, no commit.
- Run python3.13 -B -m unittest discover -s tests and give me the last 3 lines.
- On the real repo, only these two, with no PYTHONPATH; each must refuse with a one-line refusal and no traceback:
  python3.13 -B tools/prep_chat.py 21 --set final
  python3.13 -B tools/save_reply.py 21 --set final --model x --chat y --from-file /nonexistent
  Give me the exact output of each.
- Do not run the re-check, rules, draw, reveal or rebuild on the real repo.
- Run git status --short . and give me its output.
- Write your report to review/build3b_recheck_report_2026-12-15.md: what you changed and why, file by file; a table mapping each part of the amendment and the import bug to its test; the test count before and after; the exact commands I will run next, in order (the re-check, then any retries, then the reveal), with a commit after each; anything D6 or the amendment did not cover; and what you did not check. No ids, titles, posting text or reply text anywhere.
Do not stage or commit. I run the tests myself and commit.