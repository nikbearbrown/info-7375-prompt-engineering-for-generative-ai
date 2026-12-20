# Sources and AI use

*Drafted by Claude Code on 2026-12-18 and updated after the audit and final sign-off on 2026-12-19. The "What is mine" section records my own decisions and responsibilities. No independent stranger run was completed. The demonstration video is documented separately.*

## What I started from

My own JS1–JS5, read in place and never changed. This project **copies** what it reuses into this folder and never imports from the sibling folders. Each copy and adaptation is pinned by path, commit and SHA-256 in [`reuse/PINS.json`](reuse/PINS.json) and checked by [`check_reuse.py`](check_reuse.py). The file-by-file record is in [REUSE-MAP.md](REUSE-MAP.md).

| Reused | From | What this project uses it for |
|---|---|---|
| `postings.py`, `job_filter.py` and `rules/` (the v1.2 rules, unchanged) | JS3 | Each posting's first decision, inside `proposal.py` |
| `claims.py` | JS4 | Claim records, copied byte for byte |
| The fictional persona, `persona/priya-nair.resume.example.json` | JS2 | The skills and profile the JS3 rules match (`proposal.py` loads it with the rules) |
| `fingerprint.py` and the network guard `tests/netguard/sitecustomize.py` | JS5 | Canonical hashing, and the test-time network block |
| `policy.py` (GET only, allowed hosts, no redirects) | JS2, adapted | The request policy for `liveness.py` |
| `pause.py`, `proposal.py`, `wrong_versions.py`, and `run_js5.py` / `js5_worker.py` (as `agent.py`) | JS5, adapted | The pause, each posting's outcome, the planted-wrong-version runner, and the agent loop |
| How an outcome is computed for one of JS5's 53 cases (`evaluation_set.py`) | JS5, adapted into `evaluation/evaluate.py` | The JS5 regression check (`--set js5`) |
| JS5's live-run raw listings of 2026-12-12, JS5's proposal and cases, and JS3's v1.1 and v1.2 results | JS5, JS3 | The evaluation pool (`evaluation/build_pool.py`, pinned by SHA-256) and the 76 offline fixtures (`fixtures/`) |
| Saved files from JS2–JS5 | JS2–JS5 | The inputs of the deliberate failure cases D2–D5 (`evaluation/failure_cases.py`) |

## Live sources

Public endpoints, no login, GET only. They are in `liveness.py` (`LISTING_URLS`, `LOOKUP_URL`), and the allowed hosts are in `policy.py`.

| URL | What it is | Requested by this project |
|---|---|---|
| `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true` | Anthropic's public job-board listing (Greenhouse) | **Not yet** (as of 2026-12-18) |
| `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/{id}` | Single-posting lookups | **Not yet** |
| `https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true` | OpenAI's public job-board listing (Ashby) | **Not yet** |

Every posting used so far was requested in **JS5's live run of 2026-12-12** and saved there. Every test, check and demonstration in this project has run offline. The test harness blocks every socket connection in the test process, and the recorded runs were also made in a sandbox that denies outbound network.

## Course and reference material

- The assignment brief: [Final Project](../../../assignments/assignment-final-project.md). The packet follows its ten documents and the Chapter 15 layout.
- **Python standard library documentation**, for `http.server`, `hashlib`, `hmac`, `json`, `csv`, `unittest`, `urllib` and `socket` (the network guard replaces `socket.socket.connect` in the test process): <https://docs.python.org/3/library/>.
- **macOS `sandbox-exec`** (its local manual page), for the network-denying sandbox.

## AI use: what Claude contributed

Claude Code (Anthropic), in VS Code, worked with me from 2026-12-14 to 2026-12-19. The model in the sessions of 2026-12-18 and 2026-12-19 was Claude Opus 5.5 (`claude-opus-5-5`).

**Written by Claude, from my contract and decisions:**
- **All the Python code**, except the byte-for-byte copies above. That includes:
  - the gate and the cards (`gate.py`, `review_card.py`, `reasons.py`, `liveness.py`, `gate_cli.py`);
  - the agent loop and the proposal (`agent.py`, `proposal.py`);
  - the local review pages (`app.py`, `pages.py`, `server.py`);
  - the evaluation tools (`evaluation/`);
  - the reuse check (`check_reuse.py`) and the wrong-version runner (`wrong_versions.py`);
  - the controlled failure's independent check (`independent_check.py`);
  - the verification tools of 2026-12-19: the recorder (`verification/record.py`), the link checker (`verification/check_links.py`), the three browser scripts kept as they ran, and the stranger-run preflight scripts and the demo rehearsal (`verification/scripts/`);
  - the audit's runner and prompt (`review/run_review.py`, adapted from JS5's, and `review/independent-review-prompt.md`).
