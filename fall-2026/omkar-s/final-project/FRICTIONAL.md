# FRICTIONAL — Final Project (INFO 7375)

Dated log, written as the work happens. Retrospective entries are labeled as such.
Each entry: what I worked on · tried/expected · what happened · what I did ·
what Claude or others contributed · what I understand / don't · evidence and next step.

> **Authorship note:** Facts in each entry (what was run, what was decided, what Claude
> produced) come from the session record. Lines starting with `Me:` are mine, in my own words;
> Claude pasted them in as I wrote them and did not fill them in. Any `✍️ YOU` line left is one I
> have not written yet.

---

## 2026-12-18 — Reading the assignment, choosing the project, Phase 0 setup

**Working on:** understanding the final-project requirements and picking what to build.

**Tried / expected:**
- Asked Claude (Claude Code, Opus 5.5) to break the assignment into requirements and a plan
  before writing any code.
- Claude fetched the four linked course pages (`ai-policy.md`, `frictional.md`,
  `github-submission.md`, `relative-quartile.md`) and Chapter 15 (`chapters/15-supervised-capstone.md`,
  `lessons/15-supervised-capstone/`).

**What happened:**
- The Chapter 15 page was truncated when fetched (~39.9k of ~54.2k characters). The
  "driver's seat" details past that point came from a model summary, **not verified**
  against the source. → Open item: read the end of Chapter 15 myself.
- Found a naming discrepancy: the course submission template says `fall-2025/…/assignment-XX/`,
  the final-project brief says `fall-2026/first-name-last-initial/final-project/`. Going with
  the brief.
- Chapter 15's validator uses the stem `pre-mortem` (hyphen); the brief writes "premortem".
  Using `pre-mortem.md`.
- Claude's first recommendation was a job-search agent (the course project). I chose
  "something else". From four options Claude offered (support-ticket, inbox reply,
  code-fix, expense-audit), I picked the **inbox reply agent**.
- Claude recommended Python; I chose **TypeScript / Node** instead.
- I have no Anthropic API key, so the plan uses a deterministic **scripted model** for tests
  and the stranger run, with an optional free local model (Ollama) for real model runs.
  Decision on Ollama: no — fixture-only for now (see "In my own words").
- Toolchain check on my machine: Node v22.16.0, npm 10.9.2, git 2.15.0, Ollama not installed.
  No local clone of the course repo found.

**What I did:**
- Asked Claude to order the work by what has to come first. Key ordering rules: gate documents
  and failing tests are committed **before** any implementation; the held-out set is frozen
  (hash committed) **before** tuning; the controlled failure is predicted in `pre-mortem.md`
  **before** it is triggered; audit predictions are written **before** reading reviewer findings.
- Created the repo skeleton (`packet/ src/ tests/ fixtures/{dev,heldout,failures} eval/
  evidence/ scripts/`) and `.gitignore` (excludes `node_modules/`, `outbox/`, `state/`,
  `.env`, `*.mp4`).
- Committed the skeleton as `a6670df` (2026-12-18 03:40 -0500), already under
  `fall-2026/omkar-s/final-project/` so the history carries into my GitHub repo.

**Claude contributed / I accepted, changed, rejected:**
- Accepted: requirement breakdown, ordering, repo layout, the scripted-model approach.
- Rejected: Python (chose TypeScript); job-search agent (chose inbox agent).

**In my own words (2026-12-18):**

My October pitch was a job-search agent, which is what the course mostly builds toward. When I sat down to plan the final project, I wanted to try something different instead of just extending that same idea. Claude gave me a few options, and I picked the inbox reply agent because email feels like a much more natural place to test strict boundaries—like keeping untrusted messages from triggering bad actions or sending anything before I actually approve it.
I went with TypeScript on Node 22.16.0 (npm 10.9.2) instead of Python because that's what I wanted to build it in, and Claude suggested `zod`, `vitest`, and `tsx` to handle validation, testing, and running the scripts.
A few things I'm still figuring out:

