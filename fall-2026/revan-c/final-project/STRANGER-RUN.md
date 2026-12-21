# STRANGER-RUN

> **Summary.** No human stranger has run Reminx yet. This file records two tests from a clean clone
> in the original rehearsal. Both tests were done by Claude (an AI
> agent), not by a person who did not build the project. Neither is reported as a stranger run.

## 1. Human stranger run

**Not done** as of 2026-12-20.

I could not get an outside tester before the deadline. Only AI-operated clean-clone checks are documented. I have no independent [tester form](docs/final-project/stranger-run-form.md) or personal clean-clone run to report.

## 2. AI rehearsal with the tester form (Claude, 2026-12-20)

The owner asked a separate Claude agent to follow the [tester form](docs/final-project/stranger-run-form.md)
as a tester would. Its filled-in form is saved unchanged: [AI rehearsal form](docs/final-project/stranger-run-form-ai-rehearsal.md).

| Item | Record |
|---|---|
| Who | Claude (Opus 5.5), an AI agent. It labeled its own copy "AI rehearsal, not a stranger run". |
| Independence | Partial. It says it did not help build Reminx and read only the form, the README and `git log`. It ran in the owner's Claude session on the owner's computer, so it could see the commit messages and the file list. |
| When | 2026-12-20, 14:57 to about 15:06 US Eastern |
| Machine | Apple M5, macOS 26.3; git 2.50.1; uv 0.13.17 (Homebrew), already installed; Python 3.12 from Homebrew already installed |
| Commit | Fresh clone from GitHub, `c73d2d3`. The commit blank in the form was empty, so it used the newest commit. |
| Cache | Empty uv cache (packages downloaded) |

### What it did, and the results

| Step | Result (copied from its form) |
|---|---|
| 1–3. Tools, clone | git and uv already installed; clone OK; `c73d2d3 Pin agent Python to 3.12 and add the stranger-run tester form` |
| 4. Read the README | Understood the steps. Found three unclear points (findings A1–A3 below). |
| 5. Setup and tests | `Python 3.12.14`; `268 passed in 3.43s`; no errors |
| 6. Demo, typed by hand | `approve`: "Alert saved", outcome `preview`, "dry run: nothing was sent". `refuse`: "Refused. Nothing was saved." `defer`: "Deferred. Nothing was saved. …" All as expected. |
| 7. Failure test | Without protection: `117.49` and `0.13` flagged. With protection: one repair, "nothing flagged", `status: repaired`. As expected. |
| 8. Website | **Not done.** The agent could not control a browser. It did not call the chat API directly, because that skips the Review request screen and costs money. |
| 9. Cleanup | Temporary clone deleted |

### Where it was unsure (its words, shortened)

- "Keep `ingestion/src/config.ts` for the quote amount test": it did not know what to do with that sentence.
- After `approve`, it was not sure whether "preview" means success or failure.
- In step 7: "91,779.25 − 91,661.76 = 117.49, so the 'made-up' number is correct arithmetic. A new person can think: 'why is a correct number a failure?'"

## 3. Clean-clone test by Claude in the owner's session (2026-12-20)

Done before the tester form existed, from a local clone of commit `843ed1b`, with an empty uv cache and
an empty uv Python folder (`UV_PYTHON_PREFERENCE=only-managed`), and no `agent/.env`.

| Command (in `agent/`) | Result |
|---|---|
| `uv sync --locked` | Downloaded Python and the packages |
| `uv run --locked python --version` | **Python 3.15.3**, although both READMEs say 3.12 (finding F1) |
| `uv run --locked pytest -q` | 268 passed |
| demo with `approve`, `refuse`, `defer`, and with no input | Expected messages; no input gave "No approval, so no alert and no message." |
| both controlled-failure commands | Same results as in section 2 |
| `uv run --locked --python 3.12 pytest -q` | Python 3.12.16; 268 passed |

After the fix in commit `c73d2d3`, a new clone with a new empty cache downloaded only Python 3.12.16, and 268 tests passed.

## 4. Findings and changes

| # | Finding | Source | Change |
|---|---|---|---|
| F1 | uv picked Python 3.15.3 on a machine without Python 3.12; the READMEs say 3.12 | section 3 | **Changed** in `c73d2d3`: `agent/.python-version` pins 3.12. Re-tested. |
| A1 | The README says "Use … Python 3.12"; a new person can think they must install it. It does not say that uv installs it. | section 2 | **Changed** in `d7475e9`: "You do not need to install Python: uv downloads Python 3.12" |
| A2 | The README does not show `git clone` and `cd reminx` | section 2 | **Changed** in `d7475e9`: both lines added before `cd agent` |
| A3 | "Keep `ingestion/src/config.ts` for the quote amount test" is unclear to a new person | section 2 | **Changed** in `d7475e9`: "Clone the whole repository … one agent test reads a file in `ingestion/`" |
| A4 | "preview" after `approve` is unclear; the message template shows `{recipient_amount}` placeholders that look like a bug | section 2 | **Changed** in `d7475e9`: the README explains both. The demo output itself is not changed (owner decision). |
| A5 | The form calls the flagged number "made up", but it is correct arithmetic that is not in the data | section 2 | **Changed** in `d7475e9`, in the form and in the README text before the failure commands |
| A6 | The commit blank in the form was empty | section 2 | Owner: give the commit in the message to the tester |

Re-test after `d7475e9`: Claude ran the new README command block from a fresh GitHub clone (commit `3a907d8`, same
commands) with an empty uv cache on 2026-12-20: `uv sync --locked` succeeded, 268 tests passed, and the demo ran.
This re-test checked the commands, not whether the new wording is clearer for a person.

## 5. What these tests cannot show

- Whether a **person** who does not know the project can follow the README. Both testers were AI agents with terminal skill, on the owner's computer.
- The website: the Review request screen, Refuse and Defer in the browser, and the answers. Not tested by either run.
- Installing uv (step 2 of the form) and the Python download on a machine without Python 3.12, in the AI rehearsal. The download was shown only in section 3.
- Linux, Windows or an Intel Mac.
- The paid chat, the evals with a model, and Telegram delivery.


## 6. Final packaging check

Codex cloned the full project at `4064583` on the same Mac with local dependency caches. It exercised all three seeded decisions and both scripted failure paths and ran all four suites. It repeated the agent and ingestion checks on the course export. See [commands and outputs](docs/final-project/evidence/README.md). This automated check cannot establish that an outside reader understood the instructions.
