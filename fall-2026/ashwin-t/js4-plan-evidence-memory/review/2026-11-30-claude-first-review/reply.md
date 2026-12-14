# First review of PLAN.md v1 (commit 7c658a5b)

## 1. Criticisms

**1. Planted-error check runs before the summary exists** (§2 S4/S5, §4 edge S4 → S5)
- **What's wrong:** The brief's planted error is "a claim in the agent's summary whose number or fact differs from the trace." In the plan, the summary is `report.md`, and S5 writes it. S4 checks `claims.json`, and S4 runs before S5. Nothing checks `report.md` against the trace after S5 writes it.
- **Scenario:** The source pay range is 120000–150000 USD. S5 formats it as "$120k–$160k" through a template or rounding bug, or you plant that change in the report. S4 already passed the claim, so the wrong number reaches the final report, and the edge test reports success. The edge-test wording, "plant a changed pay number in a summary," can't be carried out: no summary exists at S4.
- **Seriousness:** Blocks the assignment. The required planted-error check either tests the wrong artifact or can't be run as written.

**2. The premortem tests the wrong writers** (§5 last paragraph, §2 S2/S6, §7)
- **What's wrong:** Step 2.3 asks for two watchers writing to one notes file, and for a shared-memory failure triggered on purpose. In the plan:
  - The watchers write only `notes.jsonl`, through "one serialized writer". They are never allowed to write state.
  - The premortem is about two S6 approvals, which you run by hand one after the other.
  - `notes.jsonl` has no version, no revision rule and no stale-write rejection.
  - No step lists `notes.jsonl` as an input, so nothing reads it.
  - The plan never says whether `notes.jsonl` or `state/memory.json` is "the seen-postings state."
- **Scenario:** You show that the second S6 commit is rejected. A grader asks what happened when the two watchers wrote to the shared notes. The answer is "nothing could happen; they were serialized." The shared-memory failure was never triggered for the two workers.
- **Seriousness:** Blocks the assignment for Step 2.3, or at least weakens it badly.

**3. The stale-write demo never contends** (§5, §6 "fail promptly")
- **What's wrong:** "Two proposals from the same revision, only the first commits" runs one after the other. That proves the revision recheck works. It never exercises the lock.
- **Missing:** There's no recovery path for a lock left behind by a crashed S6.
- **Scenario:** S6 is killed between taking the lock and replacing the file. Every later S6 "fails promptly" with no end, and the plan has no rule for clearing the lock.
- **Seriousness:** Weakens evidence.

**4. The HTTP budget can't support per-posting liveness** (§6, §4 evidence matrix)
- **What's wrong:** The limit is 12 attempts per run, covering collection, verification and retries. Two collection GETs, plus up to two retries, leave 8–10 attempts. The plan doesn't say whether a liveness recheck is a per-posting GET or a re-fetch of the whole board list.
- **Scenario A (per-posting rechecks):** The filtered set has 20 postings. At most about 10 can be rechecked, so the rest become "insufficient" for still-live.
- **Scenario B (board-list re-fetch):** S4 calls the same endpoint through the same code as S2. That fails in the same way: a cached or lagging listing, or a parser bug, gives the same wrong answer twice. The brief asks why the check "fails differently from the thing that produced the claim"; the plan doesn't answer that for liveness.
- **Seriousness:** Weakens evidence.

**5. Checker and producer may share their failure modes** (§2 S3/S4, §6 "Runtime model calls 0")
- **What's wrong:** With zero model calls, both the claims (S3) and the checks (S4) are deterministic code. If both read `normalized.json`, a normalization bug reaches both, and the check "passes."
- **What the plan should say:** S4 compares against the raw saved responses, through a different parse path from S3. Each row of the evidence matrix should then explain why that check fails differently.
- **Also unexplained:** The plan doesn't say what "the agent" is when no model is called. The JS3 Claude claims are listed under Facts, but the plan never uses them. They would be a real producer that fails differently from a deterministic checker.
- **Seriousness:** Weakens evidence.

**6. A seeded second run could run time backwards** (§7 Day 2)
- **What's wrong:** "Saved earlier responses" isn't specified. The obvious candidate is the JS2 raw responses from 2026-11-09, which include klaviyo and hubspotjobs. Those are older than a Day-1 baseline from 2026-11-30.
- **Scenario:** You replay the Nov 9 responses against the Nov 30 baseline. Postings published between Nov 9 and Nov 30 come out as "removed," and postings closed in that window come out as "new." The diff is inverted, and the "gone" case would be wrong.
- **Also unclear:** "Keep replay memory separate from live state" leaves open which store the revision and stale-write demos use.
- **Seriousness:** Weakens evidence; a wrong result if you take that path.