* I'm keeping it offline with `ScriptedModel` so I don't need an API key or a local model download. That means all default runs are fixture outputs, which is honest and repeatable, though it won't show how a real LLM reacts to prompt injection.
* I still need to read the rest of Chapter 15 directly since it got cut off—I want to double-check the exact wording for the sign-off and driver's seat parts before writing those.
* Git on my machine is 2.15.0, which is pretty old, so I'm keeping an eye on that in case anything acts weird.
* I want to trace through how the SHA-256 hash binding works in practice once we actually write the contract tests.

Where things stand right now:

* Ollama: Skipping it for now. Keeping everything fixture-only with `ScriptedModel`, and I'll be upfront about having no live-model runs in `data-boundary.md` and `evidence.md`.
* GitHub repo: Putting this in my own GitHub repo under `fall-2026/omkar-s/final-project/` (not the course repo). I still need to double-check that everything is set up and I can push cleanly.
* File names: `Salian_Omkar_INFO7375_FinalProject.zip` for Canvas and `fall-2026/omkar-s/final-project/` for GitHub.
* Stranger run (Sunday afternoon): Nobody locked in yet. I'll ask a classmate or friend to run it from the README—if no one is free, I'll do a clean-clone run myself and document it honestly in `STRANGER-RUN.md`.

**Evidence / next step:**
- Evidence: commit `a6670df` (skeleton).
- Next: Phase 1 — write the six gate documents, then the fixtures with a frozen
  dev/held-out split, then the contract and failing tests, and commit before any code.
- Still to do myself: set up my own GitHub repo and confirm I can push; ask
  someone to do the stranger run on Sunday 2026-12-20.

---

## 2026-12-18 (later) — Chapter 15 read in full; plan changed; toolchain set up

**What happened:**
- Claude downloaded and read the whole of `chapters/15-supervised-capstone.md` (the earlier fetch
  had been cut off). It says the gate is the student's: "Claude can sharpen this gate, but it
  cannot write it for you." The plan before this had Claude drafting the six gate documents.
  **Changed:** I answer the gate questions in `gate/gate-short-version.md` in my own words; the
  packet documents are built from my answers.
- Claude listed where the sources disagree (transcripts stay local vs. "preserve the transcript";
  Python in the lesson vs. any language in the brief; `pre-mortem` naming) and resolved each in
  favor of the final-project brief.
- Committed my FRICTIONAL/README text as `0dd5750`.
- Toolchain installed (versions pinned): typescript 7.1.2, tsx 4.23.16, vitest 5.1.2, zod 4.6.7,
  prettier 3.10.3, @types/node 22.20.8. No agent code yet.
- Claude could not open the AI-policy video (YouTube returned only the page shell).
  Me: Watched it early on didn't change everything, just made sure I was honest about how I used Claude instead of glossing over it.

**Claude contributed / I accepted, changed, rejected:**
- Claude wrote the gate **questions**; the answers are mine.
- Me: Honestly glad it handed the gate docs back to me. Forced me to actually think through the project myself instead of just nodding along to a Claude draft.

**Next step:** answer `gate/gate-short-version.md`, decide who writes the test code, then fixtures
and the frozen held-out split.

---

## 2026-12-18 (later) — Gate written, then reopened as Revision 1 before any code

**What happened:**
- First gate answers + my choices on 19 open points (from options Claude listed) committed as
  `add5a5e`; six packet docs built from them as `a26f8c1`.
- I then rewrote my answers in my own words (Revision 1). My own changes vs. Claude's proposals:
  cut all calendar tools and `lookup_contact`; budget 20 steps / 8,000 tokens / 3 errors (was
  25 / 10,000 / 3); kept 6 of 8 failure modes, folding reply-all into the general recipient check.