- **The test code.** 205 of the 218 tests are Claude's. For the other 13, Claude wrote the scenarios and code of G01–G10, which read my expected values from my table, and the implementation of my Y01–Y03 scenarios.
- **The 10 development rewording sentences** (`evaluation/rewording-dev.csv`, author `claude`). The expected outcome of each is mine.
- **Drafts of the documents:** README.md, REUSE-MAP.md, CONTRACT-ISSUES.md, EVALUATION-DESIGN.md, the prompts in FRICTIONAL.md, the eight packet documents of 2026-12-18, the structure of the audit note and the transfer reflection, and SIGNOFF.md (2026-12-19). On 2026-12-19, after the saved re-runs: DRIVERS-SEAT.md, STRANGER-RUN.md (instructions and template, no results), DEMO-SCRIPT.md, and a proposed README that I apply myself. It also drafted optional suggestions for my personal sections (the driver's seat "why", my decision, my reflections, FRICTIONAL entries) in a git-ignored file that is not part of this submission. Each packet document says in its header that Claude drafted it.
- **Running things:** the tests, the reuse check, the planted wrong versions, the JS5 regression check, D1–D5, the scratch-copy tool test of `independent_check.py`, the development evaluations before and after the tuning, the one-time held-out evaluations (after I unsealed them), **the independent review, once, with my authorization** (2026-12-19), the corrections after the audit (2026-12-19), **the controlled failure, at my instruction** (2026-12-19), through a scratch script that drove headless Chrome ([pre-mortem.md, Results](packet/pre-mortem.md#results)), and the stranger-run preflight from a local clone, the fix to `check_reuse.py` it led to, and the saved final runs ([evidence.md §7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)), and after my push, its checks of the published commit from GitHub and a second demo rehearsal ([§8](packet/evidence.md#8-after-the-push-checks-of-the-published-commit)). Each ran offline, except that the check from GitHub downloaded the repository. **Claude ran no git command that changes the repository; I made every commit.**

**What Claude did not write:** any evaluation label, any expected value, my predictions, my contract decisions, or any held-out rewording variant.

**Other AI use.** The initial preparation of the 40 evaluation labels involved suggestions from ChatGPT (OpenAI). I personally reviewed and finalized all 40 labels ([README.md](README.md); [data boundary](packet/data-boundary.md), D14).

**Model output in this folder:** the independent review's response, saved verbatim ([review/independent-review-2026-12-19.response.md](review/independent-review-2026-12-19.response.md)): Claude Opus 5.5 through Claude Code 2.1.353, on 2026-12-19, at a cost of $4.23 ([metadata](review/independent-review-2026-12-19.meta.json)). It is output about the project, not output of the system. **The agent itself calls no model:** no Claude API and no OpenAI API.

**The demo:** Claude Code created the final Brutalist-style video using real offline application captures, saved verification evidence, generated graphics, synthetic Kokoro narration and captions. The simulated decisions shown were submitted by Claude Code's capture script in a separate temporary copy. The recording was not personally narrated by me. My TA confirmed that synthetic narration was acceptable. Its filename, duration, SHA-256 and sharing link are documented in README.md.

## What is mine

- **The setup** (carried from JS1–JS5): the fictional persona, Anthropic and OpenAI as job boards only, and no applications or employer contact.
- **The contract** ([CONTRACT.md](CONTRACT.md)): my approval and signature (`7c1e2cd2`, 2026-12-16), and my amendments AM1–AM16 at the end of §15.
- **My predictions** in [FRICTIONAL.md](FRICTIONAL.md) (`7c1e2cd2`), including the controlled-failure prediction 5a.
- **My tests:** the 40 expected values for G01–G10 ([g-expectations.csv](tests/my-cases/g-expectations.csv)), and the scenarios and expected outcomes of Y01–Y03 (2026-12-16).
- **My decision on each of the 16 questions** in [CONTRACT-ISSUES.md](CONTRACT-ISSUES.md).
- **The evaluation:** the split sizes and the seed; my pre-draw commitment (`2fcd3d3d`); running the draw (`fa26a07c`), the labeling and the seal (`20cccf28`); and my review and finalization of all 40 labels.
- **The rewording tests:** the expected outcomes of RD01–RD10 (`23729089`), and my 10 held-out variants, written and sealed by me (`1f582733`).
- **The order of the evaluation:** I committed the development key map (`7f35e895`), the tuning (`04610dd0`) and the unsealing (`113243cf`).
- **My D5 judgment** (2026-12-19, in FRICTIONAL.md): partially satisfied.
- **My recovery decision in the controlled failure** (`needs_advice`, 2026-12-19).
- **My own clean-clone test from GitHub** (2026-12-19, commit `a0ceb5c2`; not a stranger run, [STRANGER-RUN.md](STRANGER-RUN.md)).
- **My audit predictions** (`2ca10c63`, before the review) **and my verdict on each of the 11 findings, with the Gap Account** (`fb2105a2`).
- **My final sign-off:** I selected NARROW on 2026-12-19, approving only supervised offline demonstration and human-reviewed evaluation. Broader deployment is withheld ([SIGNOFF.md](SIGNOFF.md)).
- **My driver's-seat explanation and transfer reflections:** I reviewed and completed these sections with ChatGPT drafting assistance ([DRIVERS-SEAT.md](DRIVERS-SEAT.md), [packet/transfer-reflection.md](packet/transfer-reflection.md)).
- **Not completed:** No independent stranger run or real (LIVE) gate decision. My clean-clone test does not count as an independent stranger run.
- **Still to complete:** My demonstration recording and narration.

## Third-party licenses

- **No third-party packages.** The code uses the Python standard library only (Python Software Foundation License). Nothing is vendored.
- **The job postings** in `fixtures/`, `evaluation/` and the JS5 raw files are the employers' own text, read from their public job boards. They are kept for this course evaluation and carry no license from me.
- **The persona is fictional.** No real person's data is in this folder.
