# The brief of checker helper 2-update-to-1.1, word for word

Subagent aec190a358ec0d8e3, 2026-12-07T22:47:59.071Z to 2026-12-07T23:03:16.601Z (UTC). Its first message, exactly as sent, with the repo path shown as `<repo>` and the home folder as `~`.

````text
You are updating an INDEPENDENT checker so it matches a newly approved spec. Repo: <repo> (Python 3.9+, stdlib only, unittest).

INDEPENDENCE RULE (the whole point): read ONLY these files: APPROVAL.md (the spec, version 1.1, committed), tools/check_approval.py (the checker, written earlier from APPROVAL.md's older wording), tests/test_check_approval.py (its tests). Do NOT open, grep or import anything under job_agent/, tests/test_approval*.py, tools/mutants.py, or js5/attack/. Do not look at git history or diffs of those. The checker must keep importing nothing from job_agent/.

Task: bring tools/check_approval.py and tests/test_check_approval.py up to APPROVAL.md 1.1. The checker's own docstring says what it checks (Section 8, "The independent check"). Read APPROVAL.md in full, then change what 1.1 changed. Known differences (not necessarily complete; the spec is the authority):
- Postings now have exactly NINE keys, the ninth is location_facts (see Section 2's field table: Ashby address country/region/locality, Lever country, workplace_type). The checker currently expects 8 keys, and its rebuild of postings from raw saved answers must now produce location_facts too.
- Section 2 canonical form: the exact whitespace set (str.split semantics), keys normalized, code-point sort, NFC posting keys, duplicate keys refused in every JSON file, not-UTF-8/not-JSON refused.
- Section 2 exact tag handling (the 5 steps with regexes), Lever allLocations read only when it is a list, employment mapping any-case and trimmed, missing values / unverified boards, lone surrogates to U+FFFD.
- The proposal's action, target, effects, rollback, queue folder are fixed values; the id comes from created_at and the folder name must equal the id; scope is exactly the postings' boards with answers_from; lowercase board names; filter_version source.
- Section 3: review.json holds exactly 4 keys equal to the decision's; exact approver and confirmation; escalated_to only on escalations; 64 lowercase hex; reasons need a letter or digit; ASCII-digit real times.
- Section 4 steps 6 to 11 (records belong together, later decision wins, queue tracing, fresh fetch rules incl. -2/-3 run folders, expiry, closing; no queue version when nothing approved; "unwritten"); closed.json fields for use and cancel; queue keys (previous as a file name, added in proposal order, postings exactly as in proposal.json, queue_file as a name).
- Section 5 revocation keys. Section 9's known gaps are NOT bugs to flag: a queued posting is never re-checked; inline tags are dropped.
Only implement what falls inside the checker's job as its docstring and Section 8 define it; update the docstring where its wording is now stale (e.g. "Section 4 steps 1 to 5"). Keep exit codes 0/1/2 semantics. Keep lines at most 120 characters. No em dashes in comments or docstrings.

Update tests: fix fixtures to nine keys, and add tests for each new rule you implemented (a pass case and a fail case each where sensible). Run: cd to the repo and `python3 -m unittest tests.test_check_approval -v` until it passes. Also run `python3 -m unittest discover -s tests 2>&1 | tail -3` to confirm nothing else broke (do not edit other files).

Do not commit, do not touch git. Edit only tools/check_approval.py and tests/test_check_approval.py.

Report back: (1) a list of every rule you added or changed in the checker, each with the APPROVAL.md section it comes from; (2) any place where APPROVAL.md 1.1 was unclear or self-contradictory, quoting the text and saying which reading you chose; (3) the final test counts.
````
