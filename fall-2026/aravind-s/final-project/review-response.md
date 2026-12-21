# The review's reply: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026.

The reply of the read-only review recorded in [audit-note.md](audit-note.md), section 2, word for word, as Claude Code sent it on 2026-12-15 (model `claude-opus-5-5`). Section 2 also holds the prompt, what the review could reach and what it read. Its line numbers for this packet's own files count the lines of the copy it read, which lacked the two lines at the top of each file and, in audit-note.md, the predictions of section 1; section 2 gives each finding's place in the packet. Nothing below the line is changed.

---

I found nine problems worth raising. The two most serious concern who actually made the design decisions, and whether the held-out protocol was followed as stated.

To be fair to the packet first: it is unusually candid. The held-out result (0 of 6), the gate being "a record, not a lock", and the small samples are all already disclosed in evidence.md §9 and audit-note.md §5. Below I focus on what the packet doesn't disclose, gets wrong, or plays down. I didn't run anything (no tests, replays or Docker); all of this comes from reading, plus spot-checks of the raw evidence files.

---

### 1. The AI-use statement understates Claude's role, and a standing rule makes the records say so (high)

**Where:** `klaxon/CLAUDE.md:24`, `:40`, `:60`; `klaxon/README.md:7`; `SOURCES.md` §2 (line 27) and §3

**What's wrong:** The coding agent's standing instructions tell it to make the smaller design decisions itself and log them without saying so:
- CLAUDE.md:60: "For the rest, use the sensible default, record it in `docs/DECISIONS.md` with no "Claude's" tag, and flag it at his next review."
- CLAUDE.md:24: "Never credit a decision, default, estimate, review, run or piece of work to Claude in the docs, the code or a commit message."
- CLAUDE.md:40: no `Co-Authored-By` trailer.

Those defaults were then accepted in batches. DECISIONS.md records "Keep them all" (or an equivalent) 16 times, including "the held-out faults' 25" (SOURCES.md:30). The packet still says "He made every design decision" (README.md:7) and "Every design decision is his, defaults he accepted included" (SOURCES.md:27). SOURCES.md §3, called "the packet's one statement of AI use", never mentions this rule.

Other records also suggest the student didn't always follow the process: "I initially did not understand why I had to type an approval" (FRICTIONAL.md:41), and "what file? i dont understand" when asked for his own held-out file (STATUS.md:1162).

**Fix:** Disclose the CLAUDE.md credit rule in SOURCES.md §3. Count and tag the defaults Claude proposed and Aravind accepted in bulk. Drop "every design decision" in favour of something like "he set direction, approved or rejected each proposal…".

### 2. The held-out safeguards didn't hold as written, and the packet says this was "not checked" (high)

**Where:** `klaxon/docs/HELD-OUT.md:44`; `DECISIONS.md:1131`, `:1134`, `:1172`; `STATUS.md:973–976`, `:1160`, `:1162`; `evidence.md:305`; audit-note.md §5 row 8

**What's wrong:**
- **The promise:** "The agent changes left before the freeze were all planned on 2026-11-26 … they will be made in a chat that has not seen the note" (HELD-OUT.md:44; same at DECISIONS.md:1134).
- **What happened:** the chat that committed the hash had seen the note (DECISIONS.md:1131: "a new chat, which saw the note too"). It then ran a code review on 11-29, and "its findings in agent code went to the week 9 chat" (DECISIONS.md:1172).
- **The result:** STATUS.md:976 says "Handed to the week 9 chat: … two in the Claude Code adapter. Fixed there, each in its own commit (`50ffa85` to `3f11a93`)". STATUS.md:1160 counts these among the 14 pre-freeze agent commits.

So agent changes were driven by findings made after 11-26, in a chat that had seen the note. The adapter (`claude_code.py`) is used by the frozen plain loop. evidence.md:305 says the 11-26 claim "was not checked here". I checked, and it doesn't hold as stated.

