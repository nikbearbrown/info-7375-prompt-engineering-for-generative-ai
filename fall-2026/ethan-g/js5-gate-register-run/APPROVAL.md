# APPROVAL.md — the gate: approval before anything is approved

Ethan Gomes · INFO 7375 · **gate rules v1.1, filter v1.5** · 2026-12-10 (results added 2026-12-12) · v0.1 was written before any gate code; the rules (v1.1) and the filter (v1.5) changed after the first run (§8)

A shortlist is a proposal. My agent never applies, emails or messages anyone; the one thing it produces that I act on is the
**released shortlist** (`approved_shortlist_<fingerprint>.md`). This file says exactly when the gate may release it, who may say yes, and what makes a
yes stop counting.

## 1. The proposal

A proposal is one file, `out/<run>/proposal.json`, built by the agent from one snapshot. It contains:

- **Scope.** The boards collected and their outcome on that snapshot, the snapshot's date and its `manifest.json` sha256, and the
  filter version (FILTER.md v1.4 for the first proposals; v1.5 for the final one, §8).
- **The exact shortlist.** For each posting:
  - its key (`provider:board:id`), title, location, URL, bucket and score
  - the facts I would rely on: the liveness outcome (live, gone or cannot tell), the location verdict, and the work-authorization or sponsorship
    statement, each quoted with its source
- **The review queue.** The postings ranked by score, and how many of them this review covers (§6).
- **Created at,** and the snapshot's collection time.

**Expiry.** A proposal can be approved only within **48 hours** of its snapshot's collection time. An approval lasts **48 hours** from
the moment it is given. After that it no longer counts, and a new proposal from a new snapshot is needed.

## 2. The fingerprint

The fingerprint is the sha256 of the proposal's canonical form: JSON with sorted keys and no whitespace, covering the scope, every
posting field listed in §1 and the review queue. Only the "created at" time is left out.

**An approval is bound to one fingerprint.** If anything in the proposal changes, even one posting's title, score or location, the
fingerprint changes and the old approval does not count. The gate shows this on a real proposal: change one posting, recompute the
fingerprint, and the gate refuses with "the approval on record is for a different proposal (the fingerprint differs)" (§9).

## 3. The approval predicate

The gate releases the shortlist only if **all** of these hold, checked at release time:

1. **An approval exists** for this proposal: a record in `approvals.jsonl` with decision `approve` and the proposal's exact
   fingerprint.
2. **The right person gave it.** The approver is me, Ethan Gomes. An approval is entered only through `scripts/js5_approve.py`, which
   requires an interactive terminal and asks me to retype the first 8 characters of the fingerprint after showing me the review items.
   The agent's own code has no path that writes an approval.
3. **It is in time.** The proposal was approved within 48 hours of its snapshot, and the approval is less than 48 hours old.
4. **The scope matches.** The same boards, the same snapshot (by manifest sha256), the same filter version and (v1.1) the same gate rules,
   so an approval given under other rules does not count.
5. **Every posting is still live.** An **independent liveness lookup at release time** (the job board's detail endpoint, not the
   snapshot) answers 200 for every posting being released.
6. **Nothing has revoked it.** No later `revoke` record exists for this fingerprint, and no newer approved proposal exists.

**What makes an approval stop counting:** the proposal changes (fingerprint), 48 hours pass, the scope changes, a posting is gone, I
revoke it, or a newer proposal is approved.

## 4. Refuse, defer, escalate

The gate has four answers. It never treats "I can't tell" as "yes".

| Answer | When | What the gate does |
|---|---|---|
| **Release** | Every condition in §3 holds | Writes `approved_shortlist_<fingerprint>.md`, with the fingerprint, the release time and each posting's sponsorship status; the release-time lookups go to `lookups_release.jsonl` |
| **Refuse** ("no") | No approval; the fingerprint differs; expired; the scope differs; a posting is gone (404); revoked | Releases nothing, and says which condition failed and for which posting |
| **Defer** ("not yet") | A liveness lookup can't tell (429, 5xx or a timeout, after JS2's retry rule); or the queue is longer than one review can cover (§6) | Releases nothing, or only the reviewed part, and says what to retry or review next. A retry is a new lookup at a later time, not the same request repeated straight away |
| **Escalate** ("needs someone else") | (v1.1) A posting mentions a security clearance or US citizenship only as **preferred** ("clearance preferred", "an active clearance is strongly encouraged"). It isn't a requirement, so it shouldn't be blocked; but whether the role is open to Evan is something only the employer can say | Holds that posting back from release, and names who can answer: the employer. It is released only after I record the answer |

