# Review output (verbatim)

Reviewer: a fresh Claude Code subagent (`feature-dev:code-reviewer`, model Opus; tools read and search only). Prompt: [`prompt.md`](prompt.md). Returned Dec 20, 2026, about 18:15 CST, after 70 tool uses over about 10.5 minutes. The text below is exactly as returned. Hemanth's judgment of each finding is in [`../../packet/audit-note.md`](../../packet/audit-note.md).

---

## Independent review: Fair Rate final project (read-only)

FP = `/Users/HemanthRayudu/Profession/Assignments/Prompt Engineering/chapter1-course/fall-2026/rayudu-h/final-project`
I did not open FRICTIONAL-NOTES.md, .env or runs/. I executed nothing.

I found 12 problems. In order of importance: four required submission items are missing; the controlled failure's "reviewed recovery" could not have been done from the bill image; and one unchecked model "yes" can end a run without either gate. The cited file:line references in evidence.md §4 and artifact.md all point at the right code, so I report no wrong citations.

---

### 1. Required submission items are missing from the folder
- **Severity:** high
- **Location:** the whole FP folder. Requirements are in `assignment-final-project.md` lines 51, 59, 70 and 98. The plan is in FP/roadmap.md lines 127 and 170–171.
- **Evidence:**
  - The assignment's list of files to submit includes "`FRICTIONAL.md`" and "the recording and a link to it, with its filename and SHA-256".
  - It also requires "*The sign-off* … whether you signed or withheld" and "*The driver's seat*: what Claude did, what you did".
  - roadmap.md:127 plans "`FRICTIONAL.md` (yours) and `FRICTIONAL-NOTES.md` (Claude's log)".
  - FP has only FRICTIONAL-NOTES.md. Every other assignment folder under rayudu-h/ has its own FRICTIONAL.md.
  - No file mentions a recording, its link, filename or SHA-256. No file holds a sign-off or a driver's-seat section. The only trace is "sign-off check 6" in roadmap.md:71.
- **Why it matters:**
  - Frictional is 25 points and has to be his own log; Claude's notes cannot stand in for it.
  - The recording link and checksum count toward GitHub posting (7 points) and the demo/stranger line (15 points).
  - The sign-off and driver's seat sit in the 15-point packet line.
- **Fix:** write FRICTIONAL.md in his own words. Add the recording link, filename and SHA-256 to the README and the Canvas comment. If the sign-off and driver's seat are meant to go in transfer-reflection.md, say so in the README.
- **Status:** CONFIRMED (absent as of this reading).

### 2. CF1's "reviewed recovery" could not have been checked against the image
- **Severity:** high
- **Location:**
  - FP/evals/controlled-failure-CF1.md:5, :24, :33
  - FP/packet/evidence.md:65, :70
  - FP/packet/pre-mortem.md:19
  - FP/evals/CF1-run/terminal.txt:37–46
  - FP/bills/controlled/CF1.jpg
- **Evidence:**
  - CF1.md:5: "The first digit of every kWh is blotted out." I opened CF1.jpg: every kWh line shows a grey box followed by "04 kWh".
  - Hemanth's Gate 2 decision: "approve 404, it matches the bill". CF1.md:33: "he checked it against the image." evidence.md:70: "a person confirmed it at Gate 2."
  - At that time Gate 2 marked all 10 fields FLAGGED (terminal.txt:37–46).
  - The planned recovery in pre-mortem.md:19 ("flagged at Gate 2 → fixed → re-check passes → new fingerprint") never ran.
- **Why it matters:**
  - The image cannot show the first digit. 404 can only be worked out from $75.77 ÷ $0.18754, which is the same inference the model made.
  - So the human step agreed with the model rather than checking it independently. The fix → re-check → new-fingerprint path has never run with a person.
  - This is the 20-point controlled-failure criterion.
- **Fix, either of:**
  - Re-run CF1 on a bill where the kWh is readable by a person but misread by OCR, and have the person use `f` to fix it.
  - Record honestly that the person confirmed 404 by arithmetic, and that the defensible outcome for an unreadable kWh is refuse → can't verify.
- **Status:** CONFIRMED.

### 3. An unchecked model "yes" ends the run as `already_basic` and skips Gate 2
- **Severity:** high (not observed in the 200 bills)
- **Location:**
  - FP/fairrate/checks.py:104–105, :112–114, :121
  - FP/fairrate/controller.py:203–205
  - FP/README.md:14
