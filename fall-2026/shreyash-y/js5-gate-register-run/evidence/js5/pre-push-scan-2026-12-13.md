# Pre-push check for credentials and private data, 2026-12-13 19:57 EST (Claude Code, on Shreyash's push decision)

Scope: every file git tracks in this folder (642 files), searched with git grep.

- Documents, images, archives, databases, caches (.pdf .docx .png .zip .db .pyc __pycache__ .env .DS_Store): 0 files
- Email addresses other than example.com / example.invalid: accommodations@hioscar.com accommodations@palantir.com api.lever.co@evil.example.com (a hostile URL used by the JS2 policy tests, example.com) security@linear.app (employers' public accommodation addresses inside the saved postings)
- Shreyash's real email or school domain: 0 files
- Credential patterns (API keys, tokens, private keys, passwords) outside posting text and tests: evidence/smoke-run-1/report.json evidence/smoke-run-1/report.md — both are inherited JS4 smoke-run reports, and the match is the phrase "work authorization:" in a check result, not a credential. **No credential found.**
- Phone numbers other than the fictional 555 number: 0
- Absolute local paths (/Users/shreyashyadav/...): in 10 files, all captured command output or JS4 run-info files already public in JS4 (they show the Mac's user name, which is his name, already in the folder path)
- Claude transcripts: none in the folder (only mentions of where they are kept)
- Real résumé, contacts, real tracker: none (no such files; the only persona is Alex Morgan, fictional)

**Result:** nothing sensitive, no credentials, no private data beyond Shreyash's name, his typed decision reason and his answers, which he chose to keep (19:39 EST) and approved pushing (19:56 EST, `inputs/answers-round2-2026-12-13.md`).

## Second scan, 2026-12-13 22:04 EST, before the final commit (Shreyash's condition: "after the final checks and privacy scan")

Scope: the staged final tree (git grep --cached).

- Shreyash's past grade or the TA's deduction: **none left** (searched for the grade's number and the deduction's wording; the search terms are not
  repeated here, because they would repeat the grade). Both
  grade reports now carry redaction notes. The unredacted text is still in git history (`d3c13b9`), and he chose not to have
  the history rewritten.
- Real email or school domain: none.
- Credential patterns outside the tests, `data/` and `runs/`: none.
- Absolute local paths in files changed since `d356a39`: none.
- Phone numbers other than the fictional 555 number: none.

## Third scan, before the final commit after the Frictional move

- The second scan's own line had listed the grade's number among its search terms. That line is reworded, and the
  number is in no file of the final version. The older wording stays in git history (`ccb8724`).
- Past grade or deduction, real email or school domain, credentials outside the tests, `data/` and `runs/`: none.