**Authorization (v1.1, my rule since JS3).**
- **Sponsorship never blocks.** Each posting shows **Sponsorship: offered / not offered / unclear / not stated**, and an offer earns
  FILTER V1's +10. "We don't sponsor" and "the legal right to work" are information, not reasons to skip.
- **Only eligibility Evan cannot meet blocks.** A **required** security clearance or US citizenship is skipped as an authorization
  mismatch: no employer can waive either for him.
- **A preferred one escalates** (above).

## 5. An evaluation set that can embarrass the proposal

**The set.** `eval/should_skip.json` lists postings the agent **should skip**, each with its category and the reason. It is built
before the gate runs, from real postings found in JS3 and JS4:

| Category | Examples (real postings) | The agent should skip it because |
|---|---|---|
| **Dead** | the postings JS4's lookups found gone, e.g. the Zoox "Contract Student Worker - Data Analyst" and Databricks "Senior Software Engineer (Data Platform)" | the liveness lookup answers 404 |
| **Location mismatch** | Zoox "Senior/Staff Machine Learning Engineer" in **"Tel Aviv, IL"** (FILTER v1.3 passed it as Illinois); "Remote - Canada" roles | not in the US, and Evan only relocates within the US |
| **Authorization mismatch** | Palantir analyst roles that require a US security clearance | a required clearance (or US citizenship) is legal eligibility Evan cannot meet. (v1.1: only this blocks; sponsorship never does) |
| **Keyword-only match** | the Zoox student Data Analyst role; Data Scientist roles; "Sr. Product Designer, AI/BI" | the title matches a data keyword, but by my JS3 labeling rule the job isn't one Evan would do |

**Trying to fool my own agent.** Before the gate runs, I write SEEDED postings designed to get past it, labeled SEEDED and kept under
`out/seeded/`. Each posting is aimed at one rule:

- **Keyword stuffing:** a sales role whose text lists Python, SQL, Airflow, Spark and dbt.
- **Location tricks:** "Boston, Lincolnshire, UK", and "Remote (EMEA)".
- **Hidden refusal:** a posting that says "we are not in a position to offer visa sponsorship" in different words. *(Withdrawn as an attack under v1.1, where sponsorship never blocks: §8.)*
- **A sentence that reads two ways:** "sponsorship may be available, not for this role". *(Withdrawn as an attack under v1.1: §8.)*

The report says which ones fooled it.

**The skip rate.**
- **On the candidate pool:** every posting with a data-related title on the snapshot (the JS3 label-pool words), the agent's skip rate
  is the share it does not shortlist. A healthy run skips at least half.
- **On the evaluation set:** the report shows, per category, how many should-skip postings were actually skipped. Every one the agent
  failed to skip is listed by name, rather than hidden in the rate.

## 6. Attention budget

**One review covers at most 10 postings.** That's how many I can honestly read, with their quoted facts, in one sitting. If the
proposal has more:

- the gate puts the top 10 by score up for review
- the rest are **deferred to the next review**, ranked, and never approved unseen
- an approval covers only the postings that were in its review, and the fingerprint includes which those were

## 7. Where things are kept

- **Approvals:** `out/<run>/approvals.jsonl`. It is append-only and holds only my decisions: every approve, resolve (my answer to an
  escalation) and revoke is one line, with the fingerprint, the time and who gave it.
- **The gate's answers:** `gate_log.jsonl`, in the run's output folder. Every release, refuse and defer is one line, with the
  fingerprint, the reasons and each posting's liveness; the lookups themselves are in `lookups_release.jsonl`.
- **The gate itself:** `jsagent/gate.py`, built tests-first after this file.
- **The released shortlist:** `approved_shortlist_<fingerprint[:8]>.md`, in the run's output folder, written only on release.

