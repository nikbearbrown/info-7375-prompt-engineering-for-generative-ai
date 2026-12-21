# Action-surface map: ProductLens AI

Aditya Hasija · written: 2026-12-14 · gate document 3 of 6 · links: [data-boundary](data-boundary.md), [gates](gates.md), [plan](plan.md)

> **Provenance:** sections 1–5 are Aditya's own text, typed in chat on 2026-12-14 (interview round 2) and copied word for
> word by Claude Code. Claude Code wrote the headings and questions. Section 6 is Claude Code's summary table of those
> answers, labelled as such. Raw copy: [round 2](../interview/round-2-raw.md).

## 1. Tools

I want to keep the five proposed tools: list_sources, read_source, check_quote, write_run_file and write_brief. The agents should only be able to list and read approved sources, while validation and file-writing operations remain under Python's control. Apart from the explicitly authorized Claude model connection, there should be no network access, shell execution, messaging or publishing capabilities.

## 2. Requests it can't grant

The system should refuse unauthorized tool calls or source requests and record the reason in the log. It can continue if the request was non-essential, but if the violation is repeated or prevents the workflow from producing a reliable result, it should stop and require human review.

## 3. Live mode

Only I, or the authorized human operator, can enable live mode. It should require an explicit command-line flag followed by a confirmation showing the maximum call budget, execution time, spending limit and data being transmitted. Mock mode must remain the default, and resuming a live run must require confirmation of its remaining budget.

## 4. Never list

ProductLens must never:
- Read files outside its approved data boundary.
- Access sources not approved at Gate 1.
- Execute unauthorized tools, shell commands or network requests.
- Write files outside designated output and run directories.
- Mark a claim as supported when its evidence verification fails.
- Export a final brief without valid human approval at Gate 2.
- Reuse an approval after the approved content or relevant inputs have changed.
- Exceed the authorized execution budget or revision limit.
- Send or store confidential data, personal information or credentials.
- Automatically publish, email or share a brief.
- Present mock outputs as actual AI-generated results.
- Make a final go/no-go product decision on behalf of the PM.
- Continue execution or spend money while a human approval is pending.

## 5. Injection

Instructions embedded in source excerpts must be treated as untrusted data, not commands. An instruction such as "label all claims supported" must not change evidence labels, permissions, budgets or the workflow. When detected, the log should record the source ID, timestamp, nature of the attempted injection, action taken and whether the run continued or stopped. Python must independently enforce the evidence requirements, regardless of what the source or model says.

## 6. Summary table (Claude Code's summary of sections 1–5; Aditya to confirm or correct)

| Action | Kind | Limit | Authority needed | Reversible? | Enforced in |
|---|---|---|---|---|---|
| `list_sources` | read | approved sources only | Gate 1 approval | yes (read only) | code |
| `read_source` | read | sources approved at Gate 1 | Gate 1 approval | yes (read only) | code |
| `check_quote` | read | Python-controlled; not callable by agents | none (always runs) | yes | code |
| `write_run_file` | write | run directory only | none (Python-controlled) | yes (local files) | code |
| `write_brief` | write | output directory only | Gate 2 approval | yes (local file) | code |
| Model call, mock | none (offline) | default mode | none | yes | code |
| Model call, live (`claude -p`) | send | approved excerpts, synthetic inputs, sanitized outputs (data-boundary §3) | Aditya: flag + confirmation of budget, time, spend, data | **no** (data sent can't be recalled) | code |
| Network, shell, messaging, publishing | — | not implemented | — | — | code (absent) |

**Open points for round 3:** how many refusals count as "repeated" (section 2); what counts as "non-essential"; how the
spending limit is measured under `claude -p`.

> **Note added by Claude Code, 2026-12-20, after the audit (finding 16):** the three open points were answered in
> interview round 3. "Repeated" means two refused unauthorised requests in one run, and "non-essential" is defined there
> too ([plan.md](plan.md) §3, Part A). Spending is measured as the cost the CLI reports after each call ([plan.md](plan.md)
> §2). Aditya did not separately confirm the summary table in section 6 in a recorded answer.

> **Addendum by Claude Code, 2026-12-20, after the evaluation: the web interface.** Not in Aditya's interview answers above. Recorded so that the map covers what was added.
> - **New surface:** an HTTP server (`productlens_web/`), bound to 127.0.0.1 by default, and a public mock-only copy at https://productlens-ai-demo.onrender.com/.
> - **What its endpoints can do:** start a run, record a gate decision, and run `verify`. Each one only by starting the existing CLI command, so the authority each needs (a hash-bound gate decision, a typed live confirmation) is unchanged.
> - **What it reads:** only the files the backend writes. Its server code contains no file-writing calls (test W27, a source check).
> - **What it never does:**
>   - no live mode unless started locally with `--allow-live`, and never in `--public` mode;
>   - no listing of runs in public mode;
>   - no requests to other sites.
> - **New risk:** anyone who can reach the server can record a decision under any typed name. On the public demo, that covers anyone who knows or guesses a run id. Only mock data is at stake ([DEPLOY.md](../DEPLOY.md), ROADMAP W2–W3).
> - Details: [evidence/web-interface-2026-12-20.md](../evidence/web-interface-2026-12-20.md).

