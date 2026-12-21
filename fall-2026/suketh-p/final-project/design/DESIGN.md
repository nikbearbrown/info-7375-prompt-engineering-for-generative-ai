# Fine Print · Final Project design

*Written by Claude Code on 2026-12-12 for the student's approval. Where a line says "the student decided", it quotes or names the student's choice. Lines marked **Claude's call** are proposals the student can change. Nothing here is approved until the student says so.*

Brief: Canvas "Final Project — An Agentic System You Choose", 250 points, due **Sun 2026-12-20, 11:59 pm ET** (`private/2026-12-12-canvas-brief-as-pasted.txt`; same words as `fork/assignments/assignment-final-project.md`, whose honesty and AI-use sections also apply).

## 1. Intent and why

Fine Print reads public job postings for a fictional applicant, Alex Morgan. It quotes the exact sentence behind every requirement that could rule Alex out, and code checks that each quote really is in the posting. Code compares each requirement with Alex's documented background, and the student approves, refuses or defers each result before anything reaches Alex's shortlist.

Why, in the student's words from the October pitch (`Assignment 4/final-project-film/PROJECT-BRIEF.md` §7): "I want to know whether a role deserves my time before I tailor an application, and I am on F-1, so I must check both role eligibility and sponsorship evidence."

The brief calls the final project "your pitch from October, grown up". The student decided on 2026-12-12 to build **"Fine Print, finished"**: the October pitch (scored 49/50), built on the jobwatch code from JS1 to JS5 (final JS5 commit `41098bdf`, PR #75).

## 2. What is already fixed

These came from the student before today, so the build must deliver them or log a change with the rule before and after:

- **The success bar.** The student's own words, from the November film (beat B17, 2026-11-21; `Final project Film/APPENDIX.md` §8): "It worked if at least twenty-seven of thirty held-out decisions match my labels and my checks catch every deliberate failure. It didn't work if the reader misquotes a posting, clears even one unmet requirement, or wrongly rules out more than one eligible posting, regardless of the overall score. I'll label about sixty postings by hand, including thirty randomly picked rejects, and set thirty aside before tuning." The reasons for these thresholds are in that film's FRICTIONAL.md, Entry 2.
- **The measures** (film appendix §8): quote found; misreads (required, preferred or either/or recorded differently from the student's label); unsupported clearances; false exclusions; abstentions. Unsupported clearances and false exclusions are counted apart.
- **Six deliberate failure cases** (film appendix §8): a quote with one word changed; "5+ years preferred" read as required; an either/or pathway read as one requirement; a posting silent on sponsorship; a board that answers 404 or 403; a posting that matches keywords but does not support the claim.
- **The controlled failure, as predicted in October** (pitch §6, film §8): a true quote read the wrong way. The quote check passes, the interpretation is wrong, and the student's hand label catches it.
- **Out of scope** (pitch §5): it never applies, emails, messages or logs in; no legal advice; no visa predictions.
- **How Claude takes part.** The student picked **"Option 2: Claude chooses"** on 2026-12-12 (section 4).

## 3. Goals, non-goals, anti-goals

**Goals**

1. An agent loop in which Claude chooses the next action from a fixed menu and code checks every action before it runs (section 5).
2. Only code marks a requirement met or unmet. Claude quotes and interprets; it never clears anything.
3. A human gate bound to the exact page the student read.
4. An evaluation that can say no, scored against the bar in section 2.
5. A controlled failure: predicted first, triggered on purpose, caught by an independent check, recovered with the student's review.
6. Runs from a fresh clone, offline, with no login: saved model replies replay the runs.
7. The ten documents of Chapter 15 with checked links; a README a stranger can follow; a demo of five minutes or less.
8. A folder a reviewer can judge in a few minutes. The improvement over JS5 (Claude now reads postings inside a bounded loop, and the result is scored on a held-out set) is on the README's first screen.

**Non-goals**

- Applying, emailing, messaging, logging in, or any other irreversible action.
- Legal or immigration advice, or a prediction of whether a visa will be granted.
- Claims about accuracy beyond the sample. A few dozen postings show where Fine Print fails, not that it works everywhere.
- Training or fine-tuning a model.
- Any site other than the allowlisted public job-board APIs (no LinkedIn, no scraping of HTML pages).

**Anti-goals** (a failure even if everything runs)

- A green "quote found" that makes a misread look trustworthy (the pitch's named risk).
- A fixture, planted case or replay presented as a live result (JS4 grade lesson 3).
- Labels called independent or blind after the student saw model output on those postings (`claims-must-match-the-record`).
- Claude's words presented as the student's, in any document.
- A sprawling folder. JS5 has 543 files; this one should be far smaller.

## 4. Approaches considered

1. **Fixed steps** (the JS5 shape): for each posting, code always runs read, one Claude call, quote check, comparison, gate. Cheapest and easiest to replay, but Claude never chooses anything, so the "tools" are just program steps. Rejected: weak as an agent, which costs Relative Quartile points.
2. **Claude chooses, code enforces.** Claude asks for one action at a time from a fixed menu; code checks each request against the permission policy and budget, runs the checks itself, and decides when the loop stops. **Picked by the student** ("Option 2: Claude chooses", 2026-12-12).
3. **Claude Code as the agent over MCP** (JS3 has an MCP server, `jobwatch/mcp_server.py`): most native-feeling, but Claude Code's own loop decides when to stop, so the budget and stop rule sit partly outside our code, and a stranger could not replay it without a login. Rejected.

## 5. The design

### 5.1 Where each agentic property lives

| Brief's requirement | Where it lives |
|---|---|
| Loop: observe, decide, act, record, stop, with exits and a budget | `fineprint/loop.py`: per posting, the loop in 5.3; per run, the exits in 5.5 |
| Tools, with a permission policy enforced in code | `fineprint/tools.py` (the action menu) and `fineprint/policy.py` (every request is checked before it runs; every refusal names its rule) |
| Memory or state | `state/fineprint.json` (5.7) |
| A stop condition that is not "the model said it was done" | Code ends a posting's loop only when every category is resolved or a budget fires; a `finish` request is refused while anything is unresolved |
| A human gate bound to what the approver saw | `fineprint/gate.py`: the student's decision must carry the SHA-256 printed on the review page they read (5.6) |

### 5.2 Data

- **Postings.** Public employer postings from the public job-board APIs only: Greenhouse (`boards-api.greenhouse.io`), Ashby (`api.ashbyhq.com`), and, if the student adds a Lever board, `api.lever.co`. The JS2 to JS5 allowlist has three boards: Anthropic and Databricks on Greenhouse, Linear on Ashby.
- **The problem with those three boards (found today).** On the Dec 11 capture, the student's filter v0.2 kept 30 of 1,547 postings and sent 1 to review; 28 of the 30 are Anthropic's (`js5 evidence/filter/2026-12-11-screen-live-1-v0.2.txt`). All 31 keys appear in at least one Markdown, HTML or TSV document of the JS3, JS4 or JS5 folders (Claude Code's count, 2026-12-12, scratch script in the session scratchpad). A held-out set drawn from those boards would be small and already seen. **A question for the student** (section 8): add more public boards in a new capture, or stay with three.
- **Exposure rule (Claude's call).** A posting counts as seen if its key appears in a document meant to be read (a `.md`, `.html` or `.tsv` file) in the JS3 (`ae850602`), JS4 (`75a49e4a`) or JS5 (`41098bdf`) folders. Machine records that list every captured posting (`audit.jsonl`, `results.json`, traces) do not count, or every posting would be "seen". Seen postings are left out of the sample. Code computes the list; the list is committed with the sample. **Changed 2026-12-13 (Claude's call, in capture request C1):** the documents of JS1 (`99a7443`), JS2 (`9c1db18`) and the November film (`74da159`) count too. Before: JS3 to JS5 only. A posting the student saw in those folders would otherwise count as unseen; the change can only remove postings from the pool, never add them.
- **A new live capture**, approved by the student before it runs (run ID, endpoints, request limit), the way JS5's R3 was. A dated live run is also what JS4's grade asked for.
- **How big the pool must be** (found by the builder check): filter v0.2 keeps about 2% of postings (30 of 1,547 on Dec 11; Anthropic's rate was about 4%, Databricks' under 1%). Thirty unseen keeps therefore need roughly 750 to 1,500 unseen postings, depending on the boards. The capture request names its boards and request limit, so this has to be settled first: **open question 1 for the student**, including which rule gives way if the pool still falls short.
- **The sample** (follows the student's bar): 60 postings, picked by code with a seed anyone can recompute (smallest SHA-256 of `seed:board:key`, the JS5 method): 30 that the filter keeps and 30 random filter rejects. **Claude's call:** draw the rejects from postings with an engineering, non-senior title (the filter's role and level rules pass), so a reject is a real question rather than a sales role. Split 15 + 15 into development and held-out, stratified by keep and reject. The split file, with its SHA-256, is committed before any label and before Fine Print reads any of the 60. **Changed 2026-12-13 (the student's approval of C1, and the review of 293bfeaa):** only postings the filter keeps are keeps; a posting sent to review comes in only through the fallback, which fills a keep shortfall with postings that pass the role and level rules. Postings with the same text on one board are one group, left out whole if any member is seen and drawn at most once. **Result (8fc3011f):** 8 unseen postings pass the full filter, 22 came through the fallback, 30 rejects; 30 held-out, 30 development.
- **Alex's documented background.** `persona/alex_morgan.json` today holds skills and preferences only. It needs a `background` section: degree and graduation date, years of full-time experience and internships, current location and willingness to move, citizenship, clearance, and work authorization (F-1, per the pitch). **The student writes these values**; they are what every clearance is checked against. Each value carries the source label `your-input` (pitch §4). **Changed 2026-12-13, 14:03 EST (the student's choice "Make them up", after Claude Code pointed out that their section 1 took Alex's education, experience and relocation from their résumé, against the brief's rule on real data):** the background is a file of its own, `persona/alex_background.json`, because `persona/alex_morgan.json` is carried byte for byte (07ad8d20). Experience is made up (24 months full time, a 12-month co-op: 36 months, so rule 2 holds); the degree and location are kept only in a common form, because rule 4 and test case 2 are written around them; the student's own assumptions are quoted in their words. Each value names its source, so none is labelled `your-input` unless it is the student's.
- **Labels.** The student labels all 60 postings by hand on a local page that shows only the title, location and posting text: no filter score, no keep or reject half, no model output. (As built, 35831f67, and as the Phase 1 plan specified, the page also shows each posting's board and capture time; it says so at the top.) The page's export is committed word for word before Fine Print reads any of the 60. The commit order is the proof that the labels came first.
- **Label schema (Claude's call; the student's contract may change it before any code).** For each posting, a decision: `worth a look`, `ruled out` or `needs a person`, with one line of reason. For each category in 5.3, the strength: `required`, `preferred`, `either/or` or `not stated`, and whether Alex meets it: `yes`, `no` or `can't tell`. **Changed 2026-12-13:** the categories are the student's nine (rule 1), and the strengths are spelled `either_or` and `not_stated`, as INTERFACE.md spells a record's, so labels and records compare without a mapping.

### 5.3 The loop for one posting

**Categories** (Claude's call; the contract decides): `experience`, `education`, `early_career` (new graduates accepted?), `work_authorization` (including citizenship and clearance), `sponsorship`, `location`.

**Each turn:**

1. **Observe.** Code builds the prompt: the posting text (between markers, marked as data, not instructions), the categories still unresolved, the results of the last turn's checks (failed quotes and why, refused requests and the rule that fired), and the budget left.
2. **Decide.** One `claude -p` call. Claude replies with a JSON list of actions from the menu below.
3. **Act.** Code checks each action against the policy, then runs it.
4. **Record.** Every action, check result, refusal and budget count goes to the trace before the next turn.
5. **Stop?** Code checks the stop rule. If it does not fire, the next turn starts.

**The action menu:**

| Action | What Claude supplies | What code does |
|---|---|---|
| `record` | category, one-sentence claim, quote, source field, strength, any alternatives (for either/or), structured value (for example `years_min: 3`, `degree: MS`) | Checks the shape, then the quote: it must appear character for character in the named field after whitespace is normalized. Cheap consistency checks (Claude's call): every number in the value appears in the quote; a quote containing "preferred", "nice to have", "bonus" or "plus" cannot be recorded as `required` without a flag. A passing record is verified; a failing one is refused, and the reason goes into the next prompt. |
| `abstain` | category, reason | Records "I cannot tell …". For sponsorship the sentence is exactly "I cannot tell whether this role offers sponsorship." (the student's JS3 wording) |
| `lookup` | the posting's own address | Allowed only for a Greenhouse posting at `https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{numeric id}` (Ashby has no single-posting address), only in a live run whose approval allows lookups, at most one per posting, within the run's request limit. Reports whether the posting is still listed and whether its text changed since the capture. In a replay, it reads the saved answer. |
| `escalate` | reason | Ends the posting's loop with the decision `needs a person`. |
| `finish` | nothing | Refused, with the list of what is unresolved, unless code finds every category resolved. |

**Resolved** (Claude's call, after the builder check): a category is resolved when it has a verified record **or** an explicit abstention. A category is unresolved only when the loop ended without either, which can happen only through a budget, an escalation or an error. So a posting that is silent on sponsorship can finish normally: Claude abstains, the category is resolved, and code then decides what silence means for Alex (below).

**After the loop, code decides** (never Claude): `ruled out` if a verified `required` record conflicts with Alex's background (an either/or is met if any one path is met; `preferred` never rules out); `needs a person` if the loop escalated, a budget or error ended it, or a category is unresolved; otherwise `worth a look`, with every abstention shown as a flag (for example "sponsorship: I cannot tell"). What an abstention on a category that can rule Alex out leads to (a flagged `worth a look`, or `needs a person`) is **open question 2 for the student**. **The exact rules come from the student's contract**; these lines are the default it starts from.

### 5.4 Model calls

- Transport (from `jobwatch/claims.py`, JS3): `claude -p --model claude-opus-5-5 --tools "" --setting-sources "" --strict-mcp-config --disable-slash-commands --no-session-persistence --output-format json`, run from an empty temporary folder. Claude Code 2.1.291 is installed. Each call is stateless: everything Claude needs is in that call's prompt.
- Every raw reply is saved before it is parsed, with the time, model, CLI version and the SHA-256 of the exact prompt.
- **Replay.** A run can be replayed from its saved replies with no login. Replay refuses a reply whose prompt hash differs from the prompt it would send now, so a replay never passes off an old answer as one to a new question.
- The prompt is written by Claude Code from the student's contract, versioned, and frozen (hash recorded) before the held-out run. Tuning happens on the development set only, and each prompt change is logged with the development result before and after.

### 5.5 Budgets and exits

Claude's calls, all configurable:

- Per posting: at most 4 model calls, 20 actions per call, 1 lookup.
- Per run: at most 60 postings, 150 model calls, 60 minutes, and 2 model errors in a row.
- Per day: a model-call cap (default 150), because Claude Code's usage limits apply to the student's login.
- **Posting exits:** `resolved`, `escalated`, `budget-exhausted`, `model-error`, `refused` (too many invalid actions).
- **Run exits** (the JS2 pattern, `jobwatch/loop.py`): `finished`, `incomplete`, `budget-exhausted`, `error`. Every run that starts leaves a trace and a results file, whatever its exit.

### 5.6 The human gate

- After a run, code writes a proposal for each batch of at most 8 postings (the student's JS5 review budget). The review page shows, for each posting: the title, the address and capture time, each verified requirement with its quote and strength, Alex's matching background value, code's comparison, every "I cannot tell", the decision, and the page's SHA-256.
- The student's command names the proposal, the SHA-256 they read, and a verdict for each posting: approve, refuse or defer. A wrong or stale hash is refused. Only approved postings enter `shortlist/shortlist.json`. Every decision is appended to a decisions log, never rewritten.
- **The student's JS5 rules** (APPROVAL.md and REGISTER.md, enforced in `jobwatch/gate.py`) are the starting point: one approver, 24-hour expiry, liveness evidence at most 6 hours old, at most 8 postings per batch, refusal before escalation before deferral. The student's contract says which of them carry over.
- The same gate idea covers live runs: no network request and no model call happens without an approval that names the run ID and its limits.
- **What goes through the gate** (Claude's call, after the builder check): Fine Print's results on the held-out set, after it has been scored. These are real postings read by the real loop, and the student's labels were committed before Fine Print read them, so the gate decision and the label stay two separate records. `worth a look` and `needs a person` results each need a verdict. `ruled out` results are listed on the same page with the quote that rules Alex out; they need no verdict, but the student may move one to review by deferring it.
- **Liveness and silent sponsorship** (the student's JS5 rules, kept by default): evidence at most 6 hours old means a small approved lookup run right before each gate session (Greenhouse postings at their own address; Ashby postings by a same-day listing). A posting silent on sponsorship passes only if the decision acknowledges "sponsorship unknown" for it. The student's contract can drop either rule.

### 5.7 State

`state/fineprint.json`: for each posting read, its key, the SHA-256 of its text and where its result is, so an unchanged posting is not read twice; the shortlist; the day's model-call count. One revision number and a compare-before-write check (JS4's lost-update lesson). Claude has no memory between calls; that is deliberate, and the README says so.

### 5.8 What it must never do, enforced in code and tested

- Open any host outside the allowlist, or any address that is not an approved board or posting endpoint.
- Make a network request or a model call without an approval naming the run.
- Write outside the run's folder, except the state file and, through the gate only, the shortlist.
- Let a model reply mark a requirement met.
- Put a posting on the shortlist without a decision that carries the right page hash.
- Send, apply, message or log in. There is no code path for any of these.

### 5.9 Evaluation

- **Development set:** used for prompt tuning. **Held-out set:** read once, with the frozen prompt, after its hash is committed. Any later change is reported as after the fact, and the held-out result stands.
- **Scored** against the student's labels: decisions that match (x of 30 held-out, the bar); quote found; misreads; unsupported clearances; false exclusions; abstentions. Reported for the whole held-out set (the bar) and separately for its keep and reject halves, so the easy rejects cannot pad the score.
- **How the decisions are scored against the bar** is **open question 2 for the student**, frozen in the contract before the held-out run. The facts beside it: in JS3 the student ruled that held-out rows labelled "Can't tell" are left out and the 27-of-30 target is scaled to 90% of the rows that can be scored, and that "clears even one unmet requirement" applies to both the filter and the claims (JS5 `FILTER.md`, "After the reject audit"). Whether those rulings carry over is the student's call. **Claude's defaults until then:** Fine Print's `needs a person` counts as a miss in the match line (otherwise escalating every hard posting would pass), but never as a clearance or an exclusion; an unsupported clearance is counted per requirement (including a requirement Claude never recorded, when the result is `worth a look`) and reported per posting too; the escalation rate is reported on its own line.
- **Deliberate failure cases** (Claude's call on what "caught" means, after the builder check): each case is a real posting whose wording really has the pattern, plus, where the check needs a fault to catch, a planted faulty model reply on that real text, labelled PLANTED wherever it appears. The report gives two lines per case: whether the real loop **handled** the real wording, and whether the named check **caught** the planted fault. The six, with the check that must catch each: a quote with one word changed (the quote check refuses it); "5+ years preferred" read as required (the consistency check flags it); an either/or pathway read as one requirement (the comparison meets it through any one path; the hand label catches a merged record); a posting silent on sponsorship (the record must be the exact abstention sentence); a 404 or 403 at the posting's own address (the posting is marked gone and goes to a person, never to the shortlist); a keyword match that does not support the claim (the student's label, through the scorer). "My checks catch every deliberate failure" passes only if every planted fault is caught.
- **If the held-out run is cut short** (Claude's call, after the builder check; the student approves it with this design): unread postings may be read in a resumed run with the same frozen prompt, checked by its hash. A posting that has been read is never read again; its result stands, a model error included (it counts as `needs a person`, exit `model-error`). Every resume is logged with its time and reason.
- The report states pass or fail for each line of the bar, in plain words, and names every failed case.

### 5.10 The controlled failure

1. **Predicted:** the student's premortem, in their own words, committed before the loop's code exists. The October prediction (a true quote read the wrong way) is the starting point; the student may change it.
2. **Triggered** (Claude's call, after the builder check): a planted reply (labelled PLANTED) on a real posting whose experience line sits under a "preferred"-type heading (for example Anthropic's "Strong candidates may also have"), while the quoted line itself has no "preferred" word. The reply records that line as `required`. The quote check passes, and so does the quote-level keyword check, because the word that changes the meaning is in the heading, not the quote. The result is a false exclusion. This is the realistic form of the October prediction.
3. **Caught by an independent check:** the student's hand label for that posting, through the scorer. Whether any code check also counts as independent is the student's judgement, written in the student's words (JS4 lesson 4).
4. **Recovered with review:** the likely fix is a section-aware check (code finds the heading above each quote, and a `required` record under a preferred-type heading is flagged) plus a clearer prompt; rerun on the same planted reply to show the case now flagged, and approved by the student.
5. **A change to log:** the film said the failure would be triggered "with a seeded posting". This design uses a planted reply on a real posting instead, because real Claude cannot be made to misread on demand, and a real posting keeps the case on real data (JS4 grade lesson 3). The rule before and after goes in the plan's change log once the student's premortem confirms it.

### 5.11 The packet and the devices

- `packet/`: brief, data-boundary, action-surface-map, plan, gates, premortem, evidence, artifact, audit-note, transfer-reflection. JS5's `checks/packet_links.py` (every link carries a phrase that must appear at its target) and `checks/validate_packet.py` are adapted to run on them.
- **The gate device:** the student's contract and tests are committed before Claude implements the loop, the tools, the decision rules or the gate. The commit order is the evidence, with the student's tests failing first.
- **The sign-off and the driver's seat:** the student's words, placed word for word.
- **The audit:** the student's predictions come first; then a reviewer runs (a fresh Claude subagent with read-only instructions, checked afterwards for writes, or a classmate: the student's choice); then the student rules each finding genuine or false positive, and writes the Gap Account.

### 5.12 Who writes what

| The student | Claude Code |
|---|---|
| Alex's background values; the contract and their tests (before the build); the approvals for every live run; the 60 labels (before any Fine Print output on them); the premortem; the gate decisions; the audit predictions, rulings and Gap Account; the sign-off; the driver's seat; the transfer reflection and the ship / narrow / defer / stop decision; FRICTIONAL.md (no question skeletons); finding the stranger and writing STRANGER-RUN.md; narrating the demo in their own voice; opening the PR and the Canvas upload | The interface the student's tests call (written before the tests); capture, sampling and the labelling page; the loop, tools, policy, gate and checks, test first; the prompt from the contract; runs only within approvals; the scorer and report; drafts of the other packet documents, README and SOURCES, labelled as Claude Code's; the demo command; the push (on the student's go-ahead) and the zip from the pushed commit |

### 5.13 The folder

`fall-2026/suketh-p/final-project/` on a new branch `final-project` off upstream `main` (`ba995672`). Python standard library only, as in JS1 to JS5. **Claude's call:** a new package `fineprint/`. jobwatch modules that fit unchanged (`net.py`, the HTML-to-text code, the own-address lookup rule, the gate's fingerprint logic) are copied byte for byte, and SOURCES.md lists each with its JS5 commit and blob hash; everything else is new. No JS5 run records are copied; earlier work is linked at pinned commits, because the earlier PRs are not merged. MP4s stay out of Git (the repo's `.gitignore`). User and computer names are redacted from logs (JS5 practice).

## 6. Schedule

**Changed 2026-12-13, 12:34 EST:** the student chose to finish by Tuesday night ("Now lets stick with tuesday"). The table below replaces the Sunday-to-Sunday one. Wednesday to Sunday are buffer, and the Canvas due date is unchanged (Sun Dec 20, 11:59 pm ET). The upload happens only when everything is clean.

| Day | The student | Claude Code |
|---|---|---|
| **Sun Dec 13** | The Sunday tasks file: Alex's background, the board list, the stranger, Frictional entry 1, the rules (the contract), the failure prediction; the capture approval; tonight, the tests (a failing run first) and the start of the 60 labels | Phase 1 (done, reviewed); the capture after approval; the seen list, the frozen sample and split, the labelling page; the contract and tests committed as written; the Phase 2 plan |
| **Mon Dec 14** | The 60 labels, finished by noon; a Frictional entry after the first real run | The loop, tools, policy, checks and gate against the student's tests; development runs after the labels are committed, each change logged; then the held-out run, once; the report, the deliberate cases, the controlled failure triggered |
| **Tue Dec 15** | Morning: review the controlled failure's recovery; gate decisions on real proposals; audit predictions. Afternoon: the stranger run; record the demo. Evening: rulings and the Gap Account, the sign-off, the driver's seat, the transfer reflection, the last Frictional entry; the push go-ahead | Packet drafts; the reviewer run; README fixes from the stranger run; final checks; push; the zip from the pushed commit |
| **Wed Dec 16 to Sun Dec 20** | PR and Canvas upload when clean, by Sun 11:59 pm ET | Buffer |

**The main risks to Tuesday:** Claude Code usage limits during the development and held-out runs (several `claude -p` calls per posting, for 60 postings plus development reruns; Claude Code's estimate, not measured); the labels slipping past Monday noon, which delays every run; the stranger not being free on Tuesday afternoon (fallback: the brief's clean-clone run by the student, stated as such).

## 7. Left to the builder

Module boundaries inside `fineprint/`; test layout; the prompt's wording (from the contract); budget numbers inside the bounds in 5.5; how the labelling page is built (one self-contained HTML file with no JavaScript framework, or a Markdown sheet: the course validator refuses `.js` files); which jobwatch modules are copied and which rewritten; the trace's file format.

## 8. Open questions for the student

These three change what gets built, and only the student can answer them. Revised after the builder check (2026-12-12), most important first.

1. **The posting pool, and what gives way if it is short.** All 31 postings the filter kept or sent to review on Dec 11 already appear in JS3 to JS5 documents, and the filter keeps only about 2% of postings, so thirty unseen keeps need roughly 750 to 1,500 unseen postings. Choices: add more public company boards (Greenhouse, Ashby or Lever) in the new capture; stay with the three boards and use seen postings, marked as seen; or change what counts as a keep for the sample (for example, passing only the role and level rules). Whichever is chosen, the fallback if the pool is still short has to be fixed before the capture. Claude's pick: add boards, with the role-and-level fallback. The student approves the board list.
2. **What silence and "needs a person" mean for the bar.** (a) A posting says nothing about sponsorship, or another category that can rule Alex out: is Fine Print's answer a flagged `worth a look` (with "sponsorship unknown" acknowledged at the gate, the JS5 rule) or `needs a person`? Most postings are silent on sponsorship, so this decides whether 27 of 30 is reachable. (b) Do the JS3 rulings carry over: held-out rows labelled `needs a person` left out, with the target scaled to 90%? (c) Does Fine Print's `needs a person` count as a miss when the label says `worth a look`? (Claude's default: yes, a miss.) No pick from Claude on (a) and (b): they define the student's own bar.
3. **Alex's work authorization, and the rule that reads it.** Postings say things like "must be authorized to work in the US" or "we will not sponsor now or in the future". An F-1 graduate on OPT may meet the first and fail the second. The student writes Alex's facts (for example: on OPT or STEM OPT until when; whether sponsorship is needed now or later) and the rule for authorization wording. A rule that only reads explicit statements and sends anything else to a person stays clear of the "no legal advice" non-goal.

**Later, not now:** the reviewer (a Claude subagent or a classmate); the stranger (who, by Fri Dec 18); where the demo video will be hosted so the README can link it; whether any JS5 gate rule should be dropped (they are kept by default); the 60-postings mix (kept as the bar states, with rejects drawn from engineering, non-senior titles, unless the student changes it).