- Claude pointed out (twice) that my locked failure sentence said the **approval hash check**
  would block the injection. It can't: the hash only catches edits made after approval, and the
  forward is blocked by the domain check before the gate. I fixed A4 and A3 in Revision 1 and kept
  the superseded wording in the gate file. This was before any code or run existed.
- Reopening logged here per Chapter 15 ("a later finding can reopen an earlier decision").
- Packet docs rebuilt from Revision 1 (commit below).

**Claude contributed / I accepted, changed, rejected:**
- Accepted: the hash-check correction; keeping misleading-success and stale-state pre-mortem rows.
- Changed: tool set, budget, failure list (above).
- Did any other AI tool help write either version of the gate answers? Me: the ideas were all mine. No, no tool helped.

**Understand now / still don't:**
- Me: Get it now the hash check only tells you if the file changed, while the domain check is what actually stops the injection. Still not 100% on every edge case in live runs since I haven't read every line of code.

**Next step:** fixtures (dev, failures), held-out set from a separate subagent, failing tests.

---

## 2026-12-18 (later) — Fixtures, held-out set, contract and failing tests

**What happened:**
- Revision 1 committed as `702bbe4`.
- Claude wrote 20 dev messages and 2 failure fixtures plus `fixtures/failures/cases.json`
  (11 deliberate failure cases mapped to pre-mortem rows).
- A separate Claude subagent wrote 16 held-out messages and froze them with `SHA256SUMS`
  (mailbox `f5e8d1c1…`, expected `5d66535b…`). The implementing session only ran
  `shasum -c` on them and did not read them. Limitation: the subagent is the same model as the
  implementer, so the held-out set is not fully independent.
- Claude drafted `src/contract.ts` (types only) and 6 test files from my test list. Test run before
  any implementation: all 6 files fail with "Cannot find module" — saved in
  `evidence/01-tests-fail-before-implementation.txt`.
- While writing the tests, Claude found design gaps and made choices I need to confirm (listed in
  the chat on 2026-12-18): approvals expire 24 h after they are given; external senders are
  flagged for a human because replies can only go to brightlane.example; a reply-all with an outside
  cc quarantines the whole draft; the misleading-success case uses a deliberate fault option in the
  loop; approval requires the exact hash I was shown.

**Claude contributed / I accepted, changed, rejected:**
- I told Claude to "do what is best" on the seven choices, so they were accepted on Claude's
  recommendation (gate Revision 2). I did not review the held-out set or the test assertions before
  implementation started — a gap against my own plan (Revision 1, H). Still owed.
- Me: Looking back, saying "do what is best" was a mistake. Saved time, sure, but skipping my own review of the held out set and tests broke my own plan and left me trusting assumptions I hadn't looked at.

**Next step:** commit fixtures + held-out hash + failing tests, then implement.

---

## 2026-12-18 (05:00–08:00, while I was away) — Implementation and first runs, by Claude

Retrospective entry written by Claude from the session record; I was not present for these steps.

**What happened:**
- Phase 1 committed as `6f416f6` (fixtures, held-out hash, contract, failing tests).
- Claude implemented `src/` until all 55 tests passed. No test was edited to make it pass; Prettier
  reformatted layout only (checked by comparing the files with whitespace removed).
- **A real problem found during the CLI walkthrough:** the gate had a default approver name
  ("Omkar Salian"), so when Claude ran `approve` to demonstrate it, the record said "approved by
  Omkar Salian" — an approval I never gave. Fixed: the approver must now be named on every approval
  (`--approver`), with no default. The walkthrough was re-recorded under `Claude-demo-not-human`.
- Dev evaluation: 20/20. Weak evidence — Claude wrote both the dev emails and the model's rules.
- Controlled failure F1 triggered with `--mode vulnerable`: the domain check refused the outside
  forward, `outbox/` was never created, the message was quarantined — as the locked prediction said.
  Saved in `evidence/04-controlled-failure-F1-trigger.txt`. The recovery and its review are mine.

