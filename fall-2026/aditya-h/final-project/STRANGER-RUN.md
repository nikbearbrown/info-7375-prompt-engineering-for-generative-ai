# Stranger run: ProductLens AI

Aditya Hasija · INFO 7375 final project · links: [README](README.md), [artifact](packet/artifact.md), [exported briefs](evidence/stranger-run-2026-12-20/)

**Sources for this page:**
- **The tester's feedback,** which Aditya forwarded on 2026-12-20. Everything under "Who", "Setup", "What they did" and "Where they got stuck" comes from it, unless it is marked as Claude Code's check.
- **The two briefs the tester exported,** kept byte for byte.
- **Checks by Claude Code,** made afterwards in a scratch copy of the repository. They are marked "Claude Code checked" and are not the tester's observations.

Claude Code drafted this page from those three sources.

## Who
- **Tester:** Aryan Singh, a Master's student in Cybersecurity at Northeastern University. He has a bachelor's degree in Electronics and Telecommunication Engineering.
- **What he already knew:** Python, GitHub, Linux, command-line tools, cybersecurity testing and software development.
- **Consent:** Aditya confirmed on 2026-12-20 that Aryan explicitly agreed to have his full name in this public repository.
- **Involvement:** none before this run. He did not help build ProductLens AI.

## Setup
- **Date:** 2026-12-20.
- **Machine:** a Linux desktop with Python 3.12.16 and Git 2.56.1.
- **Mode and cost:** offline mock mode, so the cost was $0.00.
- **What he worked from:** the public repository and its README.
- **Help:** no direct help from Aditya. He consulted AI tools during the run.
- **Duration:** one run took about five minutes; the whole session was not timed.

