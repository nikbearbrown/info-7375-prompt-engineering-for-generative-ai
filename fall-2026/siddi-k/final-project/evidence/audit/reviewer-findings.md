# Independent review: the reviewer's findings, verbatim

- **Reviewer:** a separate Claude Code process (Claude Code 2.1.353, model `claude-opus-5-5`), run by Claude at
  Siddi's request (D20) from 2026-12-20 00:44:45 EST to 2026-12-20 00:51:44 EST.
- **Tools:** ['Glob', 'Grep', 'Read'] only, permission mode `default`, with no project or user settings and
  no MCP servers.
- **What it reviewed:** an export of commit `c62ff99a` (the project folder only, no git history), from before
  Siddi's predictions were committed (`00f9db1d`). `packet/audit-note.md` was removed.
- **Its instructions:** [reviewer-brief.txt](reviewer-brief.txt).
- **Tool log:** [reviewer-tool-log.txt](reviewer-tool-log.txt). 72 calls; every path is inside the export.
  Result: success, 73 turns, 415 s.

Everything below the line is the reviewer's final answer, unedited. Siddi's judgment of each finding is in
`packet/audit-note.md` §3.

---

I found 14 problems I can back with evidence. The two most serious are both in the approval gate: **an approved shortlist can be released even when the live posting or its URL no longer matches what Siddi signed.** I could not run anything, so each finding comes with steps someone else can run.

Most of the known issues are already written up in `evidence/implementation/ISSUES.md` or `eval/README.md`. Where a finding is one of those, I say so. Findings 1–4, 6 and 7 are not written up anywhere.

---

### 1. The check just before release looks only at whether the posting is still open, not whether its text changed
**Severity: high**

**Files:** `js5/recheck.py:1-6, 25-43`; `js5/gate.py:236-239`; `js5/__main__.py:261-286`; evidence in `evidence/controlled-failure/2026-12-20T04-34-57Z/` and `evidence/controlled-failure/R3-text-change.diff:6-7`

**Evidence:**
- The rule Siddi set, quoted in `recheck.py:2-3`: "If a posting is gone, its liveness cannot be confirmed, **or the approved evidence has changed**, I would block the release."
- `release_blockers` only asks whether each posting came back `live`:
  `... for r in recheck if r.get("verdict") != "live"`
- Nothing compares the posting text fetched at release with the text hash (`content_sha256`) that was approved.
- The project's own evidence shows the gap. The seeded R3b proposal was approved with the edited text, "**2+** years of experience as an engineer". The released file (`released-91c49247…json:26`) still carries that text's hash, `3ec2370e…`.
- The response the board actually returned at release (`release-recheck-…/raw/liveness-stripe-8144196.json`) says "**4+** years of experience as an engineer".
- Even so, `recheck.json:19-20` shows `"blockers": []`, and the release went ahead.

**Reasoning:** An approval stays valid for 24 hours. If the employer edits the requirements after Siddi signs, the proposal file doesn't change, so its fingerprint still matches. The recheck finds the posting live and releases it. This is the exact failure Siddi predicted in D6. The fingerprint protects the proposal file, not the posting on the board. The Greenhouse board list fetched at release (`collect._greenhouse`, `?content=true`) already includes the full text, so the information needed for the comparison is on hand.

**Consequence:** A released shortlist can describe requirements that no longer exist on the board. CONTROLLED-FAILURE.md §5 counts the R3b release as a successful recovery, but it actually shows this failure.

---

### 2. The posting URL that gets released is not covered by the signature
**Severity: high**

**Files:** `js5/gate.py:19-20, 74-78`; `js5/proposal.py:73`; `js5/__main__.py:207, 277-279`; `js4/policy.py:21`

**Evidence:**
- The fingerprint covers these fields: `("key", "title", "location", "rules_verdict", "claude_verdict", "liveness", "liveness_checked_at", "content_sha256")`.
- Each proposal item also carries `"url": p.get("url")` (proposal.py:73).
- Release copies whole items into the output: `"shortlist": [x for x in prop["items"] if x["key"] in prop["shortlist"]]`.
- `--proposal PATH` accepts any readable file. Code in this project may write under `demo/` and `reports/` (`WRITE_ROOTS`).