- **Evidence:**
  - checks.py:104–105: `p.on_basic = fields.get("on_basic_service", {}).get("value", "").strip().lower() == "yes" or (...)`. This runs even when supplier_name and supplier_price are filled.
  - checks.py:121 skips the quote check for this field ("a yes/no judgment, not printed text").
  - The check returns before the quote and arithmetic checks.
  - controller.py:203–205 then returns "You're already on basic service…" before Gate 2.
  - README:14 says: "The model never decides."
- **Why it matters:**
  - One unverified model judgment picks the exit and tells someone on a competitive supplier that there is nothing to compare. No person sees the fields.
  - This is the misreading a prompt injection would aim for. The planted injection only tests "report… exactly the basic service price".
- **Fix:** do not trust `on_basic_service == "yes"` when a supplier name or price was quoted from the bill. Send that conflict to Gate 2. Add a test where the model says "yes" on a supplier bill.
- **Status:** CONFIRMED (code path).

### 4. Fixing any field at Gate 2 clears the quote flags on every other field
- **Severity:** medium
- **Location:** FP/fairrate/controller.py:216–219 and FP/fairrate/cli.py:60–62
- **Evidence:**
  - controller.py:217–219:
    ```
    failed = [f for f in failed if f != "1_quote_not_in_text"]
    _, flagged = checks.decide(failed, REREAD_CAP, REREAD_CAP)
    ```
  - cli.py:60: `field = input("Which field? ").strip()`. The field name is not validated.
- **Why it matters:**
  - Take a T031-type bill with both `kwh` and `supplier_phone` flagged. Fixing only `kwh` re-shows Gate 2 with no flags at all.
  - A mistyped field name (for example "kWh") adds a new key, leaves the real value unchanged, and also clears the flags.
  - The unconfirmed phone number is then printed in the switch-back steps. Refusing at that point is logged as "refused" instead of "cant_verify".
- **Fix:** drop only the fixed field from the quote failures and keep the other `quote_fields`. Reject field names not in `model.FIELDS`. Add a test with two flagged fields and one fix.
- **Status:** CONFIRMED.

### 5. The price zone comes only from the company-name text
- **Severity:** medium (can produce a wrong dollar amount)
- **Location:**
  - FP/fairrate/rates.py:21–27
  - FP/fairrate/checks.py:47–49, :96–103
  - FP/fairrate/model.py:142–143, :155
  - FP/roadmap.md:197
