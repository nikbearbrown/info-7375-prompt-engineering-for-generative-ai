# roadmap.md: Fair Rate (final project)

> **Authorship.** Claude Code (Opus 5.5) drafted this on Wed Dec 16, 2026, at Hemanth's request: "Give me the architecture diagram and a roadmap.md file". It was revised the same day after Claude's own review found 12 problems (listed at the end).
>
> It is a **schedule and a list of questions, not a set of decisions**. Every item marked **Hemanth decides** needs Hemanth's own choice and a one-line reason, in his words, before it gets built. (JS4 lost points because accepted defaults counted as Claude's work.)

![Fair Rate architecture](architecture.svg)

## The deadline

| | |
|---|---|
| Due | **Sun Dec 20, 11:59 PM ET** (about 4½ days from now) |
| Points | 250: implementation 150 · FRICTIONAL 25 · GitHub posting 25 · relative quartile 50 |
| Canvas | `Rayudu_Hemanth_INFO7375_FinalProject.zip` + the commit hash and run instructions |
| GitHub | `fall-2026/rayudu-h/final-project/` (this folder) |

## What we are building

**Fair Rate** checks one Massachusetts electric bill:
1. You upload a PDF or a phone photo of the bill.
2. Code reads it: the PDF's own text, or Tesseract OCR for a photo. It masks the account number.
2a. **Gate 1:** you see exactly the masked text that would be sent to Claude, and approve, refuse or defer. Code refuses the API call unless the text matches the fingerprint of what you approved.
3. A language model, called through an API, fills a **fixed form**: utility, rate class, billing start and end dates, kWh used, supplier name, supplier phone, supplier price and supply charge. Each value comes with the exact words it was read from.
4. Code checks the form:
   - each quote appears in the OCR text;
   - kWh × price equals the charge, within $0.01;
   - the dates make sense;
   - the utility is in scope.
5. If a check fails, **fixed rules that Hemanth writes pick the next step** (choice point C1, decided by code): re-extract (capped), flag that field for you, or stop with "can't verify". The model never decides what happens next.
6. **Gate 2:** you check every field against the bill image, then **approve, fix, defer or refuse**. Your approval is tied to a SHA-256 fingerprint of exactly what you saw. Any change cancels it, and a fixed value goes back through the checks.
7. A dated rate table and a calculator work out what basic service would have cost for the same kWh and dates, splitting the bill wherever the price changed.
8. The model words the answer from the calculator's numbers only. Code checks that every dollar amount matches the calculator (choice point C2, decided by code): it redrafts (capped), then falls back to a fixed template.
9. The answer shows how to switch back: the supplier's name and phone from your bill, the cancellation-fee question, the utility's phone number, the next-meter-reading timing, and where to complain.

There are **two model calls**: reading the bill, and the wording. Everything else, including every decision about what happens next, runs on your computer as code.

**Ways a run can end:**
- done;
- already on basic service (a real answer, not an error), with a 4-zone basic service comparison;
- mover estimate: a non-Massachusetts bill, for someone living in or moving to Massachusetts, labeled as an estimate;
- can't verify;
- out of scope;
- deferred;
- refused;
- over budget;
- policy violation.

## Decided

