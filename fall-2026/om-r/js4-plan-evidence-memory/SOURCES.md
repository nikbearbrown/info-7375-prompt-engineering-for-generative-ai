# SOURCES.md: what I used, what I wrote, what Claude contributed

## Starting sources

- **Assignment:** "Job-Search Agent 4: The Plan, the Evidence, and the
  Memory" (INFO 7375, Chapters 10–12). It covers a plan with a genuine
  self-review, a Tool Evidence Matrix with real checks, versioned memory
  with stale-write rejection, and two workers on one notes file with a
  premortem and a prompt-injection test.
- **Job-Search Agent 1** (`fall-2026/om-r/js1-contract-and-watch/`). JS4
  reuses only the persona: Priya Nair, `resume.json`, a fictional persona.
  It is read in place from JS1 (`$JS1_ROOT`), not copied.
- **Job-Search Agent 2** (`fall-2026/om-r/js2-loop-tools-diff/`). These are
  imported **unchanged** from JS2's own folder (`$JS2_ROOT`):
  - `agent.loop`, for both live collections (`js4/collect.py`, with
    `root=` set to this project);
  - `agent.permissions` (its WritePolicy, subclassed in
    `js4/permissions.py`);
  - `agent.boards`;
  - JS2's `tests/fakes.py`, which is used only in tests.

  JS4 also follows JS2's conventions: numbered `logs/`, FRICTIONAL.md, and
  wrong-version tests.
- **Job-Search Agent 3** (`fall-2026/om-r/js3-filter-tool-score/`). These
  are imported **read-only** from JS3's own folder (`$JS3_ROOT`), and none
  is modified:
  - `js3.filter_v110` (FILTER.md v1.1.0; `VERSION = "1.1.0-candidate"`,
    kept as JS3 recorded it);
  - `js3.filter` (`field_text`), `js3.rule4`, `js3.grounding` and
    `js3.postings`;
  - `js3.shortlist` (`judge`, `build_user_message`, `get_client`;
    `claude-opus-5-5`, `shortlist-v1`);
  - `js3.reject_audit` (`render_text`).

  JS4 also reads JS3's committed run `20261121T132140Z` and its shortlist
  outputs in place. From JS3 it reuses the reject-audit labeling rule and
  worksheet format for the hand worksheet, the evidence-commit exception,
  and the pinned-model, no-fallback judgment convention.

  **The one JS4-side addition, `js4/boundary.py`,** defends against a
  weakness found in JS3's `shortlist.py` during this build, without
  changing JS3.
- **Data:** the three public job-board APIs, reached through JS2's loop.
  They were fetched live on 2026-11-30 at 09:11:31Z (run
  `20261130T091131Z`) and 12:11:46Z (run `20261130T121146Z`). They were
  fetched twice more on 2026-11-30 in the README's fresh-clone check; those
  fetches are not used for any result.
  - Greenhouse, `gitlab`:
    `boards-api.greenhouse.io/v1/boards/gitlab/jobs?content=true`
  - Greenhouse, `stripe`:
    `boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true`
  - Lever, `palantir`: `api.lever.co/v0/postings/palantir?mode=json`
    (paginated)
  - Greenhouse's single-job endpoint, 3 requests (`tools/confirm_gone.py`,
    `logs/21`).

  The raw responses for both runs are committed in `evidence/`, a
  deliberate exception (README.md).
- **Libraries:** the Python 3.11 standard library, plus the Anthropic
  Python SDK `anthropic==0.39.0`. The SDK is used only by the [key] steps:
  the work-authorization judge, and JS3's shortlist judge for Worker B and
  the injection test.

## Toolchain

Python 3.11 (tested on 3.11.15), standard library, and
`anthropic==0.39.0`. There is no `requirements.txt`. I checked this by
parsing every import in `js4/`, `tests/` and `tools/`.

The SDK is imported lazily: in `js4/authz_judge.py` after the key check,
and in JS3's `shortlist.get_client()`. So every [offline] and [live] step
runs without it. The judgment model is pinned to `claude-opus-5-5` at
effort `medium`, with no fallback model. The stores use `fcntl.flock`
(POSIX). This is the same toolchain stated in README.md.

## What I wrote and decided

- **The overnight build spec:**
  - Steps 1–5 and their deliverables.
  - The constraints: no push, the siblings read-only, no Claude API calls
    without me, the stop rule (stop after the same failure twice), and the
    author check.
  - The requirement that PLAN.md, with a genuine self-review, be committed
    before any code.

  PLAN.md's text and its self-review were written by Claude Code (below).
- **The five evidence claims** the Tool Evidence Matrix had to cover, and
  **the planted-error requirement.**
- **The race-exercise and stale-posting ("fresh is not true") specs.** Two
  workers writing one notes file. A posting remembered as live that is gone
  from a later fetch.
- **The premortem-before-trigger requirement:** the prediction committed on
  its own before any trigger code.
- **The decision to defend against JS3's forged-delimiter weakness in JS4,
  not in JS3.** JS3 is a submitted, graded deliverable, and editing it
  after the fact would break this assignment's own honesty rule. The
  overnight STATUS.md had offered fixing JS3 as an option.
