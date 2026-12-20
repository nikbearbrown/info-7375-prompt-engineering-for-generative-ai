# Check of APPROVAL.md v2 and companions (Claude, 2026-12-12)

> Edited copy. Bracketed text and the v2 attribution generalize a tool name. The original review is preserved in Git at e7d7569.

**Checked:** commit `8ee88ea`, against my v1 review (`APPROVAL_REVIEW_CLAUDE_2026-12-12.md`) and the saved inputs. I changed no checked file. Revan judges each item.

## Reproduced

- `shasum -a 256 -c before-v2.sha256` passes for all 10 files. `shasum -a 256 -c inputs.sha256` passes for all 3.
- `before.sha256` fails for all 6 files against the v2 working copy. That is expected, since it pins v1 at `977b97a`, as DESIGN_NOTES says.
- `python3 project.py .. | cmp - snapshot.jsonl` passes. It ran with the system Python 3.9.6, not only the `.venv` 3.12.
- **EVALUATION.md's counts are right, and my review was wrong.** The snapshot has 237 `hard_rule_reject` and 1 `below_threshold`, so 238 inherited rejects. My review said 236. The breakdown 179 present + 58 absent hard rejects + 1 absent below-threshold, plus 1 absent keep and 4 present keeps, adds to 243. 181/183 and 241/243 hold.
- The five-keep table matches the snapshot: 2 queued, 1 absent, 2 sponsorship skips.

## Review findings now addressed

- **R1:** separate historical review from eligibility, with unknown sponsorship shown as a caveat. A07 is queued with its years excerpt. The expected outcome is stated before the run.
- **R2:** evidence is separated from authority ("Never load a saved yes as authority").
- **R3:** memory, the Klaviyo body and the snapshot are pinned in `inputs.sha256`. `project.py` and `snapshot.jsonl` are committed.
- **R4:** the state limit moves to seeded probe S6.
- **R5:** precedence is defined; the combined cases are in EVALUATION.
- **R6:** split by source.
- **R7–R8:** exact encoding, UTC bounds, escaped display, and what is rechecked.
- **R9:** tracked in PLAN.

## Still open

### C1 — APPROVAL.md v2 still says it is not yours (high)

- Line 3: "Draft for owner review … No decision has been recorded here."
- DESIGN_NOTES: "[an OpenAI assistant] revised the documents … These are design recommendations pending owner review."

The assignment's Step 1 is "Write APPROVAL.md before you build the gate", and your JS2–JS4 pattern was that you author the governing file. Right now the contract the gate will be built against says it hasn't been adopted. Before tests are written, add your own adoption line with the date, plus anything you changed or rejected. Then re-pin `before-v2.sha256`. The policy hash covers the exact bytes of APPROVAL.md, so it changes too. The honest record for SOURCES and FRICTIONAL is: v1 (source unclear, see C2), Claude's review, the AI-assisted v2, then your adoption.

### C2 — DESIGN_NOTES attributes the v1 drafts to Claude Code (medium)

DESIGN_NOTES says "Claude Code drafted the original materials". In this session I wrote only `JS5_APPROVAL_BRIEF_CLAUDE.md` and the v1 review. I did not write v1 APPROVAL/BRIEF/PLAN/PREMORTEM/ACTIONS/REGISTER or `project.py`. If another Claude session or tool wrote them, name it. Otherwise correct the line. SOURCES has to be accurate on this.

### C3 — S1 and S2 contradict the input rule (high, for tests)

APPROVAL line 10 says to "Reject the entire input on … unexpected status or fate". The snapshot's statuses are only `present_at_fetch` and `gone_from_listing`, and its modes are only `null` and `remote`.
- S1 needs an "explicit closed status" and S2 needs an on-site mode. As written, both reject the whole input instead of skipping one row.
- Rule 3 says closure comes "only" from seeded cases, so the allowed value sets must differ for seeded input.

State the allowed values for historical and for seeded input (e.g. `closed` and `onsite` allowed only when `mode: seeded`). Also state how place is matched: exact `"Boston, MA"`, or containment, for strings like `"Boston, MA; New York, NY"`.

### C4 — F1 step 2 may never show the fingerprint refusal (medium)

"Integrity failures override all other conditions". In step 2 the edited title fails the independent source comparison, which is an integrity failure, *and* the old fingerprint mismatches. If the gate reports only the first reason, the record will say "title differs from source". It will not say "old yes does not match the changed proposal", which is the property Step 1 asks you to show.

Fix one of two ways:
- have the gate record **every** failing check while the outcome follows precedence; or
- add a trial where the independent check is satisfied but the fingerprint is stale, e.g. an old fingerprint against a proposal from a different but valid scope.

### C5 — The reviewer's inputs aren't enumerated (medium, for tests)

APPROVAL names outcomes for "flags conflicting evidence", "requests a determination of eligibility", "requested delay", "incomplete response", and rule 4's "flag any sales-only role … and refuse that batch". But it doesn't list the actual responses the console accepts. A sales-only flag reads as both refuse (rule 4) and escalate ("conflicting evidence"). List the exact responses (e.g. `no`, `flag-mismatch`, `flag-conflict`, `need-eligibility`, `later`, `yes <fingerprint>`, empty/EOF) and map each one to an outcome.

### C6 — S4 and S6 are stipulated keeps, so they can't measure screening (low)

The probes are "a fictional present v1 keep", so `kept` is part of the fixture. They will be queued by construction, and nothing upstream is tested. That's honest if it is said plainly. A stronger version runs JS3 filter v1 (`jsfilter`) on each probe's full posting text to get its fate.

### C7 — The register's MCP line isn't true in practice (low)

REGISTER says "Avoid starting that server". But the repo-root `.mcp.json` starts it in every Claude Code session here, and `runs/js3/transcripts/claude_code_session.jsonl` has 8 new uncommitted lines again. Either change the wording ("starts automatically; unintended lines are left uncommitted") or disable the server.
