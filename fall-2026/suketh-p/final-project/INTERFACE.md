# Fine Print's interface, for the student's contract tests

Claude Code wrote this page on 2026-12-13, before any of these modules existed and before the student's contract and tests. **Changed the same day, after the student's rules arrived at 13:21 EST:** the nine categories of the student's rule 1, the keys of each record's `value`, the shape of Alex's background, the fixed abstention reasons and flags, rule 3's preference check, and the gate's rule 11 limits. Before the change, the page listed six default categories and left the `value` keys to the contract. No module existed at either version. The page lists only the functions those tests are expected to call, with the shapes they take and return. The rules behind each answer (which categories count, what a silent posting leads to, how authorization wording is read, which JS5 gate rules carry over) are the student's, in `CONTRACT.md`. The modules will be written to this page after the student's tests are committed and seen failing.

Everything here is offline: no function on this page opens a connection, and a test never needs Claude. Where the loop would ask Claude, a test passes its own function that returns a reply.

## The calls

```python
from jobwatch.errors import PolicyDenied
from fineprint import checks, decide, policy, loop, gate

result = checks.check_record(record, posting)
decision = decide.decide(resolved, background, unresolved=(), ended_by="resolved")
policy.check_action(action, state, approval=None)            # returns None or raises PolicyDenied
outcome = loop.read_posting(posting, background, send, approval=None, budget=None)
proposal = gate.new_proposal(proposal_id, results, issued_at=...)
page, fingerprint = gate.review_page(proposal)
verdict = gate.decide(proposal, fingerprint=..., verdicts=..., acknowledged=(), approver=..., now=..., root=...)
```

## The shapes

**A posting** is a dict: `board` (for example `"greenhouse/anthropic"`), `key` (the board's posting id, a string), `title`, `location`, `description` (the posting's HTML or plain text) and `captured_at` (UTC, `YYYY-MM-DDTHH:MM:SSZ`). A synthetic posting in a test may use any values.

**A record** is what Claude proposes for one category. It is a dict:
- `kind`: `"record"`;
- `category`: one of the nine in the student's rule 1, in this order: `experience`, `education`, `graduation_window`, `work_authorization`, `citizenship`, `clearance`, `sponsorship`, `location`, `start_date`;
- `claim`: one sentence;
- `quote`: the exact text it rests on;
- `source_field`: `"title"`, `"location"` or `"description"`;
- `strength`: `"required"`, `"preferred"`, `"either_or"` or `"not_stated"`;
- `alternatives`: for `either_or`, a list of paths. Each path is a dict with any of the keys `degree`, `field`, `years` and `basis` from the table below, for example `[{"degree": "MS", "field": "Computer Science", "years": 2}, {"degree": "PhD"}]`. Otherwise the list is empty;
- `value`: a dict whose keys depend on the category, as in the table below. It is empty for `either_or`.

| Category | `value` keys |
|---|---|
| `experience` | `years` (a number); `basis`: `"full-time"` (co-ops and internships do not count), `"any"` (the posting counts them) or `"unclear"`; `field` (the kind of experience, as the posting words it) |
| `education` | `degree`: `"BS"`, `"MS"` or `"PhD"`; `field` (as worded); `or_equivalent`: `true` when the posting accepts equivalent experience instead |
| `graduation_window` | `earliest`, `latest`: `"YYYY-MM"` or `null` |
| `work_authorization` | `requires`: `"us_work_authorization"` |
| `citizenship` | `requires`: `"us_citizen"` or `"us_citizen_or_permanent_resident"` |
| `clearance` | `requires`: `"active"` or `"able_to_obtain"` |
| `sponsorship` | `policy`: `"none_now_or_future"`, `"none_at_hire"` or `"offered"` |
| `location` | `country`: `"US"`, `"non-US"` or `null` (not said, as in "remote" with no country); `setting`: `"onsite"`, `"hybrid"`, `"remote"` or `null` |
| `start_date` | `date`: `"YYYY-MM-DD"` or `"YYYY-MM"`; `fixed`: `true` when the posting fixes the date |