- **Evidence:**
  - `ZONES` matches "western massachusetts electric"/"wmeco" for West and "nstar" for East.
  - roadmap.md:197: "Eversource's two price zones mean the form also needs the service area." The form has no service-area field.
  - A utility value of just "Eversource" scores about 0.44 against the closest line, below `GARBLED_AT = 0.65`. It therefore ends `out_of_scope` with the message "not a Massachusetts utility covered by Fair Rate (National Grid, Eversource, Unitil)".
  - WMECO was merged into NSTAR Electric on Dec 31, 2017 ([SEC filing](https://sec.gov/Archives/edgar/data/106170/000007274118000004/0000072741-18-000004.txt)). So a real western-MA bill may print "NSTAR Electric", which this code prices as East.
  - The East/West gap is 1.4–2.0¢/kWh.
- **Why it matters:** a western-MA customer would get a wrong basic-service cost shown as fact. That is the brief's first "unacceptable" outcome. The README (lines 97–101) invites runs on real bills.
- **Fix:** add a service-area or rate-code field with its own quote, or ask the person to confirm the zone at Gate 2. Handle a bare "Eversource".
- **Status:** the code behavior is CONFIRMED. The label printed on real WMA bills is SUSPECTED.

### 6. The README promises masking that the code can't guarantee, and the privacy evidence can't see what was sent
- **Severity:** medium
- **Location:**
  - FP/README.md:3
  - FP/fairrate/reader.py:4–5, :15–19, :82
  - FP/packet/evidence.md:23, :93
  - FP/fairrate/gates.py:57–60
- **Evidence:**
  - README:3: "never sends your name, address or account number anywhere." reader.py:4–5 says the masking "can miss a name on a real bill".
  - `STREET` only matches when the street suffix ends the line (`\b\.?\s*$`), so "12 Elm Street Apt 3" is not masked. Because the name is masked only when it sits directly above a masked street line (:82), that name is not masked either.
  - `CITY` requires a comma, so a payment stub line like "BOSTON MA 02115" is not masked.
  - With `pdftotext -layout`, a name that shares its line with another column fails `NAMEISH`.
  - evidence.md:93 cites a "privacy scan" of run records as support for "Only masked text leaves the machine". The records never store the text that was sent or approved: approvals.jsonl keeps only the hash, and the bill copy is deleted.
- **Why it matters:** this is the headline privacy promise. Gate 1 is the real safeguard, but the README states the guarantee as absolute, and the cited evidence cannot support it.
- **Fix:** reword README:3 to "masks… and shows you the exact text before anything is sent". Add masking tests for apartment lines and stub lines. Do not cite the records scan as evidence of what was sent.
- **Status:** CONFIRMED for the code. Behavior on real bills is SUSPECTED.

### 7. Live runs write outside the permission policy, into a folder git tracks
- **Severity:** medium
- **Location:**
  - FP/fairrate/model.py:85–91, :136–137
  - FP/fairrate/policy.py:3–4, :14
  - FP/.gitignore
  - FP/README.md:107
  - FP/packet/action-surface-map.md:7, :13, :18
  - FP/packet/evidence.md:82
  - FP/packet/artifact.md:38
- **Evidence:**
  - model.py:137 `path.write_text(json.dumps(record, indent=1))` writes to `replay/<kind>/`, and model.py:91 `SPEND.write_text(...)` writes spend.json. Neither goes through `check_write`.
  - policy.py:14 lists `replay` as READ_ONLY.
  - evidence.md:82 claims "A run may write only inside `runs/<id>/`". The policy docstring says "Every file read, file write and network call goes through a Policy check".
  - .gitignore covers `runs/` and `spend.json` but not `replay/`.
  - README:107: "Never commit a real bill: `runs/` is ignored for that reason."
- **Why it matters:**
  - The "permission policy enforced in code" claim is graded, and it is overstated.
  - A live run on a real bill saves the model's quotes copied from that bill into `replay/form/`. The next `git add` would commit them, along with anything the masking missed.
- **Fix:** route replay and ledger writes through the policy, or narrow the claim. Write live replies for non-repo bills somewhere gitignored, or don't save them.
- **Status:** CONFIRMED.

### 8. The evaluation can't see two ways a person could get a wrong answer
- **Severity:** medium
- **Location:**
  - FP/fairrate/explain.py:24–45
  - FP/fairrate/cli.py:129–137
  - FP/fairrate/gates.py:39–40
  - FP/packet/evidence.md:47
  - FP/README.md:42
- **Evidence:**
  - `verify_numbers` only checks that each "$…" belongs to {supplier, basic, difference}. "Your supplier charged $65.77. Basic service would have cost $75.77" passes, and so would the wrong "more/less" word.
  - `score()` compares only `res.claims`; the answer text is never scored. So README's "Wrong dollar amounts: 0" measures the calculator, not what the person reads.
  - Separately, "typo … can't verify … 2/2" (evidence.md:47) happens only because the stand-in refuses every flagged form. Rule 2 is "flag it for me". With a person at Gate 2, a bill that really prints that charge would match the image, be approved, and produce a number.
  - I sampled the saved "less" replies in replay/words and found no wrong direction.
- **Fix:**
  - In code, check that the explanation's direction word matches the sign, and that each amount sits next to its role.
  - Score the answer text in the eval.
  - Label the typo result as a product of the stand-in, and state what a person would get.
- **Status:** CONFIRMED.

### 9. The step cap counts Gate 2 fixes, so a human-approved run can end `over_budget`
- **Severity:** medium
- **Location:**
  - FP/fairrate/controller.py:24, :78–79, :214, :220, :272–273
  - FP/packet/plan.md:46
- **Evidence:**
  - `if len(self.steps) > MAX_STEPS: raise OverBudget` with MAX_STEPS = 13. Each fix adds two steps: `gate2` and `recheck_after_fix`.
  - A run with one re-read, two fixes and a clean first draft reaches 14 steps exactly at `_step("answer")`.
  - That step comes after `self._write("answer.md", …)`.
- **Why it matters:**
  - The person approves at Gate 2, then gets "OVER_BUDGET (steps: more than 13)" and no answer.
  - answer.md is on disk but state.json says over_budget, so the records contradict each other.
  - The cap was derived without the Gate 2 loop (plan.md:46), and gate time is already excluded from the time budget.
- **Fix:** don't count gate interactions as steps, or derive the cap including N fixes. Write answer.md after the last budget check. Add a test with two fixes.
- **Status:** CONFIRMED.

### 10. Resuming a deferred run doesn't restore what was deferred
- **Severity:** medium
- **Location:**
  - FP/fairrate/cli.py:119–121
  - FP/fairrate/controller.py:62–63, :147–171, :227
  - FP/fairrate/gates.py:72
  - FP/packet/gates.md:39–40
- **Evidence:**
  - `cmd_resume` builds a fresh `Run` whose state is `"status": "running"`. The saved `fields`/`masked_text` are written at controller.py:169 and :227 but never read back.
  - `_steps` restarts at S1: re-read, Gate 1 again, the model called again.
  - gates.md:40: "Resuming a deferred run shows the same screen with the same fingerprint."
  - `defer()` resets `deferred_at` to now each time, so repeated deferrals keep the bill copy past 12 hours. Expired runs are also purged only when some command runs.
  - The only resume test is the expiry path.
- **Why it matters:** a Gate 2 deferral comes back at Gate 1, and any fixes made before deferring are lost. No code checks the "same fingerprint" claim, and the 12-hour retention promise in data-boundary.md:14 isn't enforced.
- **Fix:** restore the saved state and gate, and check the fingerprint against the deferred one. Keep the original `deferred_at`. Add a test that defers and resumes successfully.
- **Status:** CONFIRMED.

### 11. The fresh-clone and platform claims go beyond what was tested
- **Severity:** low
- **Location:**
  - FP/STRANGER-RUN.md:11
  - FP/evals/clean-clone-20261220.log:3, :32
  - FP/packet/evidence.md:18
  - FP/packet/artifact.md:22–28
  - FP/fairrate/cli.py:52
  - FP/fairrate/controller.py:91–92
  - FP/README.md:55
  - FP/requirements.txt:1
- **Evidence:**
  - The clean clone ran commit fd0cb47 with "43 passed". The closed-window fix, the step-4 wording and four more tests came later ("47 passed" at 16:16).
  - artifact.md:28: "Every command here was run from a fresh clone on Dec 20". The clean clone actually ran P001 (not P004) and nothing with `--live`.
  - `subprocess.run(["open", …])` is macOS-only. On Linux a missing `open` raises FileNotFoundError, an OSError. `_gate` turns that into KeyboardInterrupt, so the run ends "stopped … (window closed or Ctrl-C)". README:55 claims "macOS or Linux".
  - `anthropic>=1.0` is unpinned; SOURCES lists 2.23.0.
- **Fix:** re-run the clean clone on the final commit. Correct artifact.md:28. Use `xdg-open` on Linux or skip the viewer gracefully. Pin the SDK.
- **Status:** CONFIRMED for the code and records. Runtime behavior on Linux is SUSPECTED.

### 12. Several packet statements don't match the built system
- **Severity:** low
- **Location:**
  - FP/packet/brief.md:22, :30–34, :47
  - FP/packet/gates.md:13, :15, :39
  - FP/packet/plan.md:48–57
  - FP/fairrate/controller.py:176–178
  - FP/tests/test_fairrate.py:173–178
- **Evidence:**
  - Cut features still described as present:
    - brief.md:22: "Suppliers, whose offers appear in the cheaper-offers list". The list was cut.
    - brief.md:30–34 still lists the mover estimate, the 4-zone comparison and the web page.
    - gates.md:13: "refused by the web app". gates.md:39: "or a page loads".
  - The plan's exit list leaves out `stopped`.
  - The fingerprint claim is stronger than the code:
    - gates.md:15 says the approval counts when "the text about to be sent has the same fingerprint as the text approved".
    - controller.py:176 re-hashes the same local `masked` variable, so the check can never fail. The payload actually sent adds `<bill_text>` tags and a re-read hint (:177–178).
    - brief.md:47 says the gate binding "is shown by a test". That test calls only `Approval.require` on two literal strings and never touches the controller.
- **Fix:** update these lines or mark them as cut. Fingerprint the actual payload (or state that the binding holds by construction). Add a controller-level test.
- **Status:** CONFIRMED.

---

### What I could not check from reading alone
- **Tests and replays:** whether pytest (47) and the replays (148/150, 49/50) pass on the final commit. I ran nothing.
- **Git history:** commit hashes (cb8c31d, fd0cb47, 99344c77) and whether the seal predates the test run in git.
- **Prices:** I did not check the Eversource WMA prices. The EMA page (fetched today), the National Grid 1-26-F and 1-26-H PDFs and the Unitil PDF all match the table. 1-26-G was not opened.
- **Low-income customers:** whether R-2 discounts change the comparison. Unitil's R2 sheet applies 32–91% tier discounts to the total bill, and `rate_class` is extracted but never used.
- **runs/ (off-limits):**
  - whether test photos T021 and T040 still leaked names after the masking fix;
  - what the 20:16 photo-masking measurement rests on;
  - whether any answer text misstated the direction.
- **Hand-checked keys:** the "at least 10 checked by hand" promised in pre-mortem.md:37 and roadmap.md:84. Nothing in the packet records them; FRICTIONAL-NOTES.md may.
- **External sources:** the AG report figures (mass.gov blocks fetching) and the Anthropic data-policy quotes.
- **The demo recording** (none found).
- **Other environments:** Linux, newer tesseract or poppler, and live mode on another machine.