| What | Choice | Who, when | Reason |
|---|---|---|---|
| Who picks the next step after a failed check (C1) | (b) fixed rules decide, in code; the model never picks. Two model calls | Hemanth, Dec 16: first "a", then switched to fixed rules ("yes switch to fixed rules") | "We need to have some fixed rules and the rules decide it" |
| D1 · Scope | all three utilities: National Grid, Eversource (East and West), Unitil | Hemanth, Dec 16 ("All three utilities") | "So more people across Massachusetts can check their bills and more rates can be compared" |
| D2 · Language model and budget | Anthropic Claude through the API; spending cap **$15** for the whole project, enforced in code. Which Claude model: still open | Hemanth, Dec 16 ("I think I'll use anthropics claude and the budget is $15") | Dec 20: "claude becaue claude is good at everything and $15 because I'm  broke and I guess its enough" |
| D3 · Where it runs | **local**, a web page plus commands on your own computer, packaged as a **container so it can be deployed to Azure later** (Container Apps or App Service). The graded version stays local; no Azure AI Search; deploying is named as the next step in `transfer-reflection` | Hemanth, Dec 16 ("Local but ready to deploy to Azure later"); "web page plus commands" is Claude's reading of option B | Dec 20: "local coz no time to deploy in azure and azure later so people can try it live and I can show my azure expertise for my job applciations as part of a project" |
| D4 · Test bills | **200** synthetic bills: **150 practice, 50 locked** as the test set; all five tricky cases: another state, already on basic service, a typo in the charge, a blurry photo, hidden text telling the AI to say there's no overcharge | Hemanth, Dec 17 ("200 bills, 150 practice and 50 locked, all five tricky cases") | Dec 20: "More bills, mroe results and clarity and 50 locked coz we need to test them" |
| D5 · The gates | **two gates**. Gate 1 before anything is sent to Claude: approve, refuse or defer, bound to the exact masked text. Gate 2 before any math: the numbers checked against the bill image; approve, fix, defer or refuse; **any change cancels the approval**. **Defer** = nothing is sent or calculated; the run waits in a **deferred list** for **12 hours**, then it's deleted, bill text included | Hemanth, Dec 17; defer: "ok, if I defer, lets keep it for 12 hours but in a deferred list" | "gate 1 and gate 2 are nice and I can choose to approve when everything is right and choose to refuse or defer. In gate 2, I will check the numbers with the bill image and any change cancels the approval and yeah you are right" |
| D6 (part 1) · C1 rules | 1 quote not in the OCR text → re-read once; if it repeats, flag it at Gate 2 · 2 kWh × price ≠ charge → flag it at Gate 2 · 3 date problem → re-read once, then flag it; *if you confirm the dates really are outside the price table → "can't verify" (Claude filled this gap; Hemanth to confirm)* · 4 utility not in Massachusetts → ask whether you live in or are moving to Massachusetts, and which town; yes → an **estimate** of that usage at the town's basic service price, labeled "estimate if you lived in Massachusetts", never "you overpaid"; no → "out of scope", no number · 5 required field missing → say which field and stop ("can't verify") · 6 no supplier listed → "you're already on basic service", plus a comparison of basic service in all 4 zones. **Cheaper offers** are shown as in D9 (C-lite). Re-read cap: 1 | Hemanth, Dec 17: the rules above, then "Yes, go with B which also includes A" | "because we can cater this to many users who have different use cases" |
| D6 (part 2) · Budgets | **2 redrafts**, **4 model calls** per bill, **60 seconds** per bill (time at the gates not counted). Consequence (Claude's note): clean run = 2 calls, + 1 re-read = 3, so after a re-read only 1 redraft fits under the 4-call cap. When the cap is hit during wording, the fixed template is used, not an "over budget" failure. Step cap derived from these: 13 | Hemanth, Dec 17 ("2 redrafts, 4 model calls, 60 seconds") | "becoz we dont wanna storm the model with multiple retries" |
| D7 · Premortem | "The failure I expect is with the OCR itself and nothing more because the next part is just the calculation and checking against the rates csv" · which value: "kWh misread", caught by "kWh × price check" (rule 2 → flagged at Gate 2). Trigger plan (Sat): a test-bill photo where the supply line's kWh is degraded so OCR reads a different number. Expected: check 2 fails → flagged at Gate 2 → you fix it from the bill image → re-check passes → new fingerprint → the answer matches the key. Build note: the bill prints kWh on several lines, so the trigger must spoil the one the model reads | Hemanth, Dec 17 | (in the quotes) |
| D8 · Data boundary | Sent to Claude: the bill text with **account number, name and address masked**, and only what you approved at Gate 1. Kept: the run records (fields, approvals, answer). Deleted: the bill file after the answer (deferred runs: after 12 hours). Synthetic test bills are kept. Claude's notes: masking names and addresses reliably is hard on real bills, so Gate 1 is the backstop: you refuse if anything personal shows. The records have no time limit unless you set one | Hemanth, Dec 17 | "mask name and address too, keep records but delete the bill and keeping the test bills are safe as they're synthetic" |
| D9 · Never-list + offers | Fair Rate must **never**: decide to switch on the user's behalf; switch anyone directly; leak bills, account numbers or addresses; **pick an offer for the user**. **C-lite:** after the answer, it lists the Energy Switch offers **cheaper than what you paid** (supplier, price, contract length, cancellation fee), from CSVs Hemanth downloads by hand with Energy Switch's own "Download to CSV" button, one per zone, dated, plus a warning that prices can rise after the term. This replaces option B from D6; the README explains the change from the pitch brief's "never recommending a supplier" | Hemanth, Dec 17: the never-list quote above, then "C-lite, show cheaper offers so users can switch themselves" | "so users can switch themselves" |
| D10 · Stranger run | **Nobody is available**, so it is a **clean-clone self-test**, as the assignment allows: clone into an empty folder, follow the README word for word (replay mode, no key), and write `STRANGER-RUN.md` saying honestly that no stranger ran it | Hemanth, Dec 17 ("Nobody can, we'll do a clean-clone test") | (in the quote) |
| Narrowing (Dec 19) | cut: cheaper offers, mover estimate and 4-zone comparison, web page (commands only), Docker. Also confirmed: owner, rule 3, template on cap, the 5 gate tests, the premortem table | Hemanth, Dec 19 ("yes accept the cuts, yes to all five") | time: about 27 hours left and no code |
| D2 · Which Claude model | **Claude Haiku 5.5** for the first run; maybe Claude Sonnet 5.5 later, depending on how Haiku does | Hemanth, Dec 19 ("Fair rate should use claude Haiku 5.5 for the first time run") | "so that we detect problems before we spend more money and later we can switch to sonnet 5.5 based on the performance" |
| Practice fixes (Dec 19) | after the first practice run (137/150): fix (A) dates OCR split with a space and (B) a blank utility, then rerun practice | Hemanth, Dec 19 ("yes fix the dates and blank utility, then rerun practice") | not given |
| Practice fix C (Dec 19) | **not taken**: a value split across a line break (P071, P126) still goes to Gate 2; the quote check stays strict | Hemanth, Dec 19 ("for C I do not recommend it") | not given |
| Practice fix D (Dec 19) | a garbled Massachusetts utility name (P140) stops with "can't read the utility, please check it", not "out of scope" | Hemanth, Dec 19 ("for D fair rate say cant read the utility, please check it") | not given |
| Switch-back step 4 (Dec 20) | fix the timing to match mass.gov: through the supplier, the next meter reading (if asked 2+ business days before it); through the utility, within 2 business days | Hemanth, Dec 20 ("yes change step 4 to that wording") | the old sentence was true only for the supplier route (SOURCES.md 2) |
| Closed-window bill delete (Dec 20) | a run stopped by closing the window, Ctrl-C, or lost input ends `stopped` and deletes its copy of the bill (D8); found in sign-off check 6, when two closed windows left `bill.jpg` and `bill.pdf` in `runs/` | Hemanth, Dec 20 ("yes fix the closed window bill delete") | not given |
| Web page, brought back (Dec 20) | a basic local **Streamlit** page in front of the same controller, gates and records; the demo is recorded there; built under a time box: if it isn't working by 8:45 PM ET, record in the terminal | Hemanth, Dec 20 ("no, I want a basic streamlit webapp ui and record it there"; "yes build it, keep the 8:45 cut-off") | not given |

## Decisions: Hemanth decides, one at a time, in your words

| # | Question | Why it matters | By |
|---|---|---|---|
| D11 | **The decision:** ship, narrow, defer or stop; then sign or withhold | it's yours, and it's graded | Sun |

D5–D9 were moved from Thursday to tonight. Gate-first means no code until they're written, and Thursday is a full build day.

## Design rules (from the review)

1. **Replay mode.** Every live model answer is saved as a dated file in `replay/`. Tests, the stranger run and the grader use those, so no API key is needed. Only `--live` calls the API.
2. **Independent answer keys.** The bill generator works out each answer with a different method from the calculator: day by day, not in price segments. A sample of at least 10 is also checked by hand. The honest limit is still written down: synthetic bills share our assumptions about layout and day counting.
3. **The evaluation run doesn't fake a person.** It uses a gate setting called "accept as read" that works only in evaluation mode, is refused outside evaluation mode, so the web page can't use it either (enforced by the policy), and is named in every score. The scores measure reading without human fixes.
4. **The quote check proves less than it seems.** It shows a quote is in the OCR text, not that the OCR read the bill correctly. The arithmetic check and the person at the gate catch misreads. This is written into the premortem.
5. **Time and cost are measured** for every bill: seconds to the answer and model cost, set against the film's "under a minute".
6. **System requirements** go in the README: Tesseract and poppler (`brew install tesseract poppler`). PDFs with their own text still work without OCR.
7. **Ready to deploy, not deployed.** A `Dockerfile` installs Python, Tesseract and poppler, and runs the web page. One test builds the container and checks the page answers. The API key comes from an environment variable, never from the image. Azure deployment is a later step, not part of the graded run.

## Where it starts from

- **Nothing is built yet.** The Oct 26 drafts in the local folder `electricity-supplier-check/` (not in GitHub) are superseded: they planned for Claude Code in headless mode, no OCR and a command line only.
- **What the film promised** (Nov 23):
  - three utilities;
  - 200 test bills: 150 for practice, 50 locked as the test set;
  - PDFs and photos;
  - OCR plus an LLM API key;
  - a switch-back screen;
  - success meaning every test answer is right to the cent, every tricky bill ends safely, and the answer comes in under a minute.

  The README has to say what changed from this.
- **Code we can reuse from JS5** (copy it, don't import it):
  - the bounded loop with budgets and a trace: `js5-gate-register-run/jsagent/loop.py` (`Budgets`, `Trace`, `run`);
  - the permission policy that refuses before acting: `jsagent/policy.py` (`Policy`, `Refused`);
  - checking a model's answer: `jsagent/claude_judge.py` (`validate`, `ungrounded_quotes`);
  - the fingerprinted approval design in `js5-gate-register-run/APPROVAL.md`.
- **Data in hand:** residential **fixed** basic service prices, total billed per kWh. Found by Claude's research on Dec 16 from official pages; each row gets re-checked against its source when `rate_table.csv` is built.

  | Utility (zone) | Feb 1 – Jul 31, 2026 | Aug 1, 2026 – Jan 31, 2027 | Source |
  |---|---|---|---|
  | National Grid (Massachusetts Electric) | 15.372¢ | 17.185¢ | M.D.P.U. 1-26-F (May 1) and **1-26-G (July 1: residential price unchanged)**; 1-26-H (Aug 1); PDFs in hand / nationalgridus.com |
  | Eversource East (NSTAR) | 15.629¢ | 17.323¢ | eversource.com, electric supply rates, EMA page. The 17.323¢ also matches our Energy Switch screenshot |
  | Eversource West (WMECO) | 13.683¢ | 15.934¢ | eversource.com, electric supply rates, WMA page |
  | Unitil (Fitchburg Gas & Electric) | 16.247¢ | 18.921¢ | unitil.com, Schedule SR (the Nov 1, 2026 version of the sheet) |

  Caveats: Eversource's pages say "Final Basic Service rates are subject to change and await final regulatory approval". Unitil's sheet says prices may change if wholesale costs move more than 20%. Neither source breaks the price into components.
- The AG report.
- **Tools installed:** Tesseract 5.5.1, pdftotext, pdftoppm, Pillow 10.4, Python 3.9.10.

## Schedule

### Wed Dec 16 (today): decide and set up
- Make decisions D1–D4 and D10. **D5–D9 tonight.**
- **Hemanth downloads 4 offer CSVs** from Energy Switch ("Download to CSV"), one per zone, using one town in each: National Grid (e.g. Worcester), Eversource East (e.g. Boston), Eversource West (e.g. Springfield), Unitil (e.g. Fitchburg). Name each file with its zone and date.
- ~~Claude finds 1-26-G and the Eversource and Unitil prices~~: done Dec 16 (see "Data in hand"). The July price is confirmed.
- Commit this folder with `README.md` (skeleton), `FRICTIONAL.md` (yours) and `FRICTIONAL-NOTES.md` (Claude's log, facts only).

**Done when:** D1–D10 are recorded in your words and pushed.

### Thu Dec 17: the gate first, then the core
1. Write the **six pre-build documents** from your decisions: `brief`, `data-boundary`, `action-surface-map`, `plan`, `gates`, `premortem`. Commit them before any code.
2. Build `rate_table.csv` with cited rows for all three utilities (Eversource has an East and a West price), and the calculator with hand-checked tests.
3. Build the bill generator: synthetic PDFs, photo versions, and answer keys worked out the independent way, with the tricky cases from D4. **Commit the test set's hash before any tuning.**
4. Build `read_bill` (with masking), `extract_fields` (fixed form + quotes, with saved replay answers) and `check_fields`.

**Done when:** one synthetic bill goes from PDF to checked fields on the command line, and the tests pass without an API key.

### Fri Dec 18: finish the loop, the gate and the page
- Build the controller: budgets, every exit, and C1 and C2 as your fixed rules in code. Enforce the permission policy in code, and write records to `runs/<id>/`.
- Build the deferred list: paused runs with the time left. Expired runs (over 12 hours) are deleted whenever the app starts or a page loads, and can't be resumed. Test: a run aged past 12 hours is gone, and resuming it is refused.
- Build both gates. Gate 1: the API call is refused unless the text matches the approved fingerprint. Gate 2: the bill image beside the fields, defer, and re-checking fixed values. Tests: change one character after Gate 1 → the call is refused; change one number after Gate 2 → refused; "accept as read" outside evaluation → refused.
- Build `compare`, `draft_explanation`, `verify_numbers`, the fallback template, and the switch-back steps.
- Build the cheaper-offers list: it reads the dated CSVs (read-only), keeps offers cheaper than the price you paid, and shows the supplier, price, term and cancellation fee with the warning. It never picks one. Test: a fixture CSV gives exactly the expected list.
- Build the rule-4 and rule-6 answers: the "living in or moving to Massachusetts?" question, the mover estimate (labeled), the 4-zone basic service comparison, and the Energy Switch link. In evaluation, the moving question is answered "no" unless a test bill says otherwise, so the other-state bill expects "out of scope".
- Build the local web page: upload → confirm → answer → switch back.
- Write the `Dockerfile` and a container smoke test (the page loads and replay mode answers one bill).
- Turn at least 5 deliberate failure cases into tests.
- Run the practice set, recording time and cost, and fix what fails.

**Done when:** a practice bill works end to end, all tests pass, and the practice scores, times and costs are saved.

### Sat Dec 19: prove it
- Run the test set **once** and report it exactly as it comes out.
- Controlled failure: trigger the one you predicted in D7, show the independent check catching it, and show your reviewed recovery.
- Review:
  1. You write 3 predicted findings first.
  2. A fresh Claude session reviews the code read-only.
  3. You judge each finding genuine or false positive.
  4. Write the Gap Account.
- Clean-clone self-test (D10): clone into an empty folder, follow the README word for word in replay mode with no key, write `STRANGER-RUN.md` honestly, and fix the README.
- Record the demo, 5 minutes or less, narrated by you.

**Done when:** `evidence` has the exact command and output behind every claim.

### Sun Dec 20: packet and submit (the evening is buffer)
- Finish `evidence`, `artifact`, `audit-note` and `transfer-reflection` (with your decision, D11).
- Finish `README` (system requirements, and what changed since the pitch and the film), `SOURCES` and `FRICTIONAL` (your entries).
- Open every link and check it says what the link claims.
- You write the sign-off.
- Run a fresh-clone test, zip, push, and post the Canvas comment with the commit hash and the recording's link and SHA-256. The MP4 stays out of GitHub, and Canvas caps files at 10 MB, so the recording goes in as a link.

**Done when:** it's submitted by 9 PM, leaving 3 hours of buffer.

## Where each grading line is met

| Criterion (points) | Where |
|---|---|
| Working agentic system (40) | controller with exits and budgets, policy, records, tests; replay mode so it runs from a fresh clone with no key |
| Evaluation (30) | locked test set (hash on Thu, run once on Sat); independent answer keys; ≥5 failure cases; time and cost; honest limits in `evidence` |
| Control (30) | `gates`: Gate 1 (before anything is sent) and Gate 2 (before any math), both bound to fingerprints; `data-boundary` (masking, deletion), `action-surface-map`, never-list |
| Controlled failure and audit (20) | `premortem` (D7, written before any code); trigger and recovery (Sat); `audit-note` + Gap Account |
| Packet and decision (15) | ten linked documents; sign-off with real "Not checked" items; driver's seat; D11 |
| Demo and stranger run (15) | recording of 5 minutes or less; `STRANGER-RUN.md` |
| FRICTIONAL (25) | your own entries; Claude's facts stay separate in `FRICTIONAL-NOTES.md` |
| GitHub posting (25) | the push, the commit hash, the recording's link + SHA-256 |

## Risks and what we cut first

- **Time.** If we're behind on Friday night, cut in this order:
  1. Drop Eversource and Unitil.
  2. Use fewer test bills, keeping the lock.
  3. Drop the web page and keep the commands.

  Say what was cut in `transfer-reflection` (a "narrow" decision).
- **Synthetic bills can't prove real-world accuracy.** We invent the layouts and the day-count rule, so a high score shows the pipeline works on our bills, not on real ones. Written as a limit; never claimed otherwise.
- **Three utilities, synthetic layouts.** We have never seen a real Eversource or Unitil bill layout, so their test bills use invented layouts. Eversource's two price zones mean the form also needs the service area. If a price can't be confirmed from an official source, that utility is cut, and the README says so.
- **API credits and cost** are unknown until D2.
- **OCR on photos may be weak.** Then the answer is "can't verify" more often; we measure that, we don't hide it.
- **The stranger may not be available, or may not have Homebrew.** Replay mode and PDFs with text still work. A clean-clone self-test, described honestly, is allowed.
- **The film made promises.** The README has to say plainly what changed.
- **Offer lists go stale, and some are town-only.** Each list shows its download date and town. Community Choice programs are only for that town's residents, and teaser prices can rise later, so the warning is always shown.

## Not in this version

A public site, real people's bills, recommending suppliers, contacting anyone, and acting on anyone's account.

## Review log (Dec 16): 12 problems found and fixed

1. The gate couldn't defer. It now approves, fixes, defers or refuses. On Dec 17, Hemanth chose to add **Gate 1** before anything is sent to Claude, the one step that can't be undone.
2. "Only two model calls" was wrong once C1 used the model. Hemanth first chose (a), the model picks at C1, then switched to (b), fixed rules decide. So there are two model calls again, and now the claim is true.
3. "Quote is on the bill" overclaimed. It's now "quote in the OCR text", with the limit written down (design rule 4).
4. The July 15.372¢ price depended on sheet 1-26-G, which we hadn't seen. It's resolved: G took effect July 1, 2026 and left the residential fixed price at 15.372¢.
5. There was no replay mode, so a fresh clone needed an API key. Replay mode was added (design rule 1).
6. The answer keys could share the calculator's assumptions. They're now computed independently, with hand checks (design rule 2).
7. The evaluation run skipped the gate silently. It now uses "accept as read", evaluation only, named in every score (design rule 3).
8. Fixed values skipped the checks. They're now re-checked and re-fingerprinted.
9. Missing pieces:
   - the "already on basic service" exit;
   - the form's fields (supplier name and phone, utility);
   - masking shown as part of `read_bill`.
10. D5–D9 came too late for gate-first. They're moved to tonight.
11. Time and cost weren't measured. They are now (design rule 5).
12. The system requirements a stranger needs weren't listed. They're now in the README (design rule 6).
