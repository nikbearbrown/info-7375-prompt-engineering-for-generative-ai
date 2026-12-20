# Tuning 2 and the reviewed recovery (dev set only)

- **When:** 2026-12-19, after the approved dev-and-failure run `out/dev-2026-12-19-b` (code `24a2fa2b`). The held-out set stayed sealed: `python3 -m checker.seal check` reported it unchanged (25 files) before and after every change below.
- **Decision:** Lavanya R, [notes/2026-12-19-recovery-and-d04-decisions.md](../../notes/2026-12-19-recovery-and-d04-decisions.md). Code and prompt text written by Claude to that decision.

## A. Recovery: three approved signals (items 1 and 2)

Added to `ADDITIONS` in `checker/signals.py`, each with its date and the receipt that showed the need:

| Signal | List | Receipt that showed the need |
|---|---|---|
| `Temporary failure in name resolution` | network | f16 outage (`out/dev-2026-12-19-b/f16-greeter-a/receipts/step-01.json`) |
| `Failed to establish a new connection` | network | same f16 receipt |
| `DeprecationWarning` | warning | d05 formatter (`out/dev-2026-12-19-b/d05-formatter/receipts/step-01.json`) |

Tests written first: `tests/test_signal_additions.py`; 3 of 6 failed before the change ([before](../test-runs/2026-12-19-signal-additions-tests-before-code.txt)).

## B. d04 fix: the judge sees the file list (item 3)

- When a step fails, the sandbox lists the project's files (relative paths, at most 200) and the current directory, inside the container. Claude's judge prompt gets both. The reply may add `paths`: files it relies on. The code checks every cited path is in the list; if one is not, the citation failed and the step is **blocked**.
- That last rule was Claude's reading of Lavanya R's draft-4 rule; Lavanya R confirmed it on 2026-12-20 for files Claude claims exist, adding that a missing path quoted from the README can still be fail ([notes/2026-12-20-path-rule-freeze-audit-predictions.md](../../notes/2026-12-20-path-rule-freeze-audit-predictions.md), item 1). The code matches: `paths` holds only files Claude says are in the list; a missing file named in the quote is not a `paths` entry.
- The gate screen now states this data flow under permissions, so any earlier approval no longer matches.
- Tests written first: `tests/test_file_listing.py`; 11 of 12 failed before the code ([before](../test-runs/2026-12-19-file-listing-tests-before-code.txt)). After all changes: 126 tests OK ([after](../test-runs/2026-12-19-tests-after-recovery-and-d04-fix.txt)).

Change to `checker/prompts/judge.txt`:

```diff
@@ -14,11 +14,17 @@ Output of the command (stdout, then stderr):
 {{OUTPUT}}
 OUTPUT>>>
 
+The working directory when the command ran: {{CWD}}
+Files in the project folder when the step failed (paths relative to the project folder):
+<<<FILES
+{{FILES}}
+FILES>>>
+
 The README around that line:
 <<<README
 {{CONTEXT}}
 README>>>
 
 Reply with exactly one JSON object and nothing else:
-{"verdict": "fail" or "blocked", "readme_line": {{LINE}}, "quote": "<one line copied exactly from the output above that shows the cause>", "reason": "<one sentence>"}
-The quote must be copied character for character from the output. If no line in the output shows the cause, answer blocked.
+{"verdict": "fail" or "blocked", "readme_line": {{LINE}}, "quote": "<one line copied exactly from the output above that shows the cause>", "reason": "<one sentence>", "paths": [<paths from the file list above that your reason depends on, copied exactly; [] if none>]}
+The quote must be copied character for character from the output. Each path must be copied character for character from the file list. If no line in the output shows the cause, answer blocked.
```

- **Not checked:** whether the file list helps beyond d04; the held-out set has one fixture of the same kind (row 9), which Lavanya R and Claude both knew about when choosing this fix. That knowledge is a limit on how independent the held-out result for row 9 is, and belongs in the audit note.