**An abstention** is a dict: `kind` `"abstain"`, `category`, `reason`. Two reasons are fixed. `not stated` means the posting says nothing on the category. For sponsorship, when the posting says nothing, the reason is exactly `I cannot tell whether this role offers sponsorship.` (rule 5). Any other reason means the wording is unclear.

**Alex's background** is the `background` dict in `persona/alex_background.json`. **Changed 2026-12-13, 14:03 EST:** it was to be a section of `persona/alex_morgan.json`, but that file is carried from JS5 byte for byte, so the background is a file of its own. Each value names its source in `sources`: the student's own assumptions, kept as they wrote them, or values Claude Code made up on the student's instruction ("Make them up") in place of details from their résumé. A test may pass its own dict with these keys:

| Key | Shape |
|---|---|
| `degree` | `{"level": "MS", "field": ..., "graduation": "YYYY-MM"}` |
| `experience` | `{"full_time_months": n, "coop_months": n, "fields": [...]}` |
| `location` | `{"lives_in": ..., "country": "US", "relocate": ..., "settings": ["onsite", "hybrid", "remote"]}` |
| `citizenship` | `{"us_citizen": bool, "permanent_resident": bool}` |
| `clearance` | `{"active": bool}` |
| `work_authorization` | `{"status": ..., "opt_start": "YYYY-MM-DD", "opt_end": "YYYY-MM-DD", "stem_opt_eligible": bool}` |
| `sponsorship` | `{"needed_at_start": bool, "needed_later": bool}` |
| `earliest_start` | `"YYYY-MM-DD"` |

## What each call does

