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