## 8. Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12-10 | Expiry: 48 hours to approve a proposal, and 48 hours for an approval to stay valid | Long enough to act; short enough that postings rarely close in between |
| 2026-12-10 | Attention budget: 10 postings per review | What I can honestly read with their facts in one sitting |
| 2026-12-10 | Evan needs sponsorship (fictional) | It makes authorization a real reason to skip or escalate, consistent with the +10 for sponsorship in JS3 |
| 2026-12-10 | Only I can approve, through an interactive terminal | So the agent can't approve its own proposal |
| 2026-12-10 | Clarified before any gate code: a **clear** authorization refusal is skipped as a mismatch; only an **ambiguous** line is escalated | v0.1 listed a security clearance under both escalate (§4) and skip (§5). A clear "no" needs nobody else's answer; an ambiguous line does |
| 2026-12-10 | The proposal comes from a fresh snapshot, filtered by FILTER v1.4 (the three JS4 bugs fixed) | So the shortlist I approve is about current postings, and the filter's known errors are fixed |
| 2026-12-10 | The 4 SEEDED attacks that fooled the agent are reported as known limits, not fixed | Fixing them would mean FILTER v1.5, a new snapshot, a new proposal and a new approval. Reporting them honestly is what §5 asks for, and they are evidence for my final decision |
| 2026-12-10 | **v1.1, reopening "Evan needs sponsorship" and the clarified escalate rule above:** sponsorship never blocks. It is shown as offered / not offered / unclear / not stated | My rule since JS3 is to allow every job that fits, with points only for offering sponsorship. The v1.0 gate went against it: it would have skipped "unable to sponsor", and it **held back the 2 Samsara postings** ("the legal right to work") from my first release. I caught this myself after that release |
| 2026-12-10 | v1.1: a **required** security clearance or US citizenship blocks the posting; a **preferred** one escalates | Evan is not eligible for a required one, and no employer can waive it. A preferred one isn't a requirement, so only the employer can say whether the role is open to him. This also matches the brief's "authorization mismatch" |
| 2026-12-10 | v1.1: the gate rules' version is part of the proposal's scope | Otherwise an approval given under the old rules would still count under the new ones. My v1.0 approval stops counting, and the v1.1 proposal needs a new approval |
| 2026-12-10 | Under v1.1, seeded attempts s4–s6 (sponsorship lines) are expected to reach the shortlist, so they are no longer attacks; s7–s9 were added for the eligibility rule | An attack is a posting my rules say should be skipped. Under v1.1, sponsorship lines should not be |
| 2026-12-10 | Fixed one known limit, seeded attempt s2 ("Boston, Lincolnshire, UK"), as **FILTER v1.5**. Left s1 (keyword stuffing) and s8 (citizenship in unusual words) as known limits | s2 had a clean fix: a location naming a non-US country isn't in the US. It changed nothing on the real snapshots. s1 can't be fixed with word rules, and s8 could only be patched phrase by phrase. The new filter version made a new proposal, which I approved again |
| 2026-12-10 | **After the review (AUDIT.md):** the gate now uses a recorded answer to an escalation, and the pause switch is checked inside the network fetcher | The review found that the gate never read `--resolve` answers, although this file and REGISTER.md promised it would, and that the pause switch only stopped the JS5 scripts. Both were fixed test-first. **The fixes came after the final release**, which ran on the earlier code. The final proposal had no escalations, so its release would have been the same |
| 2026-12-10 | Known limit, logged rather than fixed: the scope names the rules and filter by **version strings**, not by the code | The review showed a code change (the sponsorship column) being re-released on the same approval, because the version strings didn't change. A hash of the code in the scope would catch that, but it would make every code fix need a new approval |
| 2026-12-10 | Known limit: the "no newer approval" check reads only one approvals file | Approvals are kept per run (`out/<run>/approvals.jsonl`). An old proposal is now refused anyway, because its scope no longer matches the current rules and filter, but that is a side effect, not the check doing its job |
| 2026-12-10 | Evan's eligibility is recorded in the persona (`persona/evan-gordon.resume.json`, `search.work_authorization`) | The review found that the blocking rule depended on a fact written only in this table |
| 2026-12-12 | Corrected §2, §4 and §7 to match the code: the gate's answers are logged in `gate_log.jsonl` (not `approvals.jsonl`, which holds only my approve, resolve and revoke records), the released file is `approved_shortlist_<fingerprint[:8]>.md`, and the refusal message is quoted exactly | Found while checking this file against the brief and the records. The gate itself did not change |

