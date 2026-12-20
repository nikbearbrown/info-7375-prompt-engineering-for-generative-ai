## Stranger Run — December 20, 2026

Stranger: Classmate (name used with permission)
Date: December 20, 2026
Machine: MacBook Air, Python 3.15.3 (Homebrew), fresh unzip

Commands run:
  python3 -m venv ~/sr-test-venv
  source ~/sr-test-venv/bin/activate
  python -m pip install pytest certifi
  pytest
  python3 -m agent.loop

Results:
  pytest: 191 passed in 2.31s (pytest 9.2.0) ✓
  loop: finished, queue empty, 0 HTTP requests ✓
  eval_seeded: approve as expected ✓
  eval_changed: refused_by_gate Rule 1 as expected ✓

What went wrong / was confusing:
1. README says "cd final_project" but ZIP unzips to
   Sathiyamurthy_Sreevarshan_INFO7375_FinalProject/
2. python3 -m pip install failed on Homebrew Python (PEP 668).
   Fix: use a venv (commands above)
3. Loop prints raw JSON — "defer, no proposal file" looks like
   failure without context. A one-line explanation would help.

What I changed in README:
- Fixed cd command to match actual ZIP folder name
- Added venv instructions for Homebrew Python

Python 3.15.3 worked despite README saying tested on 3.13.