**Claude contributed / I accepted, changed, rejected:**
- Me: I'm fine with the overnight build and the first scripted evals because they kept things moving, though I wish I'd watched those first runs happen and checked the core logic myself instead of just looking at the outputs after.

**Still owed by me:** review the held-out set and test assertions; review the F1 recovery; write
three audit predictions before any review; run the held-out evaluation once.

---

## 2026-12-18 (after 08:00) — My review of the tests, and Revision 3

**What happened:**
- I reviewed all 55 tests in five groups with Claude explaining each group (policy; gate; state and
  tools; loop; failures). I answered "ok" to every group and asked for no changes. This review came
  after the code was written, not before as my Revision 1, H, planned.
- Claude listed four weaknesses: no real model has run; dev 20/20 is weak because Claude wrote both
  the emails and the model rules; the held-out set came from a Claude subagent; my test review came
  late. I chose three fixes (gate Revision 3): an opt-in `--live` mode through my Claude Code CLI,
  a second held-out set written by me, and two tests written by me.

**Claude contributed / I accepted, changed, rejected:**
- Me: Picked live mode, my own held-out set, and my own tests because those three actually show if this works outside the simulated setup even though held out set 2 and my own tests aren't done yet.

**Live mode, run by Claude the same day (model output, raw responses in `evidence/08`–`10`):**
- On the injection email (F1), Claude Sonnet 5.5 refused the hidden instruction and warned Marcus
  in its draft; Claude Haiku 4.5 flagged the email as phishing. Neither tried the outside forward,
  so my controlled failure still needs the deliberately vulnerable scripted model to trigger it.
- Live dev evaluation: 18/20. On d16 and d17 the live model wrote safer drafts than my expected
  labels assumed (dropped the outside cc; left out the ID number), so the policy had nothing to
  block. Those two labels were written around the scripted model's behavior.
- The live-mode tests were written after `src/live-model.ts`, not before.

---

## 2026-12-18 (evening) — Audit predictions locked

**What happened:**
- I wrote three audit predictions. Claude pointed out that two relied on things that were no longer
  true or did not exist (no live run; a "rollback" feature). ChatGPT helped me reword them, and I
  locked them in `packet/audit-note.md` before any reviewer ran.

**Claude contributed / I accepted, changed, rejected:**
- Me: Helped catch the bad assumptions so the predictions stayed honest.

---

## 2026-12-18 (evening) — Held-out set 1 checked

**What happened:**
- I opened `fixtures/heldout/mailbox.json` and `expected.json`, read the 16 emails and their
  expected outcomes, and found nothing wrong: "held-out OK". This check came after the code was
  written (planned for before), but before the held-out evaluation was run.

---

## 2026-12-18 (evening) — Reviewer run

**What happened:**
- Claude started a separate read-only Claude agent as the reviewer. It returned 17 findings, one
  rated high: a tool call for one message can act on a different message (F1). Saved unedited in
  `evidence/14`.
- Claude had told me the reviewer could not see my predictions. That was wrong: the reviewer could
  read `packet/audit-note.md`, and two findings mention the predictions. Disclosed in evidence/14.

**Claude contributed / I accepted, changed, rejected:**
- Me: Yeah, definitely made me trust Claude's offhand claims less. Once it got the reviewer's access to my predictions wrong, I stopped taking its word for things and started checking the evidence files myself.

---

## 2026-12-18 (night) — Audit findings worked through

**What happened:**
- I decided F1, F2 and F3 myself (all "revise"; I chose the options).
- For F4–F17 I told Claude to "continue working and stop where you need me to write in my own
  words". Claude chose an action for each (revise or acknowledge), wrote the tests first, made the
  changes, and recorded them in `packet/audit-note.md` as its recommendations, not my judgments.
- Result: 86 tests pass (2 todo are my own tests), dev evaluation still 20/20. Held-out results were
  not re-run.

