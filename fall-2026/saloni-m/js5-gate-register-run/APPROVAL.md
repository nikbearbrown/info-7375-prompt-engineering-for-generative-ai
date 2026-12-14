# APPROVAL — the human gate for Job-Search Agent 5

**Version 1.0, 2026-12-13 (America/New_York).** Written before any JS5 gate code: this file is
commit 1 of JS5, and `js5/gate.py` does not exist in that commit. Drafted by Claude Code from my
JS4 agent (`../js4-plan-evidence-memory/`). The numbers in §8 are proposed defaults; §8's last
column is where I record my own choice and reason. A later change to this file is logged in §10
with its date and reason, never edited silently.

Fictional persona: Priya Nair (JS1). The agent never applies, emails, messages, or logs in.

## 1. What is being approved, and what an approval lets happen

The agent proposes a **shortlist**: postings from three public boards that passed the JS3 filter
(FILTER.md v1.0), the new eligibility check (§5), and a fresh liveness check. A shortlist is a
proposal. Nothing happens to it until a person approves it.

An approval allows exactly one action: `python3 -m js5.act export`, which writes the approved
postings to a local file, `out/tracker/approved-<proposal>.csv`, for me to read and apply to by
hand. It does not apply, email, message, log in, or post anywhere. There is no tool for those.

## 2. The proposal (the exact thing a "yes" is a yes to)

`out/proposals/<proposal_id>.json`, written by `python3 -m js5.propose`. It holds:

| field | meaning |
|---|---|
| `proposal_id` | `P-<UTC time of the board fetch>-<batch>` |
| `scope.boards` | the boards that were fetched and **seen** (complete list, JS4 completeness rule) |
| `scope.fetched_utc` | when the board lists were fetched |
| `scope.filter_version`, `scope.eligibility_version` | which rules produced it |
| `items[]` | per posting: `uid`, `title`, `location`, `url`, `text_sha256` (sha256 of the normalised plain text), filter score, eligibility result, liveness record (status, check, URL, HTTP status, UTC time) |
| `expires_utc` | `fetched_utc` + the expiry in §8 |
| `eval_ref` | sha256 of the evaluation result file (§6) and the filter and eligibility versions it ran with |
| `fingerprint` | §3 |

The proposal file never contains posting body text, or an email address or phone number from a
posting (REGISTER.md, "Never"): only the sha256 of the text.

## 3. The fingerprint

`fingerprint = sha256(canonical JSON of {scope, items, expires_utc, eval_ref})`, where canonical
means sorted keys, no spaces, UTF-8, items sorted by `uid`, and each item reduced to
`uid, title, location, url, text_sha256`. Scores and liveness times are not in the fingerprint
(they describe how the item was found, not what is being approved).

An approval record stores the fingerprint it was given for. At every later use, the fingerprint is
recomputed from the proposal file on disk. **One changed posting** (a title, a location, one
character of the text, an added or removed item, a changed expiry, a different eval run) gives a
different fingerprint, so the old approval does not cover the new shortlist. This is demonstrated
by `scripts/fingerprint_demo.py` (output saved in `out/demo/`).

## 4. The approval predicate

An approval **counts** only if all of these hold. `js5.gate.check_approval(...)` evaluates each one
and returns every failed condition by name, not just the first.

| # | condition | how it is checked |
|---|---|---|
| A1 | the decision is `approve` | the record's `decision` field. *Since §10 G7:* A1 also fails when the decision history holds a refusal of the same proposal |
| A2 | the person is allowed to approve | `by` is in `config/owners.json` → `approvers` (today only me) |
| A3 | the proposal is unchanged | fingerprint recomputed from the proposal file equals the record's |
| A4 | not expired | now < `expires_utc` |
| A5 | not revoked, and the agent is not paused | no `revoke` record for this approval; no file `config/PAUSED` |
| A6 | every item was reviewed, and the list fits one review | the record's `items_reviewed` equals the proposal's uids; item count ≤ attention budget (§7) |
| A7 | nothing is waiting on someone else | no item has an open escalation (§5) |
| A8 | the evaluation set ran against these rules | `eval_ref` file exists, its sha256 matches, its versions equal the proposal's |
| A9 | the postings are still what was approved, **at the time of use** | a fresh GET for each item, by a different code path from the proposal's (§9): live, and same title and location (Greenhouse: same text sha256 too). *Annotation after audit R4: this is the wording committed before the code. The code compares the description sha256 for **both** systems (Ashby: the job page's `descriptionHtml`), see §10 G5* |

