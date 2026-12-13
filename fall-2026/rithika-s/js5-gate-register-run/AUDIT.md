# AUDIT.md: audit note and Gap Account

## 1. My prediction (committed before the review, af19e3f2)

`evidence/js5/audit/PREDICTION.md`: (1) G1 is not a liveness check; (2) a weak G4 test; (3) the fingerprint
covers build time. I did not expect the reviewer to find a way for a changed proposal to pass.

## 2. The reviewer

Claude Code CLI 2.1.332, run as `claude -p` on 2026-12-13 22:09 UTC with read-only tools
(`--allowedTools Read,Glob,Grep --disallowedTools Edit,Write,Bash`). Prompt: `evidence/js5/audit/review-prompt.md`.
Output exactly as received: `evidence/js5/audit/review-claude-code-20261213T220933Z.md` (commit 4764cd4d). `git status` after the run showed only the two new
audit files, so the reviewer changed nothing. Its first lines report that my `~/.claude/settings.json` did not
load (`attribution.sessionUrl` is a string, not a boolean); the read-only limits came from the command-line
flags, not from settings, so they still applied.

## 3. Findings, each judged by me

Claude (claude.ai chat) laid out the evidence for and against each finding; the verdict in each row is mine.

| # | Finding | Reviewer severity | My verdict | Why |
|---|---|---|---|---|
| 1 | Gate trusts the proposal file's stored pre-screen and budget fields | high | **genuine** | check_approval never rebuilds the proposal from source_raw; the fingerprint detects change after approval, not a forged file before it. Not fixed; listed as Not checked. |
| 2 | Approver identity is a typed string; scripted approvals bypass js5.approve | high | **genuine** | approver identity is an unauthenticated string and --confirm is computable. The controlled-failure script hardcoded the recovery reason, which Claude drafted and I adopted; RESULT.md now says so. |
| 3 | Eval expected outcomes come from the rules being tested | high | **genuine** | 10 expected outcomes are rule outputs and the 7 ESCALATEs follow the G2 rule, so C2 shows the code follows the written rules, not that a person agreed. C2 reworded; APPROVAL.md section 11 notes it. |
| 4 | Agreement compares outcomes only; G1 and G2-REFUSE never run in the eval | medium | **genuine** | in the full pipeline the filter refuses the dead, London and Kuwait postings first, so G1 and G2-REFUSE are covered only by unit tests (T8, G2 tests), not by the eval. |
| 5 | Liveness re-fetch and DEFER-on-failure described but not built | medium | **genuine** | APPROVAL.md describes a live re-fetch and DEFER-on-failure that were never built; G1 is snapshot membership. This was my predicted finding 1. APPROVAL.md section 11 records the gap. |
| 6 | REGISTER cites a pause smoke check with no saved record | medium | **genuine** | the verifier pause check ran on Dec 8 in Claude Code's scratchpad and was never saved. Re-run and saved as evidence/js5/pause-check-verifier.txt; REGISTER.md now cites it and the exact eval file. |
| 7 | Fingerprint does not cover the gate rules | medium | **genuine** | the fingerprint covers the proposal, not config/gate.json, so tightening a rule does not void an existing approval. Not fixed; listed as Not checked. |
| 8 | Fingerprint tests would pass if content were ignored; zero approves reads APPROVED | low | **genuine** | T2 edits the built dict; no test changes raw content or updated_at and rebuilds; an approval with zero approves reports outcome APPROVED. Low severity; not fixed. |

Genuine: 8 of 8. False positive: 0 of 8.

## 4. Prediction vs findings

- My predicted finding 1 (G1 is not liveness) appeared as finding 5, rated medium, not the most serious.
- My predicted findings 2 (weak G4 test) and 3 (fingerprint covers build time) were not raised.
- The reviewer found three high-severity problems I did not predict: a forged proposal file (1), approver
  identity (2), and an evaluation that measures the rules against themselves (3). My prediction looked at
  the code paths I had already worried about; the reviewer looked at what the claims in my documents rest on.

## 5. What I changed because of this review (2026-12-13)

- Finding 6: re-ran the verifier with `config/PAUSE` present and saved it (`evidence/js5/pause-check-verifier.txt`);
  REGISTER.md now cites that file and the exact eval run file.
- Finding 2: correction appended to `evidence/js5/controlled-failure/RESULT.md`.
- Findings 1, 3, 5, 7: recorded in APPROVAL.md section 11 as known gaps; not fixed in code before the deadline.
- Finding 3: claim C2 reworded in `claims/claims.json` and CLAIMS.md to say what it shows.

## 6. Gap Account: what a reviewer of this kind could never reach

This reviewer is Claude Code: the same model family that wrote the gate code, reading only the files in this
folder, with no shell. Because of that it could never reach:

1. **Whether I actually read anything.** It can see that a file says "reviewed by Rithika", not whether I
   read the postings, the resume, or the run output. Every human-review claim here is outside its reach.
   (It did see that a script, not a person, wrote one of them: finding 2.)
2. **The real world behind the files.** It cannot know whether a posting is still live, whether an employer
   would sponsor in practice, or whether a "Boston, MA" posting means on-site. It can only compare text to text.
3. **What Priya would decide.** She is fictional; whether she would relocate is not in any file, so the 7
   ESCALATE outcomes can be checked for consistency, never for being right.
4. **Blind spots it shares with the builder.** It is one more opinion from the same model family that wrote
   `js5/`, not an independent one. Mistakes that model tends to make in both writing and reading code would
   pass both times.
5. **Behaviour it was not allowed to run.** With no Bash it could not run a mutation (break the code and watch
   the tests), so finding 8 is an argument from reading, not a demonstration.
6. **The conversations where decisions were made.** The Claude chat and Claude Code sessions are not in the
   repo (REGISTER.md: transcripts stay on my machine), so it cannot tell which wording or decision came from
   me and which from Claude, except where SOURCES.md and commit messages say so.