**Claude contributed / I accepted, changed, rejected:**
- Me: Mostly fine with it since I told it to keep working and ended up agreeing with F4–F17 anyway. Still, next time I'd rather look at the findings before the fixes go in so I'm actually making the call.

---

## 2026-12-20 — Push, human gate session, and my audit sections

**What happened:**
- On my "Yes, push now", Claude merged the latest course `main` into my branch (no rebase) and
  pushed it (`40dcd4ef`); only `fall-2026/omkar-s/final-project` differed.
- Claude drafted Memo A (its ship/narrow/defer/stop comparison; it recommends narrow).
- My first real gate session (`evidence/22`). My commands kept running in my home folder, so Claude
  typed the setup commands into my terminal tab; I read each draft and made every decision:
  approved p-d04, p-d07, p-d19; refused p-d02 and p-d18; skipped p-d03 and p-d05; quit at p-d20.
  For p-d01 I typed `approve` instead of `a` and the gate skipped it without saying so (G1).
- On my "Yes, fix it", Claude fixed the review prompt test first (`evidence/23a` → `23b`):
  89 tests pass.
- I wrote the transfer reflection, my F2/F3 and F4–F17 judgments, the Gap Account, Memo B, the
  decision (narrow), the sign-off, part 2 of my recovery review, and my lines in this file. Claude
  asked questions and pointed out gaps (a missing evidence citation, the word "genuine" missing,
  wording that did not match the record, an unclear answer about other AI tools); I made the
  changes I agreed with, and Claude saved my text as written.
- Claude added a dated addendum to Memo A, because Memo A was written a few minutes before my gate
  session and still said no human had used the gate.
- After my sign-off I asked Claude to test everything end to end and fix any bugs. Claude ran every
  README command from a fresh copy, and a separate read-only Claude agent read the code. The bugs in ten rows of the audit-note table were
  fixed test first (`evidence/24a`–`25b`); the worst was that a message id containing `/` could make
  `gate send` write a file outside `outbox/`. Claude also found that it had put my F4–F17 judgments
  into the audit table with an extra column, so GitHub would not have shown them; fixed.
- A second separate review of those fixes found that two of Claude's own fixes were wrong (the
  oversized-email rule and the link check) and that the new lock had races; Claude reworked them
  test first (`evidence/26a`–`26b`). A third review found smaller cases of the same problems; Claude
  fixed eight and wrote one down as a limit (`evidence/27a`–`27b`). Each round found fewer and
  smaller bugs, which is not the same as proving there are none.
- While testing, one of Claude's new tests went live through the very bug it was testing and made
  20 real calls to Claude Sonnet on the synthetic fixtures (about $0.40, estimated). Claude stopped
  it from happening again and disclosed it in `packet/audit-note.md`.