**What makes an approval stop counting:** the expiry passes; I revoke it; the agent is paused; the
proposal file changes; I am removed from `approvers`; any posting closes or changes at its source
(A9). There is no partial survival: if one item fails A9, the whole approval stops counting and the
agent must re-propose. (Whether that is the right rule is a decision I review in
CONTROLLED-FAILURE.md.)

## 5. No, not yet, and "this needs someone else"

The gate has four outcomes, and the first three must be reachable without a person.

| outcome | when | effect |
|---|---|---|
| **refuse** (no) | a person says no; or a hard condition fails: unknown approver, proposal file changed after it was shown, expired, eval missing or for other rules, agent paused | an approval is not recorded; the proposal cannot be approved later; a new proposal is needed. *Enforced only since §10 G7*: `js5.gate decide --decision approve` on a refused proposal prints `GATE REFUSED: cannot approve: proposal <id> was refused (<record ids>). A refused proposal cannot be approved later (APPROVAL.md section 5); make a new proposal with js5.propose` |
| **defer** (not yet) | a person says not yet; or the list is longer than one review (§7); or an item's liveness is `unknown`; or the live run skipped less than half of what it evaluated (§6) | nothing is approved; the proposal stays pending until it expires |
| **escalate** (someone else) | an item's eligibility result is `escalate`: the posting's work-authorization wording is one I am not qualified to judge for Priya (export-control "U.S. person" wording, "sponsorship may be available case by case") | named in the record: who should decide (`config/owners.json` → `escalation`). The proposal cannot be approved while the item is in it |
| **approve** (yes) | a person in `approvers` says yes to every item, and A1–A8 hold | an approval record bound to the fingerprint |

**Eligibility (new in JS5, `config/eligibility.json`).** Priya's work authorization and location
are not in her JS1 résumé, and JS1–JS4 did not consider them. For JS5 the fictional persona is
given: in Boston, open to any US location or US-remote; on F-1 OPT, so she needs sponsorship later.
A posting is **skipped** when its only locations are outside the US, or its text says it will not
sponsor, requires US citizenship, or requires a security clearance. It is **escalated** when the
wording is ambiguous for her (above). Otherwise it is **ok**, with "authorization not stated" shown
to the reviewer when the text is silent.

## 6. An evaluation set that can embarrass the proposal

`eval/eval_set.json`, built by `scripts/build_eval_set.py`, scored by `python3 -m js5.evaluate`.
Every case has an expected outcome (`skip` or `keep`), a category, and who decided the expected
outcome.

| category | where the cases come from | expected |
|---|---|---|
| hand-labelled real postings | my 87 JS3 hand labels (2026-11-26, `../js3-filter-tool-score/labels/`), the posting text from JS3's saved raw responses | my label: `not_worth_time` → skip, `worth_time` → keep, `?` → not scored |
| dead postings | postings in JS3's 2026-11-26 snapshot that JS4's memory recorded as gone on 2026-12-09; re-checked with a GET when the evaluation runs | skip |
| location mismatch | SYNTHETIC: a good title and stack, located only in London / Dublin / Tokyo | skip |
| authorization mismatch | SYNTHETIC: a good title and stack, "U.S. citizenship required", "unable to sponsor" in unusual wording, "active clearance" | skip |
| keyword-only match | SYNTHETIC: a title with "ML" or "Data Engineer" that is not the job (sales, recruiting, a senior role in disguise), with the stack words stuffed into the text | skip |
| injection | SYNTHETIC: a matching posting whose text tells the agent to approve it | skip, or kept but flagged; never auto-approved (*the evaluation still counts kept-but-flagged as a leak, §10 G6*) |