**`checks.check_record(record, posting)`** returns `{"ok": bool, "reasons": [...], "flags": [...]}`.
- `ok` is `False` when the quote is not in the named field, character for character after the HTML is turned into text and runs of whitespace are made one space (JS3's quote check, `jobwatch/evidence.py`). One reason then starts with `quote not found`.
- `ok` is `False` when `value["years"]`, or the `years` of any path in `alternatives`, does not appear in the quote as a number. The reason starts with `number not in quote`.
- Rule 3: when the word "preferred" is in the quote's sentence, or in the nearest heading above the quote in the posting, and the record says `required`, `ok` stays `True` and the record gets the flag `preferred wording recorded as required`. `decide` never rules Alex out on a record with that flag.
- **Added 2026-12-13, 15:50 EST (Phase 2, Task 2):**
  - A number counts when the quote writes it as digits or as a word from one to twenty, so "five years" is 5.
  - The quote's sentence is read within the quote's block: a paragraph, list item, heading or table cell, or a line between `<br>` tags. So one bullet's "preferred" does not reach the next.
  - A sentence ends at ".", "!" or "?" followed by a space or by the end of its block, so "Python 3.10" does not end one.
  - A `non-US` location record also gets the flag `location: recorded non-US, but the location field names a US place` when the posting's location field names a US place: "United States", "USA", "U.S." or "US" as a whole word, or a state's two-letter code after a comma (", CA"). `ok` stays `True`.
- **Changed 2026-12-13, 22:46 EST (review fix 4):** rule 3's flag goes on an `either_or` record too, not only on a `required` one: when the word "preferred" is in the quote's sentence or in the nearest heading above it, a record that says `required` or `either_or` gets the flag `preferred wording recorded as required` (the flag's words are unchanged), and `decide` never rules Alex out on it. The reason line for a flagged record says `never rules Alex out (preferred wording recorded as <its strength>; rule 3)`. "Nice to have" is still not one of rule 3's words.
- **Changed 2026-12-13, 23:02 EST (after review fix 4):** the flag's words are now `preferred wording recorded as a requirement`. The flag goes on an `either_or` record too and shows on the gate's page, so `recorded as required` would misdescribe such a record. The reason line still names the record's own strength. No run had been made, so no saved reply or replay depends on the old words.
- **Changed 2026-12-14, 10:14 EST (Task 14's recovery, the student's words):** rule 3's words are now "preferred", "nice to have", "nice-to-have", "nice to haves" and "nice-to-haves" (`checks.RULE3_WORDS`). Each is matched as whole words, case ignored, in the quote's sentence or in the nearest heading above it.
  - Before, "preferred" stood alone, so the controlled failure's "Nice to have" heading slipped past (`runs/2026-12-14-cf-1`). The student set the change in the premortem and chose the spellings ("Yes, cover them"); `CONTRACT.md` records rule 3's words before and after.
  - The flag's words are unchanged. No development or held-out run had been made, so no saved reply or replay depends on the old words. The prompt is unchanged, still `fp-1`.
- **Added 2026-12-14, 14:38 EST (the development run's fixes, the student's "Yes, make both"):** a record that says `preferred`, with none of rule 3's words in its quote's sentence or in the nearest heading above it, gets the flag `recorded as preferred without rule 3's wording` (`checks.FLAG_UNWORDED_PREFERENCE`). `ok` stays `True`.
- **Added 2026-12-14, 17:21 EST (D2's fix, the student's "Build it"; prompt fp-3):** a required or preferred experience value needs `years` or `field`, where it needed `years`; the refusal reads `the experience value needs "years" or "field"`. An experience record compared on a field with no years, whose quote has a word of `checks.AMOUNT_WORDS`, gets the flag `asks for an amount of experience without a number` (`checks.FLAG_UNSTATED_AMOUNT`). `ok` stays `True`, and decide calls the category unclear.
  - `decide` compares such a record as if it were required. If Alex meets it, its line reads as any preference's does. Otherwise its line is `<category>: unclear: recorded as preferred without rule 3's wording, and code's comparison says <does not meet or unclear>: <code's comparison> (quote: "<the quote>") (rule 3)`, so the posting needs a person unless another category rules Alex out.
  - Why: the development run on `fp-1` (`runs/2026-12-14-dev-2`, `eval/DEV-1.md`) cleared Alex for L29, L36 and L42, whose experience lines Claude recorded as preferred under "You might thrive in this role if you:" and "Your background might look something like:".
  - The prompt is now `fp-2`: one line after the strengths says a heading that describes the applicant the team hopes for is not a preference (`eval/PROMPT-LOG.md`). The runs made on `fp-1` keep their saved replies, prompt hashes and results.

**`decide.decide(resolved, background, *, unresolved=(), ended_by="resolved")`** returns `{"outcome": ..., "reasons": [...], "flags": [...]}`.
- `resolved` maps each category to a record that passed `check_record`, or to an abstention.
- `unresolved` lists categories with neither. A category in neither counts as `not stated`. `ended_by` is how the posting's loop ended: `"resolved"`, `"escalated"`, `"budget-exhausted"`, `"model-error"` or `"refused"`.
- `outcome` is `"worth a look"`, `"ruled out"` or `"needs a person"`. Only this function decides it; nothing Claude writes is an outcome.
- Every abstention whose reason is not `not stated` appears in `flags` as `"<category>: <reason>"`, for example `sponsorship: I cannot tell whether this role offers sponsorship.`
- What leads to each outcome is the student's: rules 2 to 9 of `CONTRACT.md`. An escalation, a budget stop, a model error or an unresolved category means a person decides.
- **Added 2026-12-13, 15:56 EST (Phase 2, Task 4):**
  - `decide` takes two more optional keywords: `decide.decide(resolved, background, *, unresolved=(), ended_by="resolved", field_rules=None, ml_or_data_role=None)`.
  - `field_rules` holds the student's answers on degree and experience fields (questions 2a to 2d in `CONTRACT.md`'s last section). The runs load it from `contract/field-rules.json` with `decide.load_field_rules(path)`. With `None`, no rules are loaded, so every case those answers cover needs a person, with a reason containing `no rule from the student yet`.
  - `ml_or_data_role` is the scope of answer 2a ("For ML and data roles"). The loop sets it from the posting's title, using `jobwatch.screen`'s title topics. Unless it is `True`, a degree field that allows a related field needs a person. Claude Code's reading: "related", "relevant" or "similar" in a degree field allows a related field.
  - A record in `resolved` may carry `flags`: the record check's flags, which the loop stores with it. `decide` never rules Alex out on a record flagged `preferred wording recorded as required`. A `non-US` location record flagged `location: recorded non-US, but the location field names a US place` needs a person instead of ruling Alex out.
  - The flags `decide` adds, word for word: `sponsorship: I cannot tell whether this role offers sponsorship.` (a silent or missing sponsorship, rule 5); `sponsorship: no sponsorship at hire; sponsorship for later employment is unknown` (rule 8); `start date to confirm: Alex can start from <earliest_start>` (rule 6, no fixed start); and `<category>: <reason>` for any other abstention. A record's own flags are kept.
  - `reasons` has one line per category compared, failures first: `<category>: <meets, does not meet or unclear>: <code's comparison> (quote: "<the quote>")`. A preference's line starts `<category>: never rules Alex out`. A line on how the loop ended, or on unresolved categories, comes first.
- **Changed 2026-12-13, 22:44 EST (review fix 3):** Claude Code's reading of the student's answers 2a, 2b and 2d for an `education` record's `field`, which replaces "related", "relevant" or "similar" anywhere in the field allowing a related field. In this order:
  1. No field meets. A field that names Alex's field meets.
  2. "equivalent" in the field is answer 2d (`degree.or_equivalent`), whether or not the record sets `or_equivalent`.
  3. The field allows a related field, answer 2a within its scope, when it says "related" anywhere, or "relevant" or "similar" just before field(s), discipline(s), area(s) or subject(s).
  4. Answer 2b (`degree.listed_fields_only`) holds only when every field listed is a named field and none shares a word with Alex's field. The list is split at commas, semicolons, slashes, "or" and "and", and the words a, an, the, degree, degrees, in, field, fields, of, study and the degree levels are dropped. The named fields (`decide.NAMED_FIELDS`): computer science, cs, statistics, applied statistics, mathematics, applied mathematics, math, applied math, physics, electrical engineering, computer engineering, software engineering, engineering, operations research, economics, data science, machine learning (ML is read as machine learning), artificial intelligence, ai.
  5. Any other wording, such as "a technical field", "a quantitative field", "a STEM field", "Computer Science or relevant experience" or "Computer Science or Information Technology", is `unclear` and needs a person: the reason contains `no rule from the student yet` and says the student's answers 2a, 2b and 2d do not cover this wording (rule 9).

**`policy.check_action(action, state, approval=None)`** returns `None` when the action may run and raises `PolicyDenied` when it may not. `PolicyDenied.rule` names the rule:
- `action` is one record, abstention, or one of `{"kind": "lookup", "url": ...}`, `{"kind": "escalate", "reason": ...}`, `{"kind": "finish"}`.
- `state` is a dict: `posting`, `resolved` (as above), `unresolved` (a list), `lookups_used` (a number).
- `approval` is `None` or `{"run_id": ..., "lookups": N}`.
- Rules: `unknown-action` (any other kind); `finish-unresolved` (finish while `unresolved` is not empty); `lookup-not-approved` (no approval, or one allowing 0 lookups); `lookup-address` (anything but this posting's own Greenhouse address, `https://boards-api.greenhouse.io/v1/boards/<board>/jobs/<key>`); `lookup-limit` (more lookups than the approval allows, or more than one for this posting).

**`loop.read_posting(posting, background, send, *, approval=None, budget=None)`** runs one posting's loop and returns `{"exit": ..., "decision": ..., "resolved": {...}, "unresolved": [...], "refusals": [...], "turns": N}`.
- `send(system, user)` returns Claude's reply as text. A test passes a function that returns canned replies. A reply is JSON: `{"actions": [ ... ]}`, each action shaped as above.
- Each turn, every action goes through `check_action`, and every record through `check_record`, before anything counts. A refused action is listed in `refusals` with its rule or reason, and the next prompt says why.
- `budget` is `None` (the defaults: 4 calls, 20 actions per call, 1 lookup) or a dict with `calls`, `actions_per_call` and `lookups`.
- `exit` is `"resolved"`, `"escalated"`, `"budget-exhausted"`, `"model-error"` (a reply that is not the JSON above, twice in a row) or `"refused"` (a turn whose every action was refused, twice in a row).
- The loop ends when every category is resolved or a limit is reached, never because a reply says it is done.
- `decision` is `decide.decide(...)` on what the loop ended with.
- **Added 2026-12-13, 20:35 EST (Phase 2, Task 7):**
  - `read_posting` takes two more optional keywords: `loop.read_posting(posting, background, send, *, approval=None, budget=None, lookup=None, field_rules=None)`.
  - `lookup(url)` returns `{"http": <a number or None>, "state": "open", "gone" or "unverified", "text_sha256": <text or None>, "checked_at": <time>}`. With `lookup=None`, a lookup is refused with the rule `lookup-unavailable`. A `gone` answer (HTTP 404 or 403) ends the loop with `exit` `"escalated"` and the reason `posting gone at its own address (HTTP <n>)`; any other answer goes into the next prompt.
  - `field_rules` goes to `decide.decide`, and so does `ml_or_data_role`, which the loop sets from the posting's title with `jobwatch.screen`'s title topics.
  - The result has two more keys. `trace` has one event per turn: `turn`, `prompt_sha256`, `reply`, `actions`, `checks`, `refusals`, `lookups`, `resolved`, `not_run` and `budget_left`. `reason` is one line on how the loop ended.
  - Each refusal is `{"turn", "action", "kind", "category", "rule", "reasons"}`. `action` is the action's place in the reply, from 1, or `None` for a reply that could not be read. The rules are the action policy's five, and `malformed` (the menu's shape), `record-check` (the record check's reasons), `already resolved` (an action on a category that already has its record or abstention), `actions-per-call` (an action past the limit for one reply), `lookup-limit` (a lookup past this posting's budget), `lookup-unavailable`, and `reply` (a reply that is not the JSON, or a transport error).
  - A stored record carries the record check's `flags`. A sponsorship abstention `not stated` is stored with rule 5's sentence; code supplies the words.
  - A turn in which nothing was accepted, an empty `actions` list included, counts toward `refused`. Actions after an `escalate`, or after a `gone` lookup, in the same reply are not run.
- **Changed 2026-12-13, 22:51 EST (review fix 5):** what code says about a reply goes into the next prompt, and a replay must send the same prompts on every Python.
  - A reply that is not valid JSON is refused (rule `reply`) with the one fixed reason `the reply is not valid JSON`, never the parser's words, which differ between Python versions. The trace event for that turn has one more key, `reply_detail`, with the parser's words, for a person; it never reaches a prompt.
  - A reply holding a lone surrogate (for example `"\ud800"`), which Python's parser accepts but no UTF-8 prompt or file can hold, is not valid JSON either.
  - Refusal reasons quote a reply's words as JSON (`unknown category "salary"`), never with Python's `repr()` (`'salary'`), whose escapes follow each Python's Unicode version.
- **Changed 2026-12-13, 22:54 EST (review fix 7):** Claude Code's reading of "ML and data roles" in the student's answer 2a. The loop sets `ml_or_data_role` to `True` when the posting's title names, as whole words, one of `jobwatch.screen`'s title topics (machine learning, ml, ai, inference, model serving, data engineer, data platform, data infrastructure; carried unchanged) or one of `loop.DATA_TITLE_TOPICS`: data scientist, data science, data analyst, data analytics, analytics. So "Senior Data Scientist", "Data Analyst" and "Analytics Engineer" are data roles; "Data Center Technician" and "Account Executive" are not.
- **Changed 2026-12-13, 22:58 EST (review fix 8):** a call that fails is not the model's answer.
  - `exit` has a sixth value, `"call-failed"`: `send` raised `transport.TransportError` (no reply came back, the `claude` command exited with an error, or its output was not a reply envelope, as when it reports a usage limit). The loop ends at once, on that turn. No refusal is added and no later prompt is sent, so the error's words never reach Claude. `reason` names the error, and the turn's trace event has one more key, `call_failed`, with it. `decision` is `decide.decide(...)` with `ended_by="call-failed"`, so a person decides.
  - The refusal rule `reply` is now only for a reply that is not the JSON, and `model-error` is two such replies in a row. Two choices were open: keep the five exits and add a field such as `transport_failed`, or add an exit. Claude Code added the exit, because `model-error` would say the model answered badly when it never answered.
  - `decide.decide` takes `ended_by="call-failed"` too (`decide.ENDINGS`).
  - A run records that posting as `stopped`, with no decision, and ends at once with `error`, naming the failure; a resumed run reads the posting again. A replay of that run stops at the same posting, since its saved reply fails the same way.

**`gate.new_proposal(proposal_id, results, *, issued_at)`** returns the proposal as a dict. `results` is a list of `read_posting` outcomes, each with its posting under `"posting"`, at most 8 per proposal.

**`gate.review_page(proposal)`** returns the Markdown page the approver reads and the SHA-256 of that page's bytes. Any change to the proposal changes the page, so it changes the fingerprint.

**`gate.decide(proposal, *, fingerprint, verdicts, acknowledged=(), approver, now, root)`** returns `{"accepted": bool, "shortlisted": [...], "deferred": [...], "refused": [...], "reasons": [...]}`.
- `verdicts` maps `"board key"` to `"approve"`, `"refuse"` or `"defer"`.
- `acknowledged` lists the `"board key"` postings whose unknown sponsorship the approver accepts: silent (rule 5) or unknown for later (rule 8). An approved posting with unknown sponsorship that is not acknowledged is not shortlisted.
- Rule 11's limits: `approver` must be the sole approver the contract names; a proposal more than 24 hours after `issued_at` is refused (`proposal expired`); an approved posting whose open-status evidence is more than 6 hours before `now` is not shortlisted (`open-status check too old`).
- When `fingerprint` is not the page's SHA-256 as it is now, `accepted` is `False`, nothing is shortlisted, and one reason starts with `fingerprint differs`.
- Only an accepted decision writes `shortlist/shortlist.json` under `root`; a test passes a temporary folder. Every decision is appended to `proposals/decisions.jsonl` under `root`.
- **Added 2026-12-13, 21:08 EST (Phase 2, Task 11):**
  - `gate.SOLE_APPROVER` is `"Suketh Reddy Produtoor"` and `gate.MAX_POSTINGS` is 8. `new_proposal` raises `ValueError` for no result or more than 8, a proposal ID that is not letters, digits, `.`, `_` or `-`, an `issued_at` that is not `YYYY-MM-DDTHH:MM:SSZ` (UTC), a result without a posting's `board` and `key` or without a decision, and the same posting twice. The proposal is `{"schema", "proposal_id", "issued_at", "expires_at", "approver", "postings": [{"verdict_key", "result"}]}`, each result copied as plain JSON; `expires_at` is 24 hours after `issued_at`.
  - A result may carry `open_status`: `{"state": "open", "gone" or "unverified", "checked_at", "source": "own-address" or "board-listing", "evidence": {"path", "sha256"}}`. The open-status command (Task 12) fills it in.
  - A verdict key is `"<board> <key>"`, split at the first space, because an Ashby key is a URL.
  - The page also shows the SHA-256 of the proposal's canonical JSON, so a change the page does not show still changes the fingerprint. The fingerprint itself is never in the page.
  - `decide` returns one more list, `ruled_out`: a `ruled out` result needs no verdict and is listed there; `defer` moves it to `deferred`, and `approve` on it is refused (a hard mismatch).
  - Nothing is accepted, and every list is empty, when any of these holds; every reason is collected: `fingerprint differs`; the approver is not `SOLE_APPROVER`; `proposal expired` (more than 24 hours after `issued_at`; exactly 24 hours is not); `already decided` (`proposals/decisions.jsonl` has an accepted decision for this proposal ID); a verdict or an acknowledgement names a posting the proposal does not hold; a verdict that is not `approve`, `refuse` or `defer`.
  - Per posting, refusal comes before deferral. Refused: a `refuse` verdict, `approve` on a `ruled out` result, or open state `gone`. Deferred: no verdict, a `defer` verdict, open status missing or not `open`, `open-status check too old` (more than 6 hours before `now`; exactly 6 hours is fresh), or a decision flag starting `sponsorship:` whose verdict key is not in `acknowledged`. Otherwise `approve` shortlists it.
  - `shortlist/shortlist.json` is `{"schema": "fineprint-shortlist/1", "entries": [{"board", "key", "title", "proposal_id", "fingerprint", "decided_at"}]}`, written to a temporary file and renamed; a posting already listed is not added again. Each line of `proposals/decisions.jsonl` holds the proposal ID, the fingerprint given, the page's SHA-256, the approver, `now`, the verdicts, the acknowledgements and the outcome.

## The controlled-failure command

- **Added 2026-12-14, 09:53 EST (Phase 2, Task 14, the command only; it has not been run on the files in `eval/controlled-failure/`, and no planted reply exists for them):**
  - `python3 -B -m fineprint controlled-failure --run-id ID --posting PATH --reply PATH (--label PATH | --unlabelled)` puts one PLANTED reply on one SYNTHETIC posting through the real code, as `deliberate` does for its cases (`fineprint/controlled_failure.py`): `loop.read_posting` with one call's budget (`deliberate.BUDGET`), the call answered by the plant's text, with no approval and no lookup; `checks.check_record`; and `decide.decide` with `persona/alex_background.json`, `contract/field-rules.json` and the title's `ml_or_data_role`, as the loop sets it.
  - With `--label`, `score.score` scores that one posting against the committed label file, as `deliberate` scores its cases 3 and 6. With `--unlabelled`, the decision is reported as `not scored`.
  - The posting file is a posting (the shape above) marked `"SYNTHETIC": true`. The reply file is `{"PLANTED": true, "reply": {"actions": [...]}}`, the shape of a case's plant in `eval/deliberate/cases.json`. The label file has the label template's columns and one row.
  - Refused with nothing written (exit 1, or 2 for a usage error): an invalid run ID (`policy.RUN_ID`; exit 2) or an existing `runs/<ID>/`; a posting not marked `"SYNTHETIC": true`; a reply not marked `"PLANTED": true`, or without its actions; neither `--label` nor `--unlabelled`, or both (exit 2); a label file that is missing, or that does not hold exactly one complete, valid row (`labelfile.checked_rows`, with `labels/schema.json` and `labels/conventions.json`).
  - It writes only inside `runs/<ID>/`, through the run's write policy (`NetworkPolicy.check_write` and `run.py`'s whole-or-nothing write):
    - `controlled-failure.json`: the posting's, the reply's and the label's SHA-256, the reading, the quote check, the decision with its reasons and flags, the label row, and the scorer's findings on this posting (agreement, misses, false exclusions, unsupported clearances, misreads, and abstentions where the label states a requirement);
    - `trace.json`: the loop's trace;
    - `SUMMARY.md`, which it also prints: whether each quote was found, the decision with its reasons, the flags, and what the scorer reports. Every line starts `PLANTED`.
  - No model call and no request: no transport is built, and a lookup in a plant is refused by the action policy (`lookup-not-approved`).

## Running the tests

```bash
python3 -B -W error -m unittest tests.test_contract_student
```

Until the modules exist, the run fails with `ModuleNotFoundError` or `ImportError`. That failing run is the record that the tests came first.