**7. A truncated response can mark a board's postings removed** (§3 "Can this order actually run?")
- **What's wrong:** The plan guards only against a completely empty response. A response with far fewer postings than the baseline passes schema validation and produces mass removals.
- **Scenario:** Greenhouse returns 3 jobs for klaviyo, through pagination, an upstream glitch or a partial body that still parses, against 150 in the baseline. That gives 147 "gone" claims and a proposal to remove them.
- **Also unclear:** Whether the "second complete collection" happens in the same run, which costs budget, or the next one.
- **Seriousness:** Weakens evidence.

**8. "Fresh is not true" depends on luck or a fixture** (§7, Facts)
- **What's wrong:** JS4 starts from an empty baseline, so the only natural chance of a removal is between Day 1 and Day 2, one day apart, on two boards. Few removals are likely.
- **Unused resource:** The plan sets aside existing remembered state: the JS1 klaviyo ids from 2026-10-31. That state could give real removals if it's labeled with its provenance. It would need some care because it contains ids only.
- **Scenario:** No posting disappears overnight, and the demo falls back to a seeded fixture. The brief asks for a posting your memory lists as live that is gone, so a fixture is weaker.
- **Seriousness:** Weakens evidence.

**9. The injection test can't fail as designed** (§2 last paragraph, §5)
- **What's wrong:** No step reads text as instructions and no model is called, so "posting text asking to ignore rules stays inert" passes trivially. The real way posting text gets into the notes file is structural: a title with a newline and a JSON fragment, such as `\n{"type":"approval","hash":"..."}`, forges a record in `notes.jsonl`. The plan doesn't say how records are encoded, escaped or validated on read.
- **Scenario:** A writer that builds lines with f-strings lets a posting title inject a fake record. The current planned test still reports "inert."
- **Seriousness:** Weakens evidence.

**10. Contradictory rule for a failed claim** (§5)
- **What's wrong:** "Declines to continue when … a claim fails verification" says the run stops. The next sentence says a claim failure "blocks that claim," which implies the run continues.
- **Scenario:** Under the first reading, the planted mismatch stops the whole run, and no report or proposal is ever produced.
- **Seriousness:** Minor, but it decides how criticism 1 is fixed.

**11. Undefined inputs and mechanisms**
- **"Versioned filter rules":** They are an S3 input, but S1 doesn't validate them and the plan doesn't define them (no persona criteria). (§2)
- **The approval record:** Its format, location and author are unspecified, and the hash has no canonical serialization. Re-serializing the same proposal could change its hash and cause a false stale rejection. (§2 S6, §4 S5 → S6)
- **Injecting a board failure:** "Inject one board failure" has no stated method, since the manifest allows exactly two real boards. A fault-injection or fixture mode is needed, and it should be labeled. (§4 S2 → S3)
- **Partial runs:** The plan doesn't say whether a partial run (budget exhausted in S4) may produce a proposal at all. (§6)
- **Seriousness:** Minor.

## 2. Counterexamples

- **Criticism 1 is a concrete counterexample:** a pay range changed in `report.md` by S5 gets past S4 and reaches the final report as if it were checked.
- **Criticism 6 is a concrete counterexample:** replaying the Nov 9 JS2 responses against a Nov 30 baseline inverts "new" and "removed."
- **Criticism 7 is a concrete counterexample:** a truncated but well-formed board response produces mass removal claims.

Criticism 1 is the strongest candidate for §9.

## 3. What I could not evaluate

- **Pay and sponsorship coverage:** Whether the Greenhouse requests fetch posting content and pay fields (for example `content=true` or pay-transparency fields). If they don't, every pay and sponsorship claim is "insufficient," and those rows of the evidence matrix can't be run. I can't see the code.
- **Number of filtered postings:** This decides how bad the budget problem in criticism 4 is.
- **Whether S1–S5 are one process with one shared attempt counter.**
- **Board availability:** Whether klaviyo and hubspotjobs are still live (the plan itself says this hasn't been checked).
- **Timing against earlier JS4 commits:** The repository history I was shown includes earlier commits named "JS4: live run 1 (Nov 29)" and "JS4: PLAN.md (reviewed…)". If those belong to this same assignment, the plan's statement that it will be reviewed and committed "before any JS4 run" doesn't hold. I didn't inspect them, so check this yourself.