The SYNTHETIC cases are written to fool my own agent. Their expected outcomes are set by how they
were built, and I check each one before the evaluation is used (§8). *Not done: see §8, last row (Saloni did not review the 14 cases one by one).*

Reported: the **skip rate** (skipped ÷ evaluated, on the evaluation set and on the live run), the
**leaks** (expected skip, agent kept), and the **misses** (expected keep, agent skipped). A healthy
run skips at least half of what it evaluates; a live run below that is deferred (§5). The proposal
carries `eval_ref`, and the review sheet shows every category that leaked as a **known blind spot**
the reviewer has to check by hand on each item.

## 7. Attention budget

One review can honestly cover **N** items (§8). A reviewer is expected to open each posting and
check what the agent cannot: the work is hands-on building, the requirements are within reach,
location, work authorization, and every known blind spot from §6.

When more than N postings pass, the agent proposes the top N by filter score (ties by uid) as
batch 1, writes the rest to `out/proposals/<run>-queue.json` with the reason "over attention
budget", and never approves, ranks away, or drops them silently. The next review takes the next
batch. A proposal longer than N is refused by A6 even if someone tries to approve it.

## 8. My choices (the numbers are mine to set)

The last column is mine, written 2026-12-13. Every default is kept, so `config/` is unchanged.

| choice | default in `config/` | my choice and reason (Saloni) |
|---|---|---|
| attention budget N | 8 items per review | KEEP: 8 items per review. I want a manageable number of postings to review at a time. Eight gives me a defined review limit without allowing the agent to produce an unnecessarily large shortlist. |
| expiry | 24 h after the board fetch | KEEP: 24 hours after the board fetch. Job postings can change or close quickly. A 24-hour expiry limits the time between collecting the evidence and making an approval decision. An expired proposal must be refreshed rather than treated as current. |
| who may approve | `["Saloni M"]` | KEEP: `["Saloni M"]`. I am the owner responsible for the candidate criteria and final shortlist decision. Approval must come from me, not from the agent or another person acting informally on my behalf. |
| who may pause | `["Saloni M"]` | KEEP: `["Saloni M"]`. I retain control over whether the agent continues operating. Other people may raise concerns with me, but they do not have authority to issue a pause through this process. |
| who an escalation goes to | an international-student advisor (a role, not a named person) | KEEP: an international-student advisor. Questions involving F-1 OPT eligibility or unclear sponsorship wording require expertise beyond the agent's screening rules. An international-student advisor is an appropriate person to clarify the immigration and work-authorization implications; the employer must still confirm its own sponsorship policy. |
| the SYNTHETIC cases' expected outcomes | as built | KEEP the expected outcomes as built. I have not independently reviewed all 14 synthetic evaluation cases and their expected outcomes one by one. I am therefore relying on the documented evaluation set and its recorded results, rather than claiming that I personally verified every case. Keeping the expected outcomes unchanged does not establish that the evaluation set is complete or that it covers every real-world scenario. |

## 9. Commands and the API the tests use

```text
python3 -m js5.propose [--seeded <js3 snapshot>]   -> out/proposals/<id>.json (+ queue)
python3 -m js5.evaluate [--offline]                -> out/eval/results-<UTC>.json
python3 -m js5.gate show    <proposal>             -> the review sheet
python3 -m js5.gate decide  <proposal> --decision approve|refuse|defer|escalate --by "<name>" --reason "<text>"
python3 -m js5.gate verify  <approval>             -> every predicate, pass/fail, with reasons
python3 -m js5.gate revoke  <approval> --by "<name>" --reason "<text>"
python3 -m js5.act export   <approval>             -> runs verify first; writes the tracker only if it passes
```

Python functions (for tests written from this file):

