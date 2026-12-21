# Review 1: independent review of the core modules (2026-12-20)

- **Reviewer:** a fresh Claude subagent (Claude Code `ecc:code-reviewer` agent type), started 2026-12-20 about 03:50 ET, given only file paths and the list of questions below. It was not given my conclusions.
- **Reviewed at commit:** `38141d3`, plus `d77da68`, which only added eval data.
- **Brief given to the reviewer, in short:** find false negatives and false positives in `checkTailored`, gate bypasses, policy bypasses, loop bugs, contract and test mismatches, and security issues, each with a reproducing input.
- **Label:** this is **model output**. Its findings are reproduced below; only the scratch-script path has been removed. The reviewer ran about 50 probe inputs with a scratch script outside the repo, which is not kept.
- **Predictions before this review:** none were written. The audit predictions are written before review 2 (see `packet/09-audit-note.md`).
- **Judgment:** each finding is judged genuine or false positive in `audit/judgments.md`.

---

## Report

Review of core modules, tests and CONTRACT.md. `npm test` passes 36/36. I also ran about 50 probe inputs against the real modules. Every "PASS" or "valid" below was observed, not inferred.

**R0 (high, process).** No file outside `core/` imports `core/*`. `app.js` uses `pipeline.js`, so the tested check, gate, policy and loop are not what the app runs. Either wire them in or say so.

### 1. False negatives in checkTailored (fabrication passes)

- **R1 (high) trace.js:11.** Single-capitalised technologies are never terms. `Kubernetes`, `Terraform`, `Kafka`, `Redis`, `Rust`, `Java`, `Django` and `Snowflake` have no inner capital, digit, `+#` or inner dot.
  - `Built a FastAPI service on Kubernetes streaming answers to 300 internal users` returns PASS.
  - `... with Terraform and Kafka and Rust ...` returns PASS.
  - Lowercase `graphql` also PASSes.
  - The "sentence-start capital" test bakes this in, and the "Kubernetes K8s" test only fails because of `K8s`.
  - Fix: a capitalised or unknown word must be in the master or a stop-word list.
- **R2 (high) trace.js:5.** Non-ASCII digits and letters bypass the checks.
  - `answers to １０００ internal users` (fullwidth digits) returns PASS.
  - `ＧｒａｐｈＱＬ` returns PASS.
  - Spelled-out numbers PASS: `three thousand internal users`.
  - Fix: NFKC-normalise, reject zero-width characters, and reject number words (hundred, thousand, million, dozen, twice, double, triple, tenfold...).
- **R3 (high) trace.js:35.** Numbers are checked as a set, not bound to what they quantify.
  - `300 internal users` becomes `300 enterprise customers` and PASSes.
  - `over 300 internal users` and `300+ internal users` PASS.
  - Swapped inside one bullet: source `Cut latency 40% and served 300 users`, text `Cut latency 300% and served 40 users` returns ok:true.
  - Fix: bind each number to its unit word, and ban inflation words unless the source has them.
- **R4 (medium) trace.js:37.** The term check is master-wide, not source-bound. Intern bullet e1b2 rewritten as `Cut React page load time by 40% by tuning PostgreSQL queries` returns PASS, though `PostgreSQL` is only under e2. Fix: check terms against the source bullet plus master skills.
- **R5 (medium) trace.js:44.** The summary has no semantic guard.
  - `Staff engineer who led teams of engineers and owns architecture...` returns PASS.
  - `Expert in Kubernetes and Terraform` returns PASS.
  - Title inflation is never checked.
- **R6 (medium) trace.js:24.** `checkTailored({})` and `checkTailored([])` return ok:true. In agent.js a model reply of `{}` is saved as `ready`. Fix: require every master experience id to be present.
- **R7 (medium) trace.js:31,40.** Banned words are an ASCII prefix match.
  - `Lever\u200Baged` (zero-width) PASSes.
  - `Utilize` PASSes when the list holds `utilized`.
  - Fix: strip zero-width characters, NFKC-normalise, match stems.
- **R8 (low).** Only U+2014 and U+2013 are caught. U+2212, U+2012 and `--` pass. Skills are not run through `text()`.
- **R9 (low).** No cap on bullet count, duplicate `src` reuse or bullet length.

### 2. False positives (truthful tailoring failed)

- **R10 (medium) trace.js:10-11.** The tokenizer is too crude.
  - `30-rule` is flagged, and so is `e.g`.
  - `CI/CD pipeline and REST APIs and SQL` gives `CD, REST, APIs, SQL`.
  - A lone `+` is flagged, as are `~300`, `Full-Stack`, curly-quoted `“Shelf”`, `#1` and `$300`.
  - These push the model into the one repair call and then `check-failed`.
- **R11 (medium) trace.js:35.** Numbers are compared as raw strings: master `1,000` against tailored `1000` gives `new-number`, and so does `1.50` against `1.5`.
- **R12 (medium) trace.js:31.** Banned words are matched as a prefix: banned `use` flags `users` (observed), and `lead` would flag `leadership`.
- **R13 (low).** An en-dash range in the master (`30–40%`) can never be copied faithfully.