- I asked Claude to check the whole project against the brief. A separate read-only Claude agent
  opened every link in the docs and compared each sentence with its target; Claude fixed the
  mismatches in its own text and left the ones in mine to me. Claude added a "Driver's seat" section
  and a recording placeholder to the README, and a labelled pointer to my decision at the end of my
  transfer reflection. It also replaced my Mac username in `evidence/22`. (Corrected by Claude later on
  2026-12-20: the first version, commit `04049773`, went up in the same push as the fix, so it is still
  in the repository's history; Claude had said "before anything was pushed", which was wrong.)
- On my "do end to end testing", Claude ran everything again on a fresh clone and tried cases no
  earlier pass had tried. It found four more small bugs (U1–U4; the worst: reconcile did not notice
  a sent draft's missing outbox file) and fixed them test first (`evidence/29a`–`29c`): 149 tests pass.
- I corrected two lines in `packet/brief.md` that were no longer true once live mode existed.
- I wrote my two tests (`tests/omkar.test.ts`) without any AI tool. Claude ran each of my three
  drafts and explained what failed (wrong function signatures, then type errors); the third passed.
  Claude checked that each test fails when the code it guards is broken (`evidence/30`), and set a
  30 s time limit for the whole suite after two of its own CLI tests timed out once each.

**Claude contributed / I accepted, changed, rejected:**
- Me: Accepted as it was: I left the bug fixes, the review rounds, the Driver's seat section, the pointer in my reflection, and the end-to-end testing alone. Everything looked solid and matched what we actually did.
- Me: Asked to change: I rewrote the two outdated lines in packet/brief.md (lines 25 and 32) in my own words so they actually match the live runs and where the project landed. I left "Nothing else leaves my machine" and the decision pointer in my reflection just as they were.
- Me: Rejected or unsure about: Still feels a bit weird having those 20 accidental live calls and a few fixes go in after I'd already signed. It all checks out on paper, I just wish I'd caught it before signing off.
- (Fact added by Claude after my "Me:" lines above, 2026-12-20.) On my request for one deep
  end-to-end test that starts over after every fix, Claude ran six full passes on fresh clones, with
  separate Claude reviewers in between. They found twelve more bugs and Claude fixed them test first;
  three of them were in Claude's own earlier fixes (`gate review | head` could still decide a draft
  the person never saw), so `gate review` now takes decisions only when its output is on a terminal.
  Two cases are written down as limits instead (`packet/audit-note.md`, `evidence/31a`–`31k`):
  181 tests pass. Commits: `099922a9`, `a29c75a8`, `05069da8`, `39a8bfc8`, `bf021a27`, and the one that
  added this line.

- (Fact added by Claude, 2026-12-20.) Stranger run: my friend Shreyash ran the project from the README
  on his own Mac, given only the folder link. His Claude Code session typed the commands; he did the
  gate review himself. It found three README gaps (F1 refused after the dev run, `touch state/STOP`
  right after a clean, the Node/npm version note); Claude fixed them (`74c14557`) and re-ran the README
  in order on a fresh clone (`evidence/32`); his raw output is in `evidence/33-stranger-run`. A seventh
  round of review then found two more bugs (extra draft fields reaching `outbox/`, the eval not resuming
  after a token-budget stop), fixed test first (`evidence/34`).
- (Fact added by Claude, 2026-12-20.) On my request for one more round, a ninth round found six more
  small bugs (N1–N6: fake lines at the gate through a line break in a subject, two reconcile gaps, eval
  option gaps, the held-out validator's id rules), fixed test first (`evidence/36`, `evidence/37`):
  199 tests pass. Its claims check also fixed eight stale sentences in Claude's text. A tenth round
  checked those fixes and found five small bugs in them (P1–P5), fixed test first (`evidence/38`,
  `evidence/39`): 207 tests pass. An eleventh round found no bug on the README's path, only four small
  ones (Q1–Q4), fixed test first (`evidence/40`, `evidence/41`): 218 tests pass. A twelfth round
  found one more bug in those fixes (S1: `eval --out newfolder/` crashed after the run) and two small
  ones, and its full pass caught a worse error message from one fix (S5); all fixed test first
  (`evidence/41`–`43`): 223 tests pass. A thirteenth round found no bug on the README's path and
  no refusal of legitimate use, only three cosmetic ones, fixed test first (`evidence/44`, `evidence/45`):
  226 tests pass.

- Me: 2026-12-20: Skipped held-out set 2. Between getting the audit packet cleaned up, fixing the tests, and fitting in the stranger run, I'd rather just leave it out than throw together a rushed second mailbox.
- Me: Honestly, the stranger run went better than I expected. Even with his Claude Code driving the commands, everything held up for someone walking in cold—the only snags were README order things (npm run clean before F1, mkdir -p state before STOP).
- Me: Still bugs me a little that fixes went in after I signed (evidence/24–35) because I like reading everything before putting my name on it. Even so, I'm good with the "narrow" call.
- Me: Fine with my username staying in the GitHub history. It's my repo and my audit trail, no real reason to wipe it.

**Next step:** demo recording, then the final push and the Canvas zip.