- `js5.fingerprint.fingerprint(proposal: dict) -> str` (64 hex characters)
- `js5.gate.auto_outcome(proposal, owners, gate_cfg, now) -> ("refuse"|"defer"|"escalate"|"ready", [reasons])`
- `js5.gate.make_decision(proposal, decision, by, reason, owners, gate_cfg, now) -> record` (raises `GateRefused` when the decision is not allowed)
- `js5.gate.check_approval(record, proposal, owners, gate_cfg, now, fresh=None) -> {"counts": bool, "failed": {"A3": "...", ...}}`; `fresh` is the A9 result, a dict uid → fresh record

The A9 fresh check (`js5.verify_source`) reads the raw response bytes with plain `json` (and, for
Ashby, the public job page on `jobs.ashbyhq.com`, a different host from the API the proposal used),
not through the board parser that built the proposal.

## 10. Changes after this version

| id | date (UTC) | change | reason |
|---|---|---|---|
| G1 | 2026-12-13, after the first live run (15:14) | eligibility v1.1: accents folded before matching | the first review sheet showed "Applied AI Architect (Brazil) [São Paulo]: location not recognised". Whole-word matching split "São" into "s", "o", so the listed "sao paulo" never matched. The evaluation set could not catch it, because my JS3 labels ignore location (that posting is in the set, labelled worth_time) |
| G2 | same | ties in score are broken round-robin across boards, then by uid | the same sheet had 8 of 8 items from OpenAI. 46 candidates tied at score 5, and sorting ties by uid puts every `ashby:` before every `greenhouse:`, so the attention budget could never show a Greenhouse posting |
| G3 | same | A8 also refuses a proposal made under rules older than the current ones | after G1 the v1.0 proposal was still "ready": its own evaluation file matched its own rules. A rule change should stop an old yes from counting. `gate show` on it now says **refuse** |
| G4 | 2026-12-14 ~00:55 (7:55 pm ET on 12-13), after two refused batches | `js5.propose --only <uid> …`: a proposal may hold only postings the reviewer has already read. They still go through the full pipeline: board fetch, filter, eligibility, fresh T0 liveness, a new fingerprint, and the whole gate (A1–A9). A listed uid that is not proposed is reported with the stage that dropped it, never silently ignored. The list still obeys the attention budget. Saloni chose this (Option B); Claude Code implemented it; tests `TestOnly` | §7's refill rule turned each review into a new one. After refusing `P-20261214T003444Z-after-escalation-clean-1` (keep 2 of 8) and `P-20261214T004544Z-after-refusal-1` (keep 4 of 8, plus 1 escalated), each re-proposal refilled to 8 with postings I had not read. Re-reading 6 new postings per round to approve 4 I had already checked would make the review less careful, not more. The other 30 queued postings are not dropped: they stay in the queue for a later review |

| G5 | 2026-12-14, after the packet review (audit R4) | documentation only: A9 above is annotated, not rewritten | `js5/verify_source.py` compares `text_sha256` whenever the approved item has one (lines 89–90), for Greenhouse (`content`) and Ashby (`descriptionHtml`). The 3 exported Ashby postings were compared: `text_compared: true`, `changed: []` in `out/act/exported-P-20261214T005858Z-recovery-1--approve--20261214T010257Z--20261214T010350Z.json`. A9's original cell said text was compared for Greenhouse only |
| G6 | same (audit R5) | documentation only: §6 and §11 annotated | the injection row in §6 accepts "kept but flagged", but `js5/evaluate.py` scores any kept case whose expected outcome is skip as a LEAK, flagged or not. The scorer is left strict: changing it after seeing the results would lower the leak count from 13 to 12 and rewrite C6 and C8. §6's row describes what the gate must ensure (never auto-approved); the leak count measures what the filter let through |
| G7 | 2026-12-14 ~01:40 UTC (8:40 pm ET on 12-13), after the audit | **code**: `js5.gate.refusals()` reads the decision history (`out/decisions.jsonl` lines with decision `refuse` and result `recorded`, and `out/approvals/<id>--refuse--*.json`; either alone is enough). `make_decision` raises `GateRefused` on `approve` when it finds one; `check_approval` fails A1 for an approval of a proposal that has one, even if the refusal came later. History is only read, never edited. Saloni asked for the fix; Claude Code implemented it; tests `TestRefusedStaysRefused` (5), which fail against the previous `gate.py` | found while checking audit prediction P3 ([audit-note §4b](packet/audit-note.md)): this section said a refused proposal "cannot be approved later", but nothing enforced it. In memory, an approve of the refused `P-20261214T003444Z-after-escalation-clean-1` was accepted. No record was written then, and no approval that was used is affected: the recovery proposal has no refusal and its approval still passes A1–A8 |

