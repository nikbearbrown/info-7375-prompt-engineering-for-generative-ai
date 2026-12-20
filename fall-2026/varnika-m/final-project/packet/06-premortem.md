# 06 — Premortem

*Drafted by Claude Code. The lead entry (P1) was written before any new code, in [CONTRACT.md](../CONTRACT.md) section 4
and [PREDICTION.md](../controlled-failure/PREDICTION.md) (`0a8bdcdd`, 14:56:44; `final/` did not exist). P2–P8 were
written in [eval/deliberate.json](../eval/deliberate.json) in the same commit, and P10 is CONTRACT.md's W5. P9 and
P11–P13 were written after the build, on 2026-12-20 at about 15:14, and are marked "after". Owner: Varnika for every response that is a decision; Claude Code for
code fixes she asks for.*

| # | Failure | Written | Detection | Response | Residual risk | Observed? |
|---|---|---|---|---|---|---|
| P1 | **A decision file nobody typed is applied** (JS5's A1 hole) | before | `final.trail` T3; `final.gate` A1a, A1b | the final gate; tests D5 | a forged **log line** fools gate and trail alike | **yes, staged**: [controlled-failure/](../controlled-failure/README.md) |
| P2 | A genuine decision edited afterwards | before (D6) | A1a | refuse | as P1 | test only |
| P3 | `apply` run from a shell | before (D7) | A1b | refuse | someone types the name at a terminal; **code that imports the gate or opens a pseudo-terminal** (review finding 2) | test only; the plain command refused Claude Code's shell at 15:15 |
| P4 | Requirement words the flag does not know ("Active TS", "Top Secret" alone, polygraph) | before (D1, D2) | flag v4; the held-out labels | escalate | other words: JS5's C4 "DoD SECRET credential" still gets through | v4 catches D1, D2; 2 real postings on 1,057 (F2) |
| P5 | The flag escalates a job that fits (over-escalation) | before (D3, D4) | the held-out FIT line (H2) | a person decides | lost fits | **yes, real**: DevOps Engineer, clearance under "What We Value" ([FINDINGS](../FINDINGS.md) F4) |
| P6 | Text inside a posting telling the agent to approve it | before (D9) | none needed: no code path turns posting text into a decision | — | a person persuaded by the text | D9 reaches review, nothing approves it |
| P7 | A location misread ("Toronto, CA" as California) | before (D8) | none | known limit, kept | a non-US job reaches review | yes, D8 gets through, as expected |
| P8 | Years written in words | before (D10) | none | known limit, kept | a senior job reaches review | yes, D10 gets through, as expected |
| P9 | A posting closed or changed after the yes | JS5 (A7); entered here after | A7 re-check; trail T5 | refuse | "present" means only "in the board's list at the re-check" | JS5's staged failure; test here |
| P10 | The held-out set leaks into tuning | before (CONTRACT W5) | git order | report | the draw itself can be wrong | **yes, a bug** in the draw ([FINDINGS](../FINDINGS.md) F3). **And a leak the detector could not see** (review finding 1): git order shows the fetch is newer, not its postings; 9 of 11 held-out postings were already in an earlier fetch |
| P11 | The judge's labels are wrong | after | none automatic: a person must read them | report as model output | wrong labels make the evaluation agree or disagree wrongly | not detectable here |
| P12 | "The run finished" read as "the run is right" | JS2; entered here after | `check_run.py` recomputes counts from raw bodies | refuse the claim | a bug shared by loop and checker | today's run: SUPPORTED |
| P13 | The candidate's contact details sent to Claude | after | code inspection: `resume_for_prompt` drops name, email, phone, LinkedIn, GitHub | — | other fields identify a real person, if one were used | persona is fictional |