**Which version he tested (Claude Code checked).** He reported **22** web interface tests; today's repository has **23**.
- Commit [2341f9d](https://github.com/AdityaHasija37/ProductLensAI/commit/2341f9d) is the only commit with 22 web tests. It was pushed at 21:48:09 UTC on 2026-12-20.
- The next commit, 27ebb28, was pushed at 22:23:16 UTC. It added the 23rd test, W30: a rate-limit test for the hosted demo, which did not exist when he cloned.
- So he most likely cloned 2341f9d. His 22 is the full count for that commit, not a failure or a skipped test.
- The backend, corpus and tests are identical in 2341f9d and in every later commit. The difference is only the web layer.
- One detail does not fit: his exported run is stamped 21:48:22 UTC, 13 seconds after that push. Cloning, running both test suites and starting a run in 13 seconds is unlikely.
- The run's timestamps come from his machine's clock, which Claude Code cannot check. A clock difference is the likeliest explanation, but it is **not checked**.

## What they did
As reported in the feedback:
1. Cloned the repository. A Git SSL certificate error came first, which he fixed by pointing Git at his environment's certificate bundle.
2. Ran the backend tests: **67 passed**. He also ran the web interface tests: **22 passed**.
3. Ran scenario S01 in mock mode and decided both gates.
4. Got the final brief, opened the Markdown and HTML exports, and checked them with `verify`.

**What the exported briefs record:**
- Run `r-20261220-214822-b40a`, S01, mock mode, model `mock-fixtures-v1`.
- Both gates were approved. The operator name typed at both gates was "ChatGPT".
- The approved Gate 2 hash starts `245835556ed3…`.
- 7 of 12 calls were used, at $0.0000 cost.
- The brief has 12 findings: 9 supported by a verified quote, and 3 labelled as hypotheses or unverified.

**Exports kept as generated, operator name included:**

| File | SHA-256 |
|---|---|
| [brief.html](evidence/stranger-run-2026-12-20/brief.html) | `1fbca84ba6139a8df0c264d4e516a9acef537294d97e359919bf3699a93a80af` |
| [brief.md](evidence/stranger-run-2026-12-20/brief.md) | `47674b130a41cd0dc32c242b5249ab7cf9a575f01df205ec82ae90104a81dda3` |

**Claude Code checked that the exports are genuine.** It made a fresh mock S01 run of commit 2341f9d, approving both gates.
- Both exports matched the tester's files exactly, apart from the run id, timestamps and hashes.
- `verify` on that run printed "export matches the Gate 2 approval".
- The tester's own run directory is on his machine, so its hash binding could not be checked here.

**What the record shows about timing:**
- Gate 1 was decided 11 seconds after the run started.
- Gate 2 was decided 6 seconds after the brief was assembled.
- His feedback times "one execution", so this export may not be from his first run. That is not known.
- The system cannot tell how carefully a gate was read; that limit is already recorded as ROADMAP R9.

**How he described the gates, in his feedback:**
- Gate 1 lets the user review the research objectives, permitted sources, budget and restrictions before research begins.
- Gate 2 lets the user review the findings, supporting evidence, risks and experiments before approving the export.
- The product decision stays with the product manager.

**His overall rating:** 8/10. He found the main workflow straightforward, and it completed successfully. In his summary, the project is well structured, easy to set up and takes a thoughtful approach to human approval. Better documentation, error handling and export consistency would make it smoother for first-time users.

## Where they got stuck
His eight points are listed in his order. Under each one, Claude Code says what it confirmed in a scratch copy and what kind of fix it needs.

1. **The README did not mention the reason prompt at both gates.**
   - Confirmed. After the name, every gate asks `Reason (optional) >`, or `Reason (required) >` for a refusal, or for a Gate 2 approval with open issues.
   - The old Quick start mentioned only the choice and the name.
   - *Fix: documentation.*
2. **Incomplete input caused an EOFError.**
   - Confirmed. When input ends (Ctrl-D, or piped input running out) at a gate prompt, the CLI stops with a Python `EOFError` traceback instead of a message.
   - *Fix: code, so it goes on the roadmap (S1).*
3. **The interrupted run stayed "running" and could not be resumed.**
   - Confirmed, and it follows from point 2: the run is left with status `running`.
   - `resume` then refuses with "only a paused run can be resumed". The frozen code has no way to recover it, so the only option is a new run.
   - The same stuck state was already recorded for malformed model output (ROADMAP R4).
   - *Fix: code (S2); the README now explains the workaround.*
4. **The README did not explain refuse and defer.**
   - Confirmed.
   - *Fix: documentation.*
5. **Mock findings repeated across Market, Customer and Risk.**
   - Confirmed. The mock fixtures reuse the same three quotes in all three sections (M1 = C1 = K1, and so on).
   - This is fixture behaviour, not model output, but nothing said so.
   - *Fix: a README note; better fixtures go on the roadmap (S4).*
6. **The $1 budget shown in offline mode could confuse users.**
   - Confirmed. Mock runs show `$0.0000/$1.0 reported cost`. The $1.0 is the live-run cost cap, and mock runs never spend anything.
   - *Fix: a README note; the display goes on the roadmap (S5).*
7. **The HTML brief left out experiment details that the Markdown has.**
   - Confirmed. The HTML experiments table leaves out the method (`50/50 A/B test`) and the cohort (`New sessions, 2 weeks`).
   - Claude Code also found a second gap, which the tester did not report. Only `brief.md` lists all approved sources. For S01 that includes S01-G1, the GOV.UK source that argues against a single page; the HTML has no Sources list.
   - Aditya's gate design says "Both Markdown and HTML exports must accurately reflect the approved content" ([packet/gates.md](packet/gates.md)). The HTML falls short of that.
   - *Fix: code (S3); the README now tells readers to use `brief.md` for the full record.*
8. **A Git SSL certificate error.**
   - This came from his environment, not the project, and he fixed it with his environment's certificate bundle.
   - *Fix: a README troubleshooting note, which does not suggest turning off certificate checks.*

**He also suggested:**
- full examples of both gate prompts;
- an explanation of approve, refuse and defer;
- troubleshooting instructions;
- Windows commands;
- how to open the HTML brief;
- more consistent exports.

## What changed because of it
**Documentation only.** The implementation is frozen, and no code, prompt, corpus file, grade, threshold or evaluation evidence was changed. The changes are in commit [f611214](https://github.com/AdityaHasija37/ProductLensAI/commit/f611214), by Claude Code.

- **README Quick start:**
  - full examples of both gate prompts, including the reason prompt;
  - a table explaining approve, refuse and defer, and how to resume a deferred run;
  - how to open the HTML brief on macOS, Linux and Windows, and how to check it with `verify`;
  - notes on the mock budget display, the repeated mock findings, and the HTML versus Markdown gap;
  - a troubleshooting list covering the EOFError, a run stuck in "running", Git certificate errors and `python3` on Windows;
  - Windows commands. These were **not tested on Windows** and are labelled as such.
- **[ROADMAP.md](ROADMAP.md), new section "From the stranger run":**
  - S1: handle end of input at the gates;
  - S2: recover interrupted runs;
  - S3: make the two exports match;
  - S4: vary the mock fixtures by section;
  - S5: show the budget differently in mock mode;
  - S6: test on Windows.
- **[evidence/stranger-run-2026-12-20/](evidence/stranger-run-2026-12-20/):** both exports and their `SHA256SUMS`.

**Not checked:**
- whether the new README wording works for a new reader, because no second stranger run was done;
- the Windows commands, on Windows;
- the tester's run directory and gate records, which stayed on his machine;
- his machine's clock.