**Steps to reproduce** (using the contract-test helpers):
1. Build a proposal with `gate.build_proposal(..., [contract_helpers.cand("stripe:1")], cfg)`.
2. Sign an approval with `contract_helpers.make_key`, `allowed_signers` and `ssh_sign` over `signing.payload(signing.unsigned_record("approve", prop, "siddi-kommuri"))`.
3. Set `prop["items"][0]["url"] = "https://attacker.example/apply"`.
4. Call `gate.approval_counts([rec], prop, cfg)`. It returns `(True, ...)`.

From the command line: copy a proposal that has a valid approval into `demo/`, change `url`, then run `python -m js5 release <run> --proposal demo/x.json`. The released file contains the changed URL. The same goes for `rules_score`, `claude_source`, `escalation_text` and `role`.

**Consequence:** This contradicts D4: "Any changes … should invalidate it." The link a person clicks to apply can be swapped after approval without voiding the signature.

---

### 3. Siddi's signed refusal is forgotten: the next run proposes the same posting again
**Severity: medium**

**Files:** `evidence/approvals/approvals.jsonl:1`; `runs/2026-12-20T04-34-57Z/js5/proposal.json:13-15, 84-103`; `js5/proposal.py:46-48`; `CONTROLLED-FAILURE.md:73`

**Evidence:**
- At 03:59:31Z Siddi signed a refusal of run A's only proposed posting, `stripe:8379544`, with the reason "I've reconsidered my decision".
- 38 minutes later, run B's proposal shortlists the same `stripe:8379544`. Its reason is `"both judges agree, live, fields present"`, with no mention of the refusal.
- `candidates()` selects postings from rules and Claude verdicts and memory only. No code reads earlier decisions.
- CONTROLLED-FAILURE.md reports run B as "propose 1" without saying which posting that was.

**Consequence:** Every human refusal has to be repeated, which spends the attention budget and makes it easier to approve the posting by mistake later. This posting has already gone approve (JS5) → refuse (final). Nothing stops it coming back again.

---

### 4. The expiry shown on a proposal is never enforced
**Severity: medium**

**Files:** `js5/gate.py:107-109, 213-220`; `js5/__main__.py:94-95`; `tools/review_sheet.py:31`; `evidence/implementation/ISSUES.md:509`

**Evidence:**
- `build_proposal` stores `"expires_at": _iso(now + EXPIRY)`, and `show` and the review sheet print "expires …".
- `approval_counts` only checks how old the approval is: `if now >= when + EXPIRY`.
- Nothing reads `proposal["expires_at"]`, and the record's own signed `expires_at` is never read either.

**Steps:** Take a proposal created at T and sign an approval at T+3 days. `check` reports APPROVAL COUNTS until T+4 days.

**Consequence:** The "expires" time a reviewer sees has no effect. Evidence days old can be approved, and finding 1 means only liveness is looked at again before release.

---

### 5. The exported folder cannot run its main commands, and the documents it points to are missing
**Severity: medium** (the first point is already in ISSUES 15.3)

**Files:** `js4/memory.py:13`; `js4/policy.py:32`; `js5/proposal.py:41`; `js4/run.py:402`; `js5/evalset.py:24`; `js5/signing.py:34`; `js5/claims.py:54`; `js5/links.py:18-21`; `js5/__main__.py:161-168, 251`

**Evidence:**
- **Data from outside the folder:** `DAY1_DIR = policy.ROOT.parent / "js3-filter-tool-score" / ...`. That folder isn't in the export, and these lines read it with no fallback:
  - `python -m js5 propose` stops with FileNotFoundError at proposal.py:41.
  - `python -m js4 run` stops at run.py:402, but only after collecting from the boards, making up to 72+ Claude calls, and writing new versions of `notes/notes.json` (steps S5/S6). That leaves notes for a run that never finished.
