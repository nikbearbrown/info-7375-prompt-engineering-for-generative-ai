# SOURCES.md: what came from where

## Claude, by interface and date (named per the course AI policy)

| Contribution | Who | Date | What I did with it |
|---|---|---|---|
| APPROVAL.md sections 1-9 draft, config/gate.json, config/owners.json | Claude (claude.ai chat) | 2026-12-06 to 12-08 | Read, corrected (G2/G4 to the profile, a65005e3), committed |
| APPROVAL.md section 10 items 1-11 | my answers to Claude Code's questions, worded with Claude (claude.ai) | 2026-12-08 | Decided each; committed before the matching code |
| prompts/js5-build-gate.md (build prompt) | Claude (claude.ai) | 2026-12-08 | Committed before sending (201b428c) |
| tests/test_js5_gate.py, js5/, checks/verify_approval.py, tools/run_eval.py | Claude Code | 2026-12-08 | Reviewed diffs, checked removed test lines were setup only, ran suites myself |
| The 7 fit labels in eval/EVAL_SET.json | drafted by Claude (claude.ai) | 2026-12-08 | Reviewed 2026-12-13; kept 5, changed 2 after checking resume dates |
| tools/score_board.py, tools/eval_candidates.py, probes | Claude (claude.ai) | 2026-12-06 to 12-08 | Ran them; outputs in evidence/js5/ |
| tools/controlled_failure.py, PREDICTION.md, RESULT.md | Claude (claude.ai) | 2026-12-13 | Adopted the prediction before the run; the recovery reason was Claude's wording (RESULT.md correction) |
| REGISTER.md (inventory generated from files) | Claude (claude.ai) | 2026-12-13 | Read and committed |
| claims/claims.json, tools/check_claims.py, CLAIMS.md | Claude (claude.ai) | 2026-12-13 | Ran before and after removing the orphan claim |
| packet/, tools/check_links.py, DECISION.md | Claude (claude.ai) | 2026-12-13 | Chose the decision (narrow); ran the checker and its negative run |
| Audit review | Claude Code CLI 2.1.332, `claude -p`, read-only tools | 2026-12-13 22:09 UTC | Saved exactly as received; I judged every finding |
| AUDIT.md, README.md, FRICTIONAL.md drafts | Claude (claude.ai) | 2026-12-13 | Read, edited where needed, committed |

All Claude responses quoted in evidence/ are responses I actually received, with their dates.

## Other sources

- Persona files `data/profile.example.yml`, `data/resume.example.json`: my repo `rithika-sr/the-reallocation-engine`
  (example persona Priya Nair, fictional).
- Job data: public Greenhouse (`boards-api.greenhouse.io`) and Ashby (`api.ashbyhq.com`) job-board APIs.
- Earlier layers JS1-JS4 (my own work, with their own SOURCES in `js4-inherited/` and `js2-inherited/`).
- Course brief and week 15 page: `assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md`,
  `assignments/15-supervised-capstone.md`.
- Collaborators: none.