- **The INJ-5 string-level test spec:** show the raw posting, the sanitizer
  output and the prompt text, with no API key.
- **The strict location standard:** no "metadata" evidence class, so
  `insufficient` is the honest result (EVIDENCE.md check 3).
- **The judgment budget correction, 10 → 14,** and the reasoning in that
  commit (`ff7fb8c`).
- **The 7 Worker B hand verdicts and reasons**
  (`logs/worker_b_hand_worksheet_judged.md`). Every verdict and reason is
  my own judgment and my own writing, with no AI drafting. I reused my own
  JS3 reject-audit labeling rule and worksheet format for structure only.
  - I chose to apply JS3's labeling rule.
  - I disclosed my prior exposure: H02 known, H04/H06/H07 uncertain.
- **The decision not to send the unsanitized injection prompt** to the real
  API. Doing so would be attempting the exploit, not testing the defense
  (FRICTIONAL.md entry 11).
- **Running the three [key] commands** with my own key: 26 calls, logs
  39–41.
- **SIGNOFF.md:** the Checked, How, Not checked and Not claiming content,
  every driver's-seat cell, and the signature.

## What Claude contributed

Claude Code (`claude-opus-5-5`) contributed:

- **All code, tests and tools:**
  - `js4/` and `tools/`;
  - the 82 tests, written test-first except the three files FRICTIONAL.md
    entry 3 names;
  - the wrong-stub harnesses. **Claude chose the deliberately wrong
    implementations:** 3 wrong checks, 2 wrong stores, 2 wrong sanitizers.
- **The runs:**
  - both live collections (run 2 through a scheduled background job);
  - the 3-request single-job confirmation;
  - the 160-process trigger;
  - the two-worker run on the real notes file;
  - every offline run;
  - the fresh-clone verification of README.md.
- **Drafts of PLAN.md, including its self-review.** The self-review found
  R1 itself: the draft's "still live" check re-fetched what S1 had just
  fetched, so it could never fail. Fixing that is what found the 88 real
  removals. R2 and R3 came from the same review (`0b3dcf6`, `5098b65`).
- **Drafts of** EVIDENCE.md, MEMORY.md, PREMORTEM.md (the prediction text),
  NOTES-INDEPENDENCE.md, FRICTIONAL.md, STATUS.md, README.md, this file,
  and SIGNOFF-DRAFT.md (the scaffold, not the sign-off).
- **Reading the 29 naive-`sponsor` contexts** in `logs/11`. EVIDENCE.md
  says "read by hand"; that reader was Claude Code, as the log's header
  says.
- **The `authz-v1` prompt,** including the travel-visa example that cued
  one of its categories (EVIDENCE.md check 4).

**Where I corrected or redirected Claude:**
- **JS3:** I kept the fix out of JS3 and had JS4 defend at its own boundary
  instead.
- **The raw-prompt call:** I declined the unsanitized-prompt call Claude
  offered, and had it recorded as a decision, not as open future work
  (`b28c777`).
- **Prior exposure:** I supplied the H02 / H04 / H06 / H07 disclosure that
  Claude's draft had left open (`d3d78e9`).
- **Location:** I settled the location-evidence question Claude had left
  open (`7f62fc5`).

**Where Claude checked my inputs against the record before using them:**
- **The work-authorization breakdown.** The one I gave accounted for 12 of
  the 14 results. Claude wrote the real 4 / 5 / 5 from the output file
  (`ba24759`).
- **The SIGNOFF.md citation.** The stale-write bullet cited MEMORY.md,
  which doesn't cover logs 24 and 26. Claude flagged it, and I changed it to
  PREMORTEM.md and NOTES-INDEPENDENCE.md section 3.
- **The budget commit message.** It cites a PLAN.md rule on reopening
  earlier decisions that doesn't exist. Claude flagged this and did not add
  the rule after the fact (FRICTIONAL.md entry 10).
- **Several of my other statements were corrected before they were used:**
  - the diff behind the 88 removals spans 9 days, not 2;
  - JS3's version-string reasoning is in EXPERIMENT.md, not SIGNOFF.md;
  - a "same model family" caveat that compared Worker B with me, a human;
  - "drafting help" wording that wasn't in the file.

The work-authorization labels and Worker B's verdicts are runtime output of
`claude-opus-5-5`, called through the API. They are labeled as judgment
throughout and never presented as fact or as my authorship.

## AI use disclosure

- **Claude Code:** all code, tests and tools, the runs listed above, and
  document drafting and verification.
- **The 7 Worker B hand judgments and reasons are my own writing, with no
  AI drafting.** A template from my own earlier JS3 work (the reject-audit
  labeling rule and worksheet format) was reused for structure only.
  - The labeling rule's wording dates from JS3. JS3's SOURCES.md records
    that a claude.ai chat helped with that rule's wording, though not with
    any label or reason.
- **A claude.ai chat** (the same conversation used to plan this
  submission's work throughout, separate from the Claude Code sessions that
  did the implementation) helped draft the instructions sent to Claude Code
  throughout this build, and helped draft and polish SIGNOFF.md's wording
  -- the same pattern as JS3's own disclosure. No AI tool beyond Claude
  Code and this claude.ai chat was used anywhere in this build.