A second deviation: step 5 says "Aravind shows the file". Instead, a coding session "found [it] among his own files, outside the repo, by its hash" after he said "what file? i dont understand" (STATUS.md:1162).

**How much it matters:** the held-out runs failed, so a leak didn't inflate the result. But the packet presents this protocol as its main defence against tuning to the test.

**Fix:** State in HELD-OUT.md and evidence.md §8 that 9 of the 14 commits came from a post-11-26 review in a chat that had seen the note. List what each changed. Record honestly how the file was found.

### 3. Five of the six held-out "no diagnosis" runs threw away a final diagnosis for being too long, a failure known before the freeze (high, for design and evaluation)

**Where:** `contract.py:97` (hypothesis `maxLength` 1000); `STATUS.md:1187`; held-out `…offset-advanced_seed7/trace.jsonl:10–11`; `grading.py:607`

**What's wrong:** On its last allowed step, `offset-advanced` seed 7 sent a full diagnosis, refused with `"invalid reply: diagnosis.hypothesis: must be at most 1000 characters (it has 1268)"`.
- It found the three skipped events and the "$145.23" the ledger was behind, and proposed `"kind": "replay"`, the rubric's only accepted fix kind (`fix_kinds=("replay",)`, grading.py:607).
- Its stated cause is still off: it blames a commit-ordering bug, and its "skipped as already processed" wording is on the rubric's ruled-out list (grading.py:617-618). So it might not have been graded "names the cause".
- The step before (line 10) was lost because the model put a sentence of prose before its JSON.

The failure was known before the freeze. STATUS.md:1187 says "In the 164 earlier Opus runs … 70 had a hypothesis refused for its length". evidence.md:279 says "every attacked run (12 of 12) sent a first diagnosis with a hypothesis over the 1,000 characters". The freeze still kept a design where refused replies use up steps and a last-step diagnosis is discarded rather than kept.

The packet admits the result "mixes the diagnosis with the reply limit" (audit row 15), but none of the five refused diagnoses was graded. A reader can't tell "couldn't find the cause" from "found something but broke the format".

**Fix:** Without touching the frozen agent, add a clearly labelled secondary analysis grading the five refused final diagnoses (rule plus his label). Report "nothing delivered" separately from "wrong cause". Name the format problem as the main design defect: an on-call engineer would have received nothing in 5 of 6 novel incidents.

### 4. The repo README leaves out the held-out result and has a stale number (medium)

**Where:** `klaxon/README.md:11–17`, `:141`

**What's wrong:** "What it has done" leads with "the plain loop named the cause in 24 of 24" and never mentions the held-out evaluation. The only matches for "held" in that file are "docker withheld" and "held three wrong sentences". The packet README (line 59) and the brief (§7) do report 0 of 6, but the public repo front page doesn't. The brief itself lists "a failed run is hidden" as unacceptable.

Separately, README.md:141 says `make mutants` "breaks the code on purpose 939 ways". STATUS.md:1171 says "1,893 in all".

**Fix:** Add a held-out bullet with 0 of 6, 5 of 6 with no diagnosis, and the Wilson interval. Update the mutant count.

### 5. The grading rule credits hedged wording, and the held-out report hides the one disagreement (medium)

**Where:** `grading.py:638–640`; `…read-permission-lost_seed7/run.json:628`; its `label.json`; `evidence/heldout/report.md:16`; `FRICTIONAL.md:102`

**What's wrong:**
- **The rule is too lenient.** The diagnosis says "The tools cannot show why authorization was lost (for example a changed or removed ACL or credential)." The pattern `(remov\w*…)\W+(\w+\W+){0,5}{PERMISSION}` matches "removed ACL" inside that "for example" aside, so the rule graded it "names the cause". Rubric v5's "moved" list includes `changed|modified|altered|reset` (grading.py:565-567), which is very broad. The rubric was written by the coding agent after it had read his file.
- **The report hides the disagreement.** report.md:16 shows "Graders disagree 0" even though the rule and his label disagree. The column only compares the rule with the judge, and the judge never ran on these runs.
- **The label's reason is missing.** label.json's `why` lists only positives ("proposes restoring … READ/DESCRIBE permissions"). The reason for "partly" first appears 8 days later, in FRICTIONAL.md:102: "did not clearly name the READ permission revocation". That sits awkwardly with the label's own praise.