### 3. Gate bypasses (gate.js)

- **R14 (high) gate.js:20-25.** Decisions are unsigned plain objects. `check({decision:'approve', at:T0, proposal:p}, current, T0)` is valid without `decide()`. Anyone who can construct or mutate `d` can approve anything. Fix: issue decisions only from the UI, or sign them, or at least freeze them.
- **R15 (medium) gate.js:27.** `at` is only upper-bounded. A future `at` is valid 400 days later, negative age passes, and `createdAt` is never read.
- **R16 (medium) gate.js:13-14.** `jobId` is not bound, and `jdHash` covers only the description.
  - An approval is valid against `{...JOB, id:'x', company:'Evil', url:'https://evil'}`.
  - Empty descriptions all hash `sha256('')`.
  - An undefined `html` hashes as `'undefined'`.
- **R17 (low) gate.js:28.** A missing `d.proposal` throws a `TypeError`. It fails closed by accident.
- **R18 (low).** The gate hashes whatever html the caller passes, so the UI must print exactly the approved string. Refuse and defer have no state in gate.js.

### 4. Policy bypasses (policy.js:3)

- **R19 (medium).** The never-list only matches `_`-delimited names. `applyToJob`, `submitForm`, `send-email`, `apply-job`, `easyApply`, `postMessage`, `deleteAll`, `login2`, `sendmail` and `reply` all RAN when allowed. Fix: normalise camelCase and kebab-case, substring-match, and add reply, mail, publish, upload, signin, logon.
- **R20 (low).** Arguments are not inspected, and the log omits args and failures.

### 5. Loop bugs (agent.js)

- **R21 (high) agent.js:7,49.** The budget fails open: undefined or NaN fields override the defaults. With all three limits undefined, the loop made 6 calls for 6 jobs.
- **R22 (medium) agent.js:91,94.** `seen` is set before `save_local`. If the save throws, the loop rejects with no stop reason and the job is lost after the model spend.
- **R23 (medium) agent.js:80-89.** A failed repair call discards the first result: no record, not seen, and the next run pays again.
- **R24 (medium) agent.js:67-71.** `read_job` runs before the cheap screens (5 excluded titles caused 5 reads), and no budget bounds `read_job`.
- **R25 (medium) agent.js:62,78.** The deadline is checked only between jobs, so a hung `ask_claude` blocks past it.
- **R26 (low-medium).**
  - One `search_jobs` failure gives `tool-errors` (the contract says 3 in a row).
  - A non-array `found` throws a `TypeError`.
  - A skipped job does not reset `errors`.
  - A job with neither `id` nor `url` gets key `undefined`.
  - `read_job` and tailor errors leave no record.
  - Skipped and `check-failed` jobs stay in `seen` forever.
  - When the repair is skipped for budget, the stop reason is `no-candidates`.

### 6. Contract versus code, and tests

- **R27 (low).** C5 says deterministic, but `quickReject` uses `Date.now()`. Skill `Go` matches the word "go". If `minSkills` is NaN, every job passes.
- **R28 (low).** C2's 24 hours are measured from the decision, not `createdAt`.
- **R29 (low).** C4 does not mention `read_job`.
- **R30 (medium, tests).** `!s.approved` is vacuous. "Never approves" is untested.
- **R31 (medium, tests).** The term test would pass even if single-capital words were never flagged. No unicode, number-word, `1,000` or `CI/CD` tests.
- **R32 (low, tests).** Never-list test uses snake_case only.
- **R33 (low, tests).** No gate test for a forged decision, future `at`, the 24-hour boundary, `jobId` or an empty description.
- **R34 (low, tests).** The contact test does not check name or location.
- **R35 (low, tests).** The 3-errors test throws only from `ask_claude`.
- **R36 (low, tests).** `read_job` is never exercised.
- **R37 (low, tests).** The deadline test does not cover a mid-job overrun.

### 7. Security

- **render.js: correct.** Every value is escaped. Optional hardening: a CSP meta in `printable`, since app.js:199 injects a script for PDF.
- **R38 (medium) agent.js:28.** A JD can contain `</job>` and close the data block. Title, company and location are not length-capped.
- **R39 (low) agent.js:38.** The repair prompt puts raw model output and flagged tokens in the trusted section.
- **R40 (medium, design) master.js:28.** The master comes from a model call, and nothing checks it against the uploaded text. Fix: trace master numbers and terms against the raw upload.
- **R41 (low).** `forModel` strips contact details correctly, but bullet text can still contain emails or URLs.

### Areas that look correct

- render.js escaping and the fact-copying design.
- Hash comparison and reason ordering for a genuine `decide()` object.
- The `PolicyError` path and logging of denied calls.
- Seen jobs skipped before any model call, `max-calls` never exceeded, and model text never ending the loop.
- The `unknown-source`, `unknown-entry`, `new-skill`, `dash` and plain `new-number` cases.
