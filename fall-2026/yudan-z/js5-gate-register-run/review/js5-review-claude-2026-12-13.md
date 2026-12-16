# Review of the JS5 documents by a separate Claude session

Run 2026-12-13T21:06:57Z (UTC) with `claude -p --tools "" --output-format json`, Claude Code CLI 2.1.314, model ['claude-opus-5-5'], session `fe9ddfe9-3661-4cc5-8ecb-e8b8c1e42aa2`, cost $0.64. Input: the prompt at the top of `review/js5-review-prompt.txt` followed by REPORT, APPROVAL, REGISTER, FAILURE, EVAL, CLAIMS, packet/*.md and agent/gate.py. The answer below is unedited. Raw JSON: `review/js5-review-raw.json`.

---

# Review of the JS5 gate, register and supervised run

Findings are ordered by severity. Each one quotes the text or code it concerns and says what test would confirm or rule it out.

---

### High

**1. "Only Yudan may approve" rests on a typed name, not on anything the code can verify.** (high)

> `if who.lower() in NOT_APPROVERS or who not in approvers():`
> REPORT: "Claude could not record a decision **[C8]**"

- `--as yudan` is a string anyone can type.
- The `--confirm` value is printed by `show()` and stored in `proposal.json` and `REVIEW-SHEET.md`, so it proves nothing about who typed it.
- Decision records are plain JSON files. `check()` trusts `rec["by"]` and never checks how the file was created.
- A Claude Code session in this repo has shell and file-write access. It can run `decide --as yudan` or write the record file directly.
- C8 therefore only shows that a decision recorded under the name `claude` is refused.
- The same applies to `revoked.json`: any process can delete it or edit approval records. Git history may reveal this afterwards, but nothing prevents it.

**Shows it's real:** from a non-Yudan process, run `decide --as yudan --decision approve --confirm <fp12>` on a copy, or write a record JSON into `runs/approvals/`. Then run `check`. APPROVED would confirm the problem. Also read `test_agent_cannot_approve` to see whether it tests anything beyond the name string.

**2. An approval does not force a fresh liveness check. Without `--recheck`, liveness is taken from the file, and that field is not fingerprinted.** (high)

> `fails = live_rule(liv, it["liveness"]["kind"] == "listing-only")`
> `FP_FIELDS = ("key", "title", "location", "url", "decision", "text_sha256")`

- Without `--recheck`, `check()` uses the stored `liveness`.
- `listed_today` is taken from the item's own label, so any item labelled `listing-only` passes.
- `liveness` is not in the fingerprint. Relabelling a Greenhouse item from `lookup 404` to `listing-only` after approval leaves the fingerprint unchanged, so the edited proposal still checks APPROVED.
- `--recheck` is optional, yet `approved-shortlist.md` is written either way.
- Ashby items can never fail a recheck.
- So the failure FAILURE §1 names (a dead posting reaches an approved shortlist) is still possible through the normal path. The only cases ruled out are the seeded memory path and the case where the approver remembers `--recheck`.

**Shows it's real:** a unit test that approves a proposal, edits one item's `liveness.kind`, and runs `check(recheck=False)`. If the result is APPROVED, the gap is real.

**3. The posting's text hash is never compared with the live posting, so employer edits after approval are not detected.** (high)

> `status, _ = fetcher(url, 30)`
> APPROVAL §3: "the proposal file changes in any fingerprinted field (one title, one URL, one posting's text)"

- The recheck throws away the response body.
- `text_sha256` only detects edits to the proposal file, not changes on the board.
- Example: an employer adds "we do not sponsor" after approval. The approval still holds.
- A reader of §3 would likely assume "one posting's text" means the employer's text.

**Shows it's real:** a fake fetcher that returns 200 with a different body, then `check --recheck` on an approved proposal. If the result is APPROVED, the gap is real.

---

### Medium

**4. What the reviewer reads is not covered by the fingerprint.** (medium)

> APPROVAL §6: "I open the URL, read the claims table, and check the location and the authorisation sentence"

The fields `claims`, `score`, `liveness`, `escalated` and `queue` are all outside `FP_FIELDS`. A claim label or an escalation entry can be changed after approval without invalidating it.

**Shows it's real:** edit one claim label in an approved copy, recompute the fingerprint, and confirm it is unchanged.

**5. The lookup checks a different URL from the one the reviewer opens.** (medium)

> REPORT: "8 returned 200 at their own URL **[C4]**"
> `LOOKUP = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{b}/jobs/{i}", ...}`

- The lookup URL is built from `key`, so it hits the API endpoint.
- The `url` field is the page Mira would open. It is never fetched and never checked against `key`.
- "Their own URL" overstates what was checked.

**Shows it's real:** compare each item's `url` with the endpoint derived from its key. Then check whether any test asserts that the two match.

**6. The "≤ 15 lookup requests per run" limit is enforced per command, not per run.** (medium)

> REGISTER §4: "≤ 12 listing + ≤ 15 lookup requests per run"
> `items, counter = [0]` / `policy, counter, rechecks = Policy(ROOT, hosts), [0], []`

Each invocation resets the counter. Today's run plausibly used at least 20 lookups:

| Command | Lookups |
|---|---|
| propose | 8 |
| from-memory recheck | 8 |
| evalset ("all also 404 today") | ≥ 4 |
| fingerprint demo, if rechecked | possibly more |

**Shows it's real:** sum `lookups_used` and the `rechecks` / `lookup_trace` lengths across every file from 2026-12-13. A total above 15 confirms it.

**7. REPORT presents the controlled failure as if the lookup caught it, but the refusal was guaranteed regardless.** (medium)

> REPORT: "A proposal built from memory, with one dead posting planted in it, was refused, and the planted posting's own URL returned 404 **[C5]**."

- `check()` refuses any `--from-memory` proposal under P4, because its mode is not `"live"`.
- The seeded item also fails the location and filter-v4 rules.
- `propose` force-inserts that item past the filter (`skipped.pop(seed_dead)`).
- FAILURE §4 admits this. REPORT and packet/06 do not.
- The FAILURE §4 table lists only the 404 reason for the seeded item, though `check()` would have recorded three.
- The failure FAILURE §1 actually predicts, a dead posting reaching an *approved* shortlist, was never exercised. The only evidence is a unit test with a faked 404.

**Shows it's real:** re-run `check` on `proposal-from-memory.json` with a fetcher that always returns 200. If it is still REFUSED, the lookup did not decide the outcome. Also read `failing_items` for the seeded key in the gate-check JSON.

**8. The lookup is less independent of the "listed" claim than FAILURE §2 says.** (medium)

> FAILURE §2: "It is independent of what made the claim 'listed'"

- Both come from the same vendor.
- Both probably use the same `http_get` and the same `Policy`.
- Only the status code is stored, and the gate code under audit writes it. No raw response is kept.
- C4 is "recomputed" from `proposal.json`, which the gate wrote itself. That is self-report checked against self-report.
- Item 9 shows that a 200 can come back for a closed posting.

**Shows it's real:** check whether `agent/tools.http_get` also serves the workers. Look for any raw evidence of the lookups (headers, bodies, timestamps) outside the gate's own output.

**9. P1 refuses a new legitimate proposal instead of deferring it, and the demo never tested approve-then-edit.** (medium)

> `if others: verdict = "REFUSED"; reasons.append(f"P1: proposal changed since the last decision...`
> APPROVAL P1: "(or DEFERRED if there is no decision yet)"

- Any undecided proposal in a run that already holds any decision is REFUSED with the message "proposal changed". This includes the rebuild described as the FAILURE §3 recovery path.
- C7 cannot tell "edited after a decision" apart from "a different proposal".
- The demo edited a proposal that had already been *refused*. Nothing in the documents shows a live approve → edit → check sequence.

**Shows it's real:** build a second, untouched proposal in `day3-live-20261213` and run `check`. If it returns REFUSED (P1), the doc and code disagree.

**10. Revocation needs the full 64-character fingerprint, while every other step uses 12.** (medium)

> `if fp in revoked():`
> REGISTER §2: "add its fingerprint to `runs/approvals/revoked.json`"

The author confirms, names records and reports with the 12-character prefix. A revocation using that prefix would silently fail to stop an approval.

**Shows it's real:** put the 12-character prefix in `revoked.json`, then run `check` on an approved proposal. APPROVED confirms it.

**11. The reviewer's own judgement contradicts the escalation policy the reviewer wrote.** (medium)

> EVAL §3: "I also noted, and judged acceptable for this review: ... item 6 has an export-control clause; item 8 requires current authorisation to work full-time in the US. Items 6 and 8 are the kind of case APPROVAL §4 says should be escalated"
> REGISTER §5: "A person should have been asked"

- Mira is on F-1 and needs sponsorship. Item 8 plausibly excludes her outright.
- The human gate passed two items its own policy says must go to someone else.
- It is unclear whether the decision record captures any per-item judgement or escalation.

**Shows it's real:** read the `note` field of the 21:02:34Z record. Check whether anything was escalated to the international student office or a recruiter.

**12. The escalation rule makes it structurally impossible to propose a posting that says it sponsors visas.** (medium)

> `if sp["label"] == "supported": esc.append(f"the only evidence of sponsorship is the posting's own sentence ...`

- The words "only evidence" never act as a condition, because no other evidence source exists.
- Every posting that affirmatively sponsors is escalated.
- Combined with the filter, the proposal can only contain postings whose sponsorship is "cannot tell", for a persona who needs sponsorship. EVAL §1 confirms all 134 were "cannot tell".
- This is a design limit that should be stated, not left implicit.

**Shows it's real:** search for any code path that attaches sponsorship evidence from outside the posting. If there is none, the claim holds.

**13. Review time falls well short of the stated attention budget.** (medium)

> APPROVAL §6: "about 3 minutes each, 30 minutes in total"

The timeline from the documents:

| Time (UTC) | Event |
|---|---|
| 20:48 | proposal built |
| 20:49 | eval set run |
| 20:49:39–20:49:49 | controlled failure triggered |
| 21:02:34 | decision recorded |

That leaves at most about 14 minutes, with other commands running in parallel. The confirm code was printed on the review sheet, so `--confirm` is a copy-paste and shows nothing about review depth.

**Shows it's real:** timestamps of URL opens (browser history), shell history, or when the review sheet was last modified.

**14. The register leaves out the LLM provider as a recipient of data.** (medium)

> REGISTER §1: "Claude Code's own transcripts are in my user profile ... not uploaded anywhere by this project"

- Claude Code sends session content to Anthropic. That includes posting text, run files and the review packet (`review/`).
- The register lists no external processor, no retention period for it, and no basis for sending it.

**Shows it's real:** check whether posting text or REVIEW-SHEET content appeared in Claude prompts, and what the account's data-retention setting is.

**15. Promises to delete data cannot be kept for copies already on GitHub and Canvas.** (medium)

> REGISTER §4: "they could ask me to delete the text; I would delete the run files that hold it"
> REGISTER §1: "until the course ends (2026-12-20), then deleted"

- `worker-*.json` holds posting text and sits in the Canvas zip.
- `runs/state` memory is in git history and on GitHub.
- Deleting a folder removes neither copy.

**Shows it's real:** run `git log --all -- runs/`, check whether the repo is public, and list the Canvas zip contents.

**16. Most of the 90.6% skip rate is filter v4 (JS3 work). The gate's own rules decided at most one posting today.** (medium)

> EVAL §1: "filter v4 rejected 1,291" of 1,292 skipped; "escalated 0"

- The JS5 rules for location, citizenship and escalation changed the outcome for at most one real posting.
- EVAL §2 admits all 12 real eval cases were also rejected by filter v4.
- On real data, the evidence that the gate adds anything beyond the filter is close to zero.
- APPROVAL §7 sets "skips at least half" as a health bar. That bar says nothing about the gate.

**Shows it's real:** in `proposal.json → skipped`, count the keys whose reasons do not include "filter v4 rejected".

---

### Low

**17. C11 states more than a regex search can establish.** (low)

> "No e-mail address appears in today's posting texts **[C11]**"

The search ran over today's parsed text only. It did not look for:

- names or phone numbers
- obfuscated addresses ("name [at] co")
- non-text fields in the raw API responses
- earlier runs, `replay-source`, or memory

**Shows it's real:** run a broader PII scan over every committed file and `runs/*/evidence/`.

**18. The CLAIMS.md graph contradicts its own table.** (low)

- Node `X2["X2: SUPPORTED"]` appears in the graph, but the table marks X2 as REMOVED.
- X1 is called "ORPHAN. No record supports it", yet the graph draws an edge to `proposal.json`.
- This suggests the graph and the table compute status by different paths.

**Shows it's real:** read the rendering code in `agent/claimcheck.py`.

**19. Some "recomputed" claims are text matches on saved logs.** (low)

> CLAIMS: "nothing here is typed by hand except the claimed value"

- C12 ("152 OK") is read from `tests.txt`.
- C7 and C8 come from `fingerprint-demo.txt`.
- That is re-reading a log, not re-running anything. A stale or edited log would still pass.

**Shows it's real:** check whether claimcheck executes anything or only reads files.

**20. Expiry gives different outcomes in different documents.** (low)

APPROVAL §4 says DEFERRED when "the evidence is older than 24 h". P3 and the code give REFUSED when the approval is expired, and DEFERRED with "no decision recorded" otherwise.

**21. P4 checks a different file and a self-reported string.** (low)

- The doc says "on the allow-list", but the code checks `config/workers.json`.
- "fetched in this run" is only `mode == "live"`, a value copied from the worker files.
- There is no check that `fetched_at` is today.

**Shows it's real:** check what `mode` a replay run writes.

**22. AUTH_WORDS is narrow and over-broad at once.** (low)

- It is case-sensitive.
- It misses "Optional Practical Training", "H-1B" and "visa".
- It matches "OPT-in" and "OPT-out".

**Shows it's real:** run the regex against those strings.

**23. Postings with empty text silently drop out of every count.** (low)

> `if not p.get("text") and not from_memory: continue`

Such postings are neither evaluated, skipped nor queued. Today 1,426 listed = 1,426 evaluated, so it did not matter, but nothing would flag it if it did.

**24. The "recovery" proposal was built before the failure was triggered.** (low)

It was built at 20:48, and the trigger ran at 20:49:39. The fingerprints differ trivially (different mode and scope).

**25. The latest record wins, so a refusal is not final.** (low)

A later `approve` overrides the 21:02:34 refusal. Records are sorted by second-resolution timestamps, with ties broken by filename.

**26. Numbers outside REPORT carry no claim ids.** (low)

Examples:
- "requires citizenship or a clearance 199"
- "location ... on most of the rest" (no count at all)
- "334 of 1,566"
- the request caps

The traceability rule covers REPORT only.

---

## What I could not check from documents alone

- **Commit order.** That APPROVAL.md and FAILURE §1–3 were committed before `agent/gate.py`, and the AUDIT-NOTE prediction before the review.
- **Link targets.** That linked files exist and contain the quoted text (linkcheck output is not shown).
- **Live HTTP calls.** That any lookup actually happened and returned the stated codes. Only the gate's self-reported status codes exist.
- **Code not shown.** The contents and pass status of the 152 tests, including `test_agent_cannot_approve`, `test_recheck_catches_posting_that_died_after_approval` and `test_b17_never_tools_refused`. Also `agent/policy.py` (`check_fetch`, `check_write`, GET/https enforcement), `checks.location_check`, filter v4, `agent/evalset.py` (whether it really uses "the same rules"), and `agent/claimcheck.py`.
- **Config contents.** `config/approvers.json`, `gate.json`, `budget.json`, `allowlist.json`, `workers.json`.
- **Raw data.** Whether `runs/*/evidence/` was ever committed in git history, whether the repo is public, and what the Canvas zip contains.
- **The reviewer's judgements.** Whether the judgements on items 1–10 are correct, which needs the posting texts, and whether REVIEW-SHEET listed the same 10 items as `proposal.json`.
- **Who ran the decision.** That the author, and not another process, ran the `decide` command, and how long the review took.
- **Ashby.** That Ashby truly has no usable per-posting endpoint.
- **Earlier work.** The JS4 figures (334 of 1,566; 26 plan-review findings) and the arithmetic of C9 and C10 against raw files.
- **Eval fixtures.** That they match their descriptions, for example that `fx-stuffed` is "commission-only, door-to-door solar sales".
- **Total lookups.** The actual number of lookup requests made on 2026-12-13 across all commands.