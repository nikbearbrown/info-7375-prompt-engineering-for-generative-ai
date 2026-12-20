You are working in my course repo, in this folder only:
/Users/prasadshinde/Documents/Code/info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
Run every command from that folder. Use python3.13 -B. Standard library only.

This is Build 1 of my final project: a "final" mode for the labeling viewer, and a seal check. My contract (FINAL_CONTRACT.md) and my expected outcomes (tests/expected/label_final_cases.md) were written before this build. Implement what they say. Where they are silent, ask me before choosing.

THE SEAL. Read this first. It overrides everything below.
- vault/final_heldout_ids.tsv is my final's sealed set. You may compute its SHA-256. You must never open, print, cat, head, grep, sort, count or otherwise read its contents yourself, and never print an id, title, location or text of any posting it names. Running a program that reads the files internally and prints only "ok", a count of tests, or a file name is allowed. Reading the files yourself is not.
- Never run tools/label_view.py list, show or template against this repo's real files in final mode. Only I run those.
- Tests use constructed fixtures in temporary directories, built by the tests themselves. Never the real vault or corpus.
- Your report must contain no posting ids, titles or text.
If any step would need you to read the sealed set, stop and tell me.

STEP 0. Checks before any edit. Read-only. Stop and report if any fails.
a. git log -1 --format='%h %s' -- . shows a commit whose subject starts with FINAL-CP4.
b. git status --short . prints nothing.
c. SEAL.md has a dated 2026-12-13 section authorizing me to open the final's set once, for labeling. Quote its heading line only.
d. tests/expected/label_final_cases.md exists. List its case IDs.
e. shasum -a 256 -c vault/final_heldout_ids.sha256 prints OK.
f. python3.13 -B -m unittest discover -s tests: record the count and result (expect 693, OK).

STEP 1. Read, then tell me your plan. Do not edit yet.
Read tools/label_view.py, tests/test_label_view.py, tools/seal_draw.py, tests/test_seal_draw.py, and SEAL.md sections 1 and 5 to 8 plus the new dated section. Then tell me in plain language:
- how JS3 mode works today: list, show, template, check, and every guard it runs;
- what you will add for final mode;
- whether seal_draw.py already has a way to re-derive the sets and compare them with the committed files without printing ids;
- which expected case maps to which new test.
Wait for my reply before editing.

STEP 2. Build, after my go-ahead.
1. tools/label_view.py: add --set final. Without it, the tool behaves exactly as today (JS3's v2 set). In final mode:
   - before anything else, check vault/final_heldout_ids.tsv against vault/final_heldout_ids.sha256 and refuse on mismatch. Keep every existing guard: the three set files must not overlap, and JS3's exposed set is never shown.
   - show prints what JS3 mode prints and nothing more: board key and id, then the cleaned title, location and text. No verdict, score, condition, skill match, group, rank, URL, date, department or compensation.
   - template and check use the same file format and the same verdict words as JS3 mode (FILTER.md section 5). check prints positions only, never ids, titles or verdicts.
2. tools/seal_draw.py: if it has no read-only re-derivation, add a subcommand, verify, that re-derives the final's set and both JS3 sets from the seed and the corpus, compares them byte for byte with the committed files, writes nothing, and prints only "ok" or the name of each file that differs.
3. Tests: one test per case in tests/expected/label_final_cases.md, named after its case ID, on constructed fixtures. Every existing test must still pass unchanged. If one would need changing, stop and ask me.
4. Update each changed file's docstring for the new mode. Do not edit any .md file.

STEP 3. Verify and report. No staging, no commit.
- Run python3.13 -B -m unittest discover -s tests and give me the last 3 lines.
- Run python3.13 -B tools/seal_draw.py verify on the real repo and give me its exact output.
- Run git status --short . and give me its output.
- Write your report to review/build1_labeling_report_2026-12-13.md: what you changed and why, file by file; a table mapping each case ID to its test name; the test count before and after; anything you found that my contract or expected cases did not cover; and what you did not check. No ids, titles or posting text anywhere.
Do not stage or commit. I run the tests myself and commit.