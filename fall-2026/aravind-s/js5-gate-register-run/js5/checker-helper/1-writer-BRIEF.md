# The brief of checker helper 1-writer, word for word

Subagent ab937dc54819ccc7a, 2026-12-07T04:39:02.274Z to 2026-12-07T05:10:29.781Z (UTC). Its first message, exactly as sent, with the repo path shown as `<repo>` and the home folder as `~`.

````text
You are writing the independent checker for a job-search agent's approval gate, in the repo at <repo> (a Python 3.9+ stdlib-only project). Work only in this folder.

## Goal
Write `tools/check_approval.py` and its tests `tests/test_check_approval.py`, from the specification in `APPROVAL.md` (repo root; read the WHOLE file, it is the working-tree version 1.1 draft). The point of this checker (APPROVAL.md, Section 8, "The independent check") is that it shares NO code with the gate. A bug in the gate's normalization should then show up as a disagreement between the two.

## Independence rules (strict)
- Do NOT open, read, grep or import `job_agent/approval.py`, `job_agent/approval_cli.py`, `tests/test_approval.py` or `tests/test_approval_cli.py`. Do not import anything from `job_agent/` in the checker or in its tests.
- Build everything from APPROVAL.md. You may also read `GATE.md` (its board field mapping table, around line 84, and anything about saved answers) and `FILTER.md` (only to learn where FILTER.md states its version). You may look at real saved board answers under `runs/` to see the raw JSON shapes, for example `runs/2026-11-28T235430.917309Z-W1/boards/ashby-openai/attempt-1.json.gz` (gzip JSON) next to `attempt-1.meta.json`. Find a Greenhouse and a Lever folder too (`ls runs/*/boards/`).
- Saved-answer layout: each board folder holds `attempt-N.json.gz` plus `attempt-N.meta.json`. The meta has keys including `body_file`, `status` (HTTP status, must be 200), `sha256` (of the UNCOMPRESSED answer bytes), `url`, `received_at`, `source`.

## What the checker does (APPROVAL.md Section 8, using Sections 2 to 6)
Command line: `python3 tools/check_approval.py <proposal folder or proposal id> [more ...] [--repo PATH] [--queue PATH]`, plus `--all` to check every folder in `js5/approvals/` that has a `closed.json` written by use. Defaults: repo = the folder above tools/, queue = `<repo>/js5/queue`. A bare proposal id means `<repo>/js5/approvals/<id>`. For each proposal folder it reports each check as PASS or FAIL with a short reason, then a summary line. Exit 0 if every check passes, 1 if any fails, 2 for broken input (missing or unreadable files, bad JSON, a duplicate key in a JSON file).

Checks, each reported separately:
1. proposal.json: `format`; the fingerprint recomputed from `bound` with Section 2's canonical form equals the stored `fingerprint`; each `posting_hashes` entry equals that posting's own hash (same procedure applied to one posting); at most 5 postings; the six fields present and non-empty.
2. decision.json is a valid record (Section 3 and Section 4 steps 1 to 5): exact keys, `approver` exactly `aravind`, `confirmation` equals the first 8 characters of the fingerprint, exactly one outcome per posting with `outcome` exactly one of the four lower-case strings (`escalated_to` only on escalate and non-blank), non-blank reasons, UTC times written `YYYY-MM-DDTHH:MM:SSZ`, `expires_at` exactly 24 hours after `decided_at`, `review_started_at` not after `decided_at`, decision fingerprint equals the proposal's.
3. Closing: `closed.json` exists with `by: use` (a revocation or a cancel means the queue must not hold this decision); `used_at` is before `expires_at` and not before `decided_at`; the decision was used exactly once (one queue version names this decision id, and `queue-written.json` names that file).
4. Fresh content: from `closed.json`'s `fresh_run` (a repo-relative folder such as `js5/runs/<time>-gate-use`), for each board in `bound.scope.boards` (`system:name`), read `boards/<system>-<name>/attempt-1.json.gz`, check its meta (status 200, SHA-256 of the uncompressed bytes equals the meta's), and rebuild every posting with Section 2's field table, tag handling and missing-value rules, using YOUR OWN code. Every proposal posting must be present and equal field by field to the bound posting after normalization; then recompute the fingerprint of `bound` with the rebuilt postings in place and compare it with the decided fingerprint. Name any posting that changed (and which fields) or disappeared.
5. The queue: the queue file named in `queue-written.json` exists, its `decision_id` and `fingerprint` match, every posting in its `added` list was approved in this decision, and each of this decision's approved postings appears in it exactly as bound. Also a global check over every `queue.v*.json` in the queue folder: every queued posting was approved in some valid decision closed by use, versions are numbered 1..N with each `previous` naming the version before it, and each version keeps the previous version's postings.
6. Informational (reported, not failed): whether FILTER.md's version now and the SHA-256 of `persona/jane-doe.json` now still equal `bound.evidence`. (The files may legitimately change after the use; the check at use time is what counted.)

## Tests (`tests/test_check_approval.py`, unittest, run with `python3 -m unittest tests.test_check_approval -v` from the repo root)
- Build fixture folders by hand in temporary directories, following APPROVAL.md's file formats: a proposal folder, a fresh run folder with gzipped raw answers in Ashby, Greenhouse and Lever shapes plus meta files, and a queue folder. Label every fixture posting as a fixture (for example titles containing "FIXTURE"); no real personal data.
- Avoid circular tests: include at least one test where the canonical bytes for a small `bound` are written out literally in the test from Section 2's rules (NFC, whitespace collapsed, locations/postings/scope boards sorted, `json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=True)`), and the expected SHA-256 is computed with hashlib on that literal.
- Cover the field table: Greenhouse `content` has its HTML escaped (entities like `&lt;p&gt;`): decode entities first, then block tags become line breaks, other tags are removed, then entities decoded; Greenhouse locations split at `;`; Greenhouse `Employment Type` metadata `full-time` (any case) becomes `FullTime`; Lever `allLocations`/`location`, `commitment` mapping, and the description assembly order (descriptionPlain, then each list's text and content, then additionalPlain, joined by line breaks); Ashby `location` then `secondaryLocations[].location`; missing values.
- Negative cases, each must make the checker FAIL (exit 1): a queued posting that was not approved; a decision closed by revoke or by cancel whose postings are in the queue; use at or after `expires_at`; a posting whose saved fresh description differs (name the posting and `description`); a posting missing from the fresh answer; a wrong confirmation code; an outcome written `Approve` or `yes`; an approver other than `aravind`; a meta SHA-256 that does not match. Positive case: a consistent folder passes (exit 0). Broken input: bad JSON or a duplicate key gives exit 2.

## Constraints
- Python 3.9+ standard library only. Plain functions with short docstrings, in the style of the other files in tools/ (read one or two, for example tools/mutants.py's header, for tone). No em dashes anywhere in text you write.
- The module docstring should say it is the independent check from APPROVAL.md Section 8, written from APPROVAL.md alone and importing nothing from job_agent/. Do not mention Claude or any AI in the files.
- Do not edit any other file. Do not run `git add`, `git commit` or anything that changes git state. Do not run `tools/mutants.py` (a long run is in progress). Do not use any browser tool. Run only your own test module (and the checker itself).

## Report back
1. The two file paths and a short description of the checker's design.
2. The output of `python3 -m unittest tests.test_check_approval -v` (the last lines, with the count).
3. Every place where APPROVAL.md was ambiguous, missing or self-contradictory for writing the checker, with the line or section, and what you assumed. This list matters most: it will be used to tighten the spec.
````
