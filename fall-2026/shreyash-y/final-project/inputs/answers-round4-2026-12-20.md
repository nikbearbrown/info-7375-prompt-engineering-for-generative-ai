# Shreyash's review of firewall v1.2, and his choice on the gaps found during it

Received in the Claude Code chat on 2026-12-20, at about 00:30 EST, after Claude Code reported four
small gaps it found while he read the v1.2 diff. Quoted exactly:

```text
V1.2 FIX REVIEW

1. Based on the reported fixes, they address what I asked for.
2. I reviewed the reported changes and compared them with my original decisions on the 13 findings.
3. I have not independently reviewed the code or run the tests myself. I am also unsure if there are other ways to bypass the secret detection.
4. Keep the 10-layer limit. Anything beyond that should be refused.
5. Approved based on the reported evidence.
6. Note both as known limits for now. Make sure they are clearly documented.

GAP ACCOUNT
Keep as drafted, subject to my final review. I want the remaining gaps to be clearly documented instead of claiming that the firewall is fully secure.
Keep the original held-out results unchanged and report the v1.2 results separately.
```

## What Claude Code does with it

- **The v1.2 fix review** is recorded as he gave it: approved on the reported evidence. His item 3
  says he had not independently reviewed the code or run the tests himself. Claude Code told him
  that the session shows these commands run from his side of the chat while he reviewed, between
  about 23:39 on 2026-12-19 and 00:30 on 2026-12-20: the full test suite (139 tests, OK), the tests
  for findings 2, 7 and 12 (5 tests, OK), the tests for findings 3 and 13 with the review-screen
  tests (4 tests, OK), and the diffs of `gate.py`, `engine.py`, `cli.py` and `dlp.py` between
  `8c41b2eb` and `91fb5531`. His words stand as written unless he changes them; his sign-off says
  what he checked.
- **The 10-layer limit stays:** URL encoding deeper than 10 layers is refused.
- **Item 6, "Note both as known limits".** His line answers line 6 of the earlier review block,
  which named two gaps: a lookalike letter in a tool's name is not named in the list under the
  call, and rule 11 searches only the first 200,000 characters of each untrusted result. Two more
  were reported to him after that block: base32 of short secrets is missed, and `dlp.py`'s opening
  comment is out of date. A third was found while reproducing them: decoded text is checked for
  only some forms of the key. Claude Code reads his choice, together with his Gap Account line
  ("I want the remaining gaps to be clearly documented instead of claiming that the firewall is
  fully secure"), as covering all of them. None is fixed. Each is documented as a known limit and
  reproduced on the code as it is. The code comments that say more than the code does are left as
  he approved them, and he is asked whether to correct them.
- **The Gap Account** is kept as drafted, subject to his final review.
- **The held-out results** stay those of v1 (`1a179567`). Results on v1.2 stay reported separately.
- **Nothing is pushed** until he gives his final approval.

## Follow-up: the code comments (known limit L6)

Asked in the Claude Code chat on 2026-12-20 at about 00:50 EST: "Should I correct the two code
comments in gate.py and dlp.py that claim more than the code does?" He answered at about 00:53 EST.
Quoted exactly:

```text
Correct the comments
```

**What Claude Code does with it:** corrects the comments named in L6, in `mcpfw/gate.py` and
`mcpfw/dlp.py`, so they say what the code does, and changes no code. A script checks that every file
in `mcpfw/` has the same code as v1.2 (`91fb5531`) apart from comments and docstrings.

## Correction: he ran the tests (2026-12-20)

Asked in the Claude Code chat on 2026-12-20 at about 15:43 EST, with the template for his sign-off:
"Did you run the tests? On December 20 you wrote that you hadn't run the tests yourself. But this
chat shows you ran the test suite and the code diff from the app's terminal during that review.
Write whatever is true. If you did run them, you can say so." He answered at about 15:45 EST.
Quoted exactly:

```text
i ran the test but i didnt record them
```

**What the chat's own record shows.** The app keeps each command he ran from its terminal, with the
time it logged the command (converted here from UTC to EST) and the output. They ran on commit
`fe56ce00` (FP-CP36): `mcpfw/` is the same as v1.2's (`91fb5531`), and its two test files differ
from v1.2's only in writing three hidden characters as escapes (`\u202e`, `\u200b`), the same
strings.

| Time (EST) | Command | Result in the record |
|---|---|---|
| 12-19 23:39:58 | `python3 -m unittest discover -s tests` | Ran 139 tests in 7.613s, OK |
| 12-19 23:46:14 | `git diff 8c41b2eb 91fb5531 -- mcpfw/gate.py` | the diff, in a pager |
| 12-20 00:21:38 | `git --no-pager diff 8c41b2eb 91fb5531 -- mcpfw/gate.py` | the diff |
| 12-20 00:22:57 | `git --no-pager diff 8c41b2eb 91fb5531 -- mcpfw/engine.py` | the diff |
| 12-20 00:24:19 | `python3 -m unittest -k test_f02 -k test_f07 -k test_f12 tests.test_contract -v` | Ran 5 tests in 0.355s, OK |
| 12-20 00:24:31 and 00:25:11 | `git --no-pager diff 8c41b2eb 91fb5531 -- mcpfw/cli.py` | the diff |
| 12-20 00:25:22 | `python3 -m unittest -k test_f03 -k test_f13 -k test_review_screen tests.test_contract -v` | Ran 4 tests in 0.049s, OK |
| 12-20 00:25:31 | `git --no-pager diff 8c41b2eb 91fb5531 -- mcpfw/dlp.py` | the diff |

**What Claude Code does with it:** his item 3 above stays as he wrote it, and this correction stands
next to it. The facts for his sign-off now say that he ran the full test suite and the tests for
findings 2, 3, 7, 12 and 13, and printed the diffs of four files. Whether he read those diffs is his
to say: the record shows they were printed, not that they were read.
