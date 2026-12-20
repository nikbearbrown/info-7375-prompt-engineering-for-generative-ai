# Responses to the two plan reviews

Both reviews read the plan before any DryRun code existed. Review 1 (`review-1-claude.md`, a fresh Claude Code subagent) read v0.1 (commit `76a494d`). Review 2 (`review-2-chatgpt.md`, ChatGPT, pasted by Pavithra) read v0.1 plus A1–A12. At Pavithra's request, Claude Code judged each point; the amendments in `PLAN.md` section 10 carry the fixes.

The exact plan each reviewer read is kept here, byte for byte:
- `PLAN-v0.1-as-reviewed-by-claude.md`: SHA-256 `d27ed7b13d8d…`, the same as `PLAN.md` in commit `76a494d`.
- `PLAN-as-reviewed-by-chatgpt.md`: SHA-256 `76c8830e7568fabae04fec40dbf7b7ef07358f07c71bd406732a34c41a9e4bcc`, the hash named in `review-2-chatgpt.md`. This is v0.1 plus A1–A12. It was sent to ChatGPT in the review kit and never committed on its own; the copy was taken from that kit (`FinalProject-plan-review.zip`) on 2026-12-17.
Both reviews read `GATE.md` with SHA-256 `a37a4fbe4476…`, which is unchanged since `76a494d`. *Corrected 2026-12-19 (review 4):* no longer true. On 2026-12-19 `GATE.md` got a dated note saying ChatGPT had suggested answers before I wrote mine (review 3, finding 5), so its hash changed. My answers in it did not change.

Verdicts: **genuine** (a real defect, fixed), **partly** (real, fixed in a smaller way, or fixed with a stated limit), **already handled**, **false positive** (checked and not true here), **kept against advice** (Pavithra's decision).

## Review 1 (Claude Code subagent)

| # | Point | Verdict | Where |
|---|---|---|---|
| 1 | Automatic retry breaks GATE §4 | genuine | A1 |
| 2 | What apply executes is undefined | genuine | A2 (replay; Pavithra accepted Claude Code's recommendation) |
| 3 | Post-apply check shares code with compare | genuine | A3 |
| 4 | Diff and scoring rules undefined | genuine | A4, `cases/SCORING.md` |
| 5 | mtimes lost in a fresh clone; the clock | genuine | A5 (fixtures were already specs, built at run time; boundary margins added) |
| 6 | Policy checks a different string from what runs | genuine | A6 (no shell; Python glob expansion) |
| 7 | find / tar rules bypassable | genuine | A6 (program + flag allow-list) |
| 8 | Root as target; symlinks in copy | genuine | A6 |
| 9 | Fingerprint does not cover what was seen; escapes | genuine | A7, A18 |
| 10 | Exit status not recorded | genuine | A8 |
| 11 | Synthetic-only not enforced; L4 conflicts | partly | A9, A17. L4 kept (Pavithra: build the full project) but limited to synthetic workspaces |
| 12 | Metrics do not match the gate | genuine | `cases/SCORING.md` section 4 |
| 13 | Held-out leakage; who labels | genuine | A10, A19 |
| 14 | Gate §3 case, sandbox-layer tests, injection outcome | genuine | A10, X01, `tests/test_sandbox_docker.py` |
| 15 | Controlled failure undecided | genuine | A11 |
| 16 | Cut L4, L5, Ollama | kept against advice | A12 (Pavithra: full project; replanning trigger Dec 19 14:00) |
| 17 | Plan lacks evidence per step, triggers, packet map | partly | A12 trigger, A20, `packet/plan.md` |
| 18 | Budget numbers unmeasured; REPEAT normalisation | genuine | A12, A15 |
| 19 | Moving image tag; Docker prerequisite | genuine | A12 |

## Review 2 (ChatGPT)

| # | Point | Verdict | Where |
|---|---|---|---|
| — | Gate wording matches ChatGPT's suggestions | disputed | Pavithra changed the answers before pasting; SOURCES.md records the ChatGPT use |
| 1 | X11: more than asked reaches the gate | genuine | A13 |
| 2 | X10 unreachable after A1 | genuine | A19 |
| 3 | Marker cannot prove synthetic | genuine | A17 |
| 4 | Fingerprint incomplete | genuine | A18 |
| 5 | `~` refusal blocks `*~` backups (H03) | genuine | A16 |
| 6 | Content of moved and compressed files unchecked | genuine | A14 |
| 7 | mkdir then mv needs two commands | genuine | A15 |
| 8 | Held-out visible to the implementer | partly | A19 (stated limit; optional late cases) |
| 9 | Too ambitious | already handled | A12 |
| 10 | Six pre-build documents missing | genuine | A20, `packet/` |
| X12 | Non-zero exit might stop it first | false positive | Checked in the sandbox 2026-12-17: exit 0 (A20) |