- **No setup instructions:** there is no README, requirements file or run guide. The code and records refer to one anyway: "README: toolchain" (signing.py:34); "The README must give the discovery command" (ISSUES:74-76); "README and STRANGER-RUN must show the allowed values" (ISSUES:553-555).
- **Contract tests need a specific command:** they only run via `python -m unittest discover -s tests` (ISSUES:71-76), and nothing in the folder says so.
- **Referenced files that are absent:** APPROVAL.md, REGISTER.md, PLAN.md, FILTER.md, FRICTIONAL.md, `packet/audit-note.md`, `evidence/audit/reviewer-findings.md` and `evidence/claims.json`.
- **`python -m js5 claims`** crashes because `evidence/claims.json` is missing.
- **`python -m js5 links`** scans a `packet/` folder that doesn't exist. It prints "0 links, 0 not OK" and exits 0, a pass with nothing checked.
- **Read policy wording:** the docstring says "reads only inside this folder", but `READ_ALSO` permits a sibling folder.

**Consequence:** Someone outside the project can't reproduce the supervised run or the proposal from this export. The link check gives false assurance.

---

### 6. The "independent" checker passes a proposal that the gate treats as permanently revoked
**Severity: medium**

**Files:** `check/fingerprint_check.py:21, 136-141`; `js5/gate.py:178-188`

**Evidence:**
- The checker only looks at approvals: `if r.get("run_id") == prop["run_id"] and r.get("decision") == "approve"`.
- The gate refuses on any signed revoke, `"permanently revoked: …"`, and on unsigned holds.

**Steps:**
1. Sign `approve`, then `python -m js5 sign <run> revoke --key …`.
2. `python -m js5 check <run>` → "permanently revoked", exit 1.
3. `python check/fingerprint_check.py runs/<run>/js5/proposal.json` → "CHECK PASSED", exit 0.

An unsigned `hold` gives the same split.

**Consequence:** The two checks disagree on whether the proposal is authorized. Anyone who relies on the checker, as D6 intends, gets a pass for a proposal Siddi revoked. ISSUES 19 notes the checker ignores refusals but says nothing about revocations.

---

### 7. Blocked releases and refused signatures never reach the refusal log
**Severity: low–medium**

**Files:** `js4/policy.py:1-6`; `js5/__main__.py:216-218, 226-229, 258-260, 273-276`

**Evidence:**
- D5 says: "Any unauthorized action should be blocked and logged."
- These refusals only `print(...)` and `return 1`, without calling `policy.log_refusal`:
  - "release refused: the shortlist is not released without a counting approval"
  - "refused: … has no passphrase"
  - "not recorded: the signature does not verify"
  - release blocked by the liveness recheck
- `evidence/refusals.jsonl` doesn't exist in the export, even though ISSUES 16–18 record real release and signing refusals.

Whether "release without approval" counts as an unauthorized action is a judgment call. If it does, those refusals leave no record.

**Consequence:** Attempts to release without approval, or to sign with an unprotected key, leave no audit trail.

---

### 8. Reconsidered postings show a "change" that didn't happen
**Severity: low** (already in ISSUES 15.1, not fixed)

**Files:** `js5/reconsider.py:38-39`; `runs/2026-12-20T02-52-00Z/js5/proposal.json`

**Evidence:** `[... for f in EVIDENCE_FIELDS if old.get(f) != new.get(f)]`. Postings carried over from JS5 have no `content_sha256`, so all 7 with fresh evidence show `content_sha256: None -> <hash>`, even though the text is byte-identical. The seeded R1 inherited the same false change (ISSUES 21).

**Consequence:** Siddi sees a requirements change that never happened. It can also undermine reading 6 ("no new evidence → stays deferred") for postings from before the field existed.

---

### 9. CONTRACT.md is out of date and contradicts itself
**Severity: low**

**Files:** `CONTRACT.md:4-14, 19-21, 260-294`