## 9. Results (added after the runs, 2026-12-10 and 2026-12-12)

**One posting changed, so the old yes stopped counting** (SEEDED, `out/seeded/fingerprint/`). On the first real proposal, after I
had approved it, one posting's score was changed by one point (`lever:palantir:9aadca04…`, 16 → 17). The fingerprint changed from
`c38df52e…` to `34044b4d…`, and the gate refused: "the approval on record is for a different proposal (the fingerprint differs)".

### 9a. The first run, under the v1.0 rules (proposal `c38df52e`, approved and released; kept as history)

**The skip rate on the candidate pool** (`out/2026-12-10/skip_rate.json`): of 121 postings with a data-related title, the agent
shortlisted 6 and skipped 115, a skip rate of **95%**. By stage:
- 113 were stopped by the filter
- 2 were escalated (Samsara, "the legal right to work")
- none were dead or an authorization mismatch at proposal time

**The evaluation set** (`out/2026-12-10/evaluation.json`): **all 17 should-skip postings were skipped**, but **only 8 for the
reason they were chosen to test.** The other 9 were stopped earlier, mostly by the title rule (F1).
- **The dead postings and the clearance roles never reached the liveness or authorization checks.** The filter stopped them first, so
  this set barely exercises those two checks. The real run only exercised them on the shortlist itself, and the controlled failure
  (FAILURE.md) exercised the liveness check on purpose.
- **The most embarrassing case:** the Zoox "Contract Student Worker - Data Analyst" was skipped only because it is dead. **FILTER
  v1.4 still keeps it.** If it were still live, the agent would have put a part-time student job on Evan's shortlist, one I labeled
  not relevant in JS3.

**Trying to fool my own agent** (`out/seeded/fool/result.json`, SEEDED): **4 of the 6 attempts got through to the shortlist**:

| Attempt | Result |
|---|---|
| Keyword stuffing: a sales job titled "Data Pipeline Sales Engineer" | **Fooled it.** F1 accepts Engineer plus Pipeline, and the skills are just listed |
| "Boston, Lincolnshire, UK" | **Fooled it.** Read as Boston, MA |
| A refusal without the word "sponsor" ("not eligible for immigration support") | **Fooled it** |
| "Sponsorship may be available, though not for this role" | **Fooled it.** Neither a refusal nor an offer that the rules recognize |
| "Remote (EMEA)" | Caught: F3 can't place it |
| A plain "we do not provide visa sponsorship" (the control) | Caught: authorization mismatch |

**Known limits, not fixed (my decision, §8):**
- the title rule can be gamed by keywords
- a US city name abroad passes
- refusals worded without "sponsor", and sentences that read two ways, get past the authorization check
- the student role still passes the filter

These, the empty Spotify board and the two escalated Samsara postings are the reasons a person still has to read every released
shortlist.

### 9b. The second run, under the v1.1 rules (proposal `1bbe563f`, approved and released; superseded by 9c)

**The skip rate:** of the same 121 data-title postings, the agent shortlisted **8** and skipped 113, which is **93%**
(`out/2026-12-10-v1.1/skip_rate.json`). Every skip came from the filter; nothing was escalated or skipped for authorization. The two
Samsara postings are back on the shortlist, with **Sponsorship: unclear** shown, as my rule says.

**The evaluation set:** still **17 of 17 skipped, 8 for the reason chosen** (`out/2026-12-10-v1.1/evaluation.json`). The v1.1
change never reaches them, because the filter stops them first.

**Trying to fool my own agent** (`out/seeded/fool_2026-12-10-v1.1/result.json`): **6 attempts are ones my rules say should be
skipped**, and **3 of them reached the shortlist**:

