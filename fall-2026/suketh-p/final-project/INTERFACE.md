# Fine Print's interface, for the student's contract tests

Claude Code wrote this page on 2026-12-13, before any of these modules existed and before the student's contract and tests. It lists only the functions those tests are expected to call, with the shapes they take and return. The rules behind each answer (which categories count, what a silent posting leads to, how authorization wording is read, which JS5 gate rules carry over) are the student's, in `CONTRACT.md`. The modules will be written to this page after the student's tests are committed and seen failing.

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
- `category`: one of the categories in `CONTRACT.md` (the default list is `experience`, `education`, `early_career`, `work_authorization`, `sponsorship`, `location`);
- `claim`: one sentence;
- `quote`: the exact text it rests on;
- `source_field`: `"title"`, `"location"` or `"description"`;
- `strength`: `"required"`, `"preferred"`, `"either_or"` or `"not_stated"`;
- `alternatives`: a list of strings, one per path, for `either_or` (otherwise empty);
- `value`: a dict whose keys come from `CONTRACT.md`, for example `{"years_min": 3}` or `{"degree": "MS"}`.

**An abstention** is a dict: `kind` `"abstain"`, `category`, `reason`. For sponsorship the reason is exactly `I cannot tell whether this role offers sponsorship.`

**Alex's background** is the `background` dict the student writes into `persona/alex_morgan.json`. A test may pass its own dict.

## What each call does

**`checks.check_record(record, posting)`** returns `{"ok": bool, "reasons": [...], "flags": [...]}`.
- `ok` is `False` when the quote is not in the named field, character for character after the HTML is turned into text and runs of whitespace are made one space (JS3's quote check, `jobwatch/evidence.py`). One reason then starts with `quote not found`.
- `ok` is `False` when a number in `value` does not appear in the quote. The reason starts with `number not in quote`.
- A quote with "preferred", "nice to have", "bonus" or "plus" recorded as `required` stays `ok` but gets the flag `preferred wording recorded as required`.

**`decide.decide(resolved, background, *, unresolved=(), ended_by="resolved")`** returns `{"outcome": ..., "reasons": [...], "flags": [...]}`.
- `resolved` maps each category to a record that passed `check_record`, or to an abstention.
- `unresolved` lists categories with neither. `ended_by` is how the posting's loop ended: `"resolved"`, `"escalated"`, `"budget-exhausted"`, `"model-error"` or `"refused"`.
- `outcome` is `"worth a look"`, `"ruled out"` or `"needs a person"`. Only this function decides it; nothing Claude writes is an outcome.
- Every abstention appears in `flags`, for example `sponsorship: I cannot tell`.
- What leads to each outcome is `CONTRACT.md`'s. The design's starting point: a `required` record Alex's background does not meet rules Alex out; an `either_or` record is met when any one path is met; a `preferred` record never rules Alex out; an escalation, a budget stop or an unresolved category means a person decides.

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

**`gate.new_proposal(proposal_id, results, *, issued_at)`** returns the proposal as a dict. `results` is a list of `read_posting` outcomes, each with its posting under `"posting"`, at most 8 per proposal.

**`gate.review_page(proposal)`** returns the Markdown page the approver reads and the SHA-256 of that page's bytes. Any change to the proposal changes the page, so it changes the fingerprint.

**`gate.decide(proposal, *, fingerprint, verdicts, acknowledged=(), approver, now, root)`** returns `{"accepted": bool, "shortlisted": [...], "deferred": [...], "refused": [...], "reasons": [...]}`.
- `verdicts` maps `"board key"` to `"approve"`, `"refuse"` or `"defer"`.
- `acknowledged` lists the `"board key"` postings whose silent sponsorship the approver accepts as unknown.
- When `fingerprint` is not the page's SHA-256 as it is now, `accepted` is `False`, nothing is shortlisted, and one reason starts with `fingerprint differs`.
- Only an accepted decision writes `shortlist/shortlist.json` under `root`; a test passes a temporary folder. Every decision is appended to `proposals/decisions.jsonl` under `root`.

## Running the tests

```bash
python3 -B -W error -m unittest tests.test_contract_student
```

Until the modules exist, the run fails with `ModuleNotFoundError` or `ImportError`. That failing run is the record that the tests came first.