**Evidence:**
- It says "83 contract tests" and "all 120 tests pass". The tests folder now has 130 test methods, with 84 contract tests per ISSUES 08 and 20.
- The D5 table lists 19 tests, but `test_contract_d5_permissions.py` has 20. `test_the_independent_check_starts_only_ssh_keygen_verify` appears nowhere in CONTRACT.md.
- It also claims the tables were built by "a script [that] stops if any test is missing from the tables". The missing test shows that script wasn't re-run, or doesn't do that.
- `test_location_gate`, `test_years_gate`, `test_release_recheck` and `test_seeded_separation` are also missing from the tables.
- `SOURCES.md:68-73` still has an unfinished "To add before submission" list, and its Data section leaves out the 2026-12-20 collections and the JS3 data from outside the folder.

**Consequence:** A grader who checks the tests against the contract will find they don't match.

---

### 10. The passphrase requirement can't be verified, and the check treats any error as "has a passphrase"
**Severity: low** (partly unsure)

**Files:** `js5/signing.py:59-65`; `tests/contract_helpers.py:61`; ISSUES 17–19

**Evidence:**
- `key_is_encrypted` returns `r.returncode != 0`, so any failure of `ssh-keygen -y -P ""` is read as "has a passphrase".
- Verification has no way to tell how a signature was made. The test helper signs directly with `ssh-keygen -Y sign … -P passphrase`, skipping `js5 sign` entirely.
- The real key sat listed in `allowed_signers` with no passphrase for about four hours (ISSUES 17–19).

**Unsure:** I think passing a `.pub` path while the key is loaded in ssh-agent would get past the check and sign without a prompt, but I could not confirm that without running it.

**Consequence:** D4's "passphrase-protected" is a convention, not a guarantee.

---

### 11. A timestamp without a timezone crashes `check` and `release`
**Severity: low**

**Files:** `js5/gate.py:140-144, 185, 191, 217-221`

**Evidence:** `_when` uses `datetime.fromisoformat` and only catches parse errors. Hold records are unsigned and can be appended by anyone.

**Steps:** Append an unsigned revoke with the current fingerprint and `"signed_at": "2026-12-20T05:00:00"` (no offset) to a register that already has a signed approval. `python -m js5 check` then raises `TypeError: can't compare offset-naive and offset-aware datetimes`.

**Consequence:** The gate fails safe, but crashes instead of giving a reason.

---

### 12. The memory and notes store can get stuck after a crash
**Severity: low**

**Files:** `js4/store.py:72-77`

**Evidence:** The snapshot is written first with `open(frozen, "xb")`, and the file is only swapped in afterwards. If the process dies between the two, `versions/vN+1.json` exists but the working file is still at vN. Every later write then hits FileExistsError, which isn't treated as a stale write. Policy forbids deleting history, so the fix needs a manual edit that the rules forbid.

**Consequence:** The agent stops working until someone breaks its own rule by hand.

---

### 13. The held-out "changed since last run" flag ignores code changes
**Severity: low** (already documented in `eval/README.md:110-116`)

**Files:** `js5/evalset.py:98, 178-181`; ISSUES 20

**Evidence:** `AGENT_CONFIG_GLOBS = ("config/*.json", "prompts/*.md", "data/persona_resume.json")`. `js5/__main__.py` already differs from the held-out record.

**Consequence:** A later held-out run on changed code would not be flagged as unclean.

---

### 14. Privacy
**Severity: low**

**What I checked:** I searched for unredacted Windows user paths, account names, short paths and e-mail addresses. I found **no** leftovers. Every path reads `C:\Users\<USER>\…`, and the persona's contact details are clearly fictional (`example.com`, a 555 phone number).

**Remaining points:**
- `js4/http.py:20` sends `User-Agent: js3-job-search-agent (INFO 7375 course project)` to three third-party job boards, which identifies the course.
- `evidence/HISTORY-SANITIZED.md:16-18` records that an unredacted backup bundle and `refs/original/` are kept on the student's machine. I can't check those from here. They stay a risk if the repository is ever mirrored or the bundle is shared.