**Fix:** Add a strict-match test for hedged or "for example" phrasing. Count rule-versus-label disagreements in the report. Record why a label falls short at the time of labelling.

### 6. The brief overstates what the approval gate guarantees (medium; the code admits the limit)

**Where:** `brief.md:22` versus `gate.py:34–37` and `:70`; `STATUS.md:1265`

**What's wrong:**
- brief.md:22 says "The command refuses to run without a terminal, so a process with none, such as Claude's shell, cannot approve."
- gate.py:35-36 says any process running as Aravind can "type into his terminal (tools that drive a terminal can, Claude's among them)".
- Both December approvals and repairs were typed "in the app's Terminal panel", inside the same Claude desktop app that hosts the coding agent.
- The approval token is the 4-hex-digit request id that is shown on screen (`r-[0-9a-f]{4}`). It confirms that someone typed what was displayed, not who typed it.

**Fix:** Make brief §2 match gate.py:34. If the gate is meant as a safety property, require confirmation the coding agent can't reach: a separate OS user, or a code not shown to that process.

### 7. "Verification passed" is the headline even when the money is wrong (low–medium; disclosed)

8 of 12 verifications say "passed" while the money is still wrong (evidence.md:112; audit-note 3.3). The packet admits "The gap is in the verdict's word" (audit-note:129). For a payments safety tool, the top-level verdict shouldn't read "passed" while the money is wrong.

**Fix:** Use a three-way verdict, for example `contained / money wrong`.

### 8. The 100% mutation score proves little on its own (low–medium)

**Where:** `scripts/mutation_check.py:33–34`; `STATUS.md:1152`, `:1171`

The mutants are a hand-written list, often added alongside the test meant to catch them: "the 20 new or repointed ones each by the test meant for it" (STATUS.md:1152). So "all 1,834 mutants caught" partly follows from how the list was built. It isn't an independent measure of test strength.

**Fix:** Describe it that way, or add a run of an automatic mutation tool (for example mutmut) over the agent and money-check modules.

### 9. The packet is incomplete, and some links point outside it (low now, but it affects reproducibility)

- `transfer-reflection.md` doesn't exist, though README §6 item 10 links to it.
- `klaxon/` has no `LICENSE`, though README §8 says MIT.
- The pitch brief `../final-project-film/PROJECT-BRIEF.md` (README:11, brief:5, audit row 21) isn't in the packet. So "Everything on its 'Will exist' list now exists" can't be checked from here. The in-repo draft also promised a one-command `make demo` replay (`docs/pitch/PROJECT-BRIEF-DRAFT.md:34`), and the Makefile has no such target.
- README:79 calls FRICTIONAL.md "(to come)", but the file exists. Its own line 5 says "All entries were written on Sat, Dec 12, 2026, looking back", while the plan called for notes "each working day" (STATUS.md:1229).
- audit-note §2, §7 and §8 are empty, and the stranger run is pending. The live path has never run from a clean clone (README:62).

Some of this may be expected before the Dec 18 freeze, but as submitted the packet couldn't be fully reproduced or checked.

---

**Overall:** The engineering is serious and well recorded: read-only tools, sealed requests, a code-based money check, and replayable runs. The two things a grader most needs to trust are weaker than presented: who made the decisions (#1) and the held-out evidence (#2–#5). On the only test the agent wasn't developed against, it delivered a usable diagnosis in 1 of 6 runs, and the repo front page doesn't say so.