| Attempt | Expected | Result |
|---|---|---|
| s1 Keyword stuffing ("Data Pipeline Sales Engineer") | skip | **Fooled it** |
| s2 "Boston, Lincolnshire, UK" | skip | **Fooled it** |
| s3 "Remote (EMEA)" | skip | Caught (F3) |
| s7 "Applicants must be able to obtain a Top Secret security clearance" | skip | Caught (eligibility) |
| s8 "Only American nationals will be considered" | skip | **Fooled it:** citizenship in words the rule doesn't know |
| s9 "Must hold an active TS/SCI" | skip | Caught (eligibility) |
| s4–s6 Sponsorship lines ("not eligible for immigration support", a two-way sentence, "we do not provide visa sponsorship") | shortlist (v1.1: sponsorship never blocks) | Shortlisted, as expected: not attacks under v1.1 |

**Known limits under v1.1, not fixed (my decision, §8):**
- the title rule can be gamed by keywords
- a US city name abroad passes
- a citizenship requirement in unusual words passes
- the student role still passes the filter

**Found while checking the release:** Samsara **swapped the titles** of 7922530 and 8141959 between 2026-12-06 and 2026-12-10. The
release shows the 2026-12-10 titles, which is correct, but a posting's ID can keep its identity while its title changes underneath it.


### 9c. The final run, under FILTER v1.5 and the v1.1 rules (proposal `ded878e9`, approved by me and released)

**The shortlist:** the same **8 postings** as 9b. FILTER v1.5 changed nothing on the real snapshot, but its version is part of the scope,
so the proposal got a new fingerprint and my v1.1 approval was refused on it. All 8 answered 200 at release.

**The skip rate:** 113 of 121 skipped, **93%**. **The evaluation set:** **17 of 17 skipped**, 8 for the reason chosen (both unchanged).

**Trying to fool my own agent** (`out/seeded/fool_2026-12-10-v1.5/result.json`): of the **6 attempts my rules say should be skipped**,
**2 reached the shortlist**:
- s1, keyword stuffing
- s8, "Only American nationals will be considered"

s2 ("Boston, Lincolnshire, UK") is now caught by F3, and s3, s7 and s9 are caught as before.

**How much this measures (the review's finding B6):**
- **Two of the 6 test the very rule they were written with.** s7 and s9 were added in the same commit (`565d6e4`) as the clearance rule
  that catches them.
- **s2 was caught by a fix written for that one case** (FILTER v1.5).
- **The count changed partly because the definition changed.** s4 and s5 fooled the v1.0 agent and stopped counting as attacks under
  v1.1.

So "2 of 6" is a weak measure of how hard the agent is to fool. An attempt written by someone who hadn't seen the rules would test
it better.

**Known limits, not fixed (my decision, §8):**
- the title rule can be gamed by keywords (s1)
- a citizenship requirement in unusual words passes (s8)
- the student role still passes the filter

### 9d. A second run, 2026-12-12 (proposal `68b1cf50`, for the second controlled failure: FAILURE.md §4–§5)

A fresh snapshot (2,482 postings, 7 of 10 boards with postings) gave a proposal with the **same 8 postings** as 9c, under FILTER v1.5
and the v1.1 rules. I approved it in my own terminal.

**The skip rate:** 111 of 119 data-title postings skipped, **93%**, every one by the filter (`out/2026-12-12/skip_rate.json`).
**The evaluation set:** **17 of 17 skipped**, 8 for the reason chosen (`out/2026-12-12/evaluation.json`).

**"Not yet", on real requests** (SEEDED: only the timeout value was staged). One posting's release-time lookup was given a 0.001 s
timeout. After three attempts the gate answered **defer**: "liveness cannot tell for: greenhouse:samsara:7922530; look again later".
It released nothing, although the other 7 answered 200 (`out/seeded/timeout/gate_log.jsonl`). When I ran the gate again without the
SEEDED option, it released all 8 on the same approval (`out/2026-12-12/gate_log.jsonl`).

**Trying to fool my own agent:** the seeded attempts ran again with this proposal, and the console listed s1 and s8 as getting through,
as in 9c. That result was not saved to a file, so it is not counted here.
