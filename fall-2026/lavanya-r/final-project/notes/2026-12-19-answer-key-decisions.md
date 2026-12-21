# Answer-key decisions before sealing

**Lavanya R · written 2026-12-19, before any fixture was run and before the held-out set was sealed.** Saved unchanged.

1. Row 17
Change row 17. Make it the incorrect config path case so it matches the professor’s test B. Keep the expected verdict fail.
2. Row 5
Keep warning as the expected verdict. If the tool returns pass, record it as a missed warning. Add DeprecationWarning during the reviewed recovery.
3. Lines to flag
Row	Line	Reason
1	12	Command needs the missing config file.
4	12	Wrong filename in the command.
5	12	Command produces the deprecation warning.
6	12	Command needs the missing settings file.
7	8	Placeholder repository URL.
8	12	Command imports an uninstalled dependency.
9	12	Wrong entry point.
10	8	Command requires an unmentioned Python version.
16	13	Package installation encounters the outage.
17	13	Replace with the incorrect config path command.
19	12	Command never produces the result promised on line 15.
20	12	Runner cannot execute sudo.
4. False alarms
Count fail and blocked on working fixtures as false alarms. Count warning only if the output contains no valid warning signal.
5. Pip warnings
Change rows 3 and 13 to warning if the actual pip output contains WARNING. Both projects still work. Record the expectation change before sealing the answer key.
6. Approval and privacy
- a. Yes. Only the changed fixture needs re-approval if the other fixtures and their settings remain identical.
- b. Yes. The verdict must match the answer key and identify the correct flagged line.
- c. Redact. Replace the Mac username with USER in the saved evidence before committing it.