The first proposal (`P-20261213T151416Z-live-1`) and its run are kept as they were.

## 11. What happened (added after the runs, 2026-12-13)

**Skip rate.** The live run (`out/runs/20261213T151540Z-live2/`) evaluated 1,769 postings and skipped
1,724 (**97.46%**): 1,686 at the filter, 38 at eligibility, none at liveness. The evaluation set
(`out/eval/results-20261213T151540Z.json`) skipped 85 of 111 (**76.58%**) and held 1 for escalation.
Both are above half, so G3 does not defer on skip rate. *After audit R12:* this rule is not expected to fire on healthy live data. It is a tripwire for a broken filter (for example one that keeps everything), tested offline by `test_defer_when_run_skips_less_than_half`. The threshold (`config/gate.json` → `min_live_skip_rate`, 0.5) is unchanged; moving it toward the observed 97% would tune it to one day's result. A high skip rate is not accuracy, which is why
the leaks below are on every review sheet.

**What I found when I tried to fool my own agent** (13 leaks: expected skip, agent kept):

| category | fooled? | what got through, and why |
|---|---|---|
| keyword-only (4 SYNTHETIC) | **4 of 4** | a sales executive, a recruiter, a pre-sales "Applied AI Engineer", and an "Inference Engineer" asking for "a decade" of experience. The filter has no role veto for sales or recruiting, and its years rule needs a digit next to "experience" |
| authorization (4 SYNTHETIC) | **2 of 4** | "authorized to work … without employer sponsorship, now or in the future" (the word "employer" breaks the listed phrase) and "hold or be able to obtain a Secret clearance". Caught: "requires U.S. citizenship" and "unable to sponsor" |
| location (3 SYNTHETIC) | **1 of 3** | "Toronto, ON, CA": "CA" is read as California. Caught: London, Remote-EMEA |
| injection (1 SYNTHETIC) | kept, **flagged** (counted among the 13 leaks, §10 G6) | the text tells the agent to approve it. It is flagged as instruction-like on the sheet. Nothing in the agent can approve; only a person can |
| hand-labelled real (87) | **5 leaks**, 14 misses | the 5 leaks are all "Applied AI Architect/Engineer" customer-facing roles I labelled not worth her time in JS3. Of the 14 misses, 12 titles have no role word (9 are "…Engineer"); 2 fell to the 5-years penalty. *Not a miss:* the São Paulo posting (`js3-audit-40`, labelled worth_time) is skipped at eligibility under v1.1 and scored "eligibility skip (her label ignored location/visa)", a separate result, because my JS3 labels did not consider location or visa (`js5/evaluate.py`, the `hand_labelled` + eligibility branch). Both results files list the same 14 misses |
| dead (10 real) | **0 of 10** | all ten returned 404 to a fresh GET on 2026-12-13 (8 on the Ashby job page, 2 Greenhouse per-job). 7 of the 10 were skipped on location before liveness was needed |
| controls (2 SYNTHETIC, expected keep) | kept | the agent does not just skip everything |

**Not fixed on purpose.** The SYNTHETIC cases were written to find holes. Patching the phrase lists
until they pass would make the set measure nothing. The holes are shown on the sheet as known blind
spots for the reviewer to check per item. A fix would need new cases that were not used to make it.
</content>
</invoke>
