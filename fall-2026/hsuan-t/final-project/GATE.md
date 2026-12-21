# GATE — the final project's contract

Written 2026-12-20, together with its tests (`tests/test_contract_*.py`), **before** any code of
the new steps (PLAN R36). In git history, the commit that adds this file and those tests comes
before every implementation commit of F4–F7. Drafted by Claude from Isaac's decisions D6–D12,
D18, D19 (task log `final-project-film/DECISIONS.md`); the rules in §4 are Isaac's
([labels/LABELING_RULE.md](labels/LABELING_RULE.md)).

If code and this file disagree, the code is wrong. A change here needs a written decision by
Isaac first.

## 1. What one run does

```
observe   fetch the watched boards (data/boards.json)            -> postings
          compare with state/seen.json                           -> new postings only
decide    prefilter by board fields only (code): steps 1-2 (title words, location)
          Claude extracts requirements with quotes (model)       -> extraction JSON
          quote check (code): every quote is in the posting text -> ok / needs Isaac
          D9 rules (code): steps 1-6                             -> apply / skip + reason
act       write the morning list (cards) for Isaac               -> runs/<stamp>/
record    trace, state/seen.json, the pending fingerprint
stop      code decides the exit (§3); never the model
gate      Isaac approves / refuses / defers the exact cards (§5)
```

Claude reads; code decides (D10, D11). Claude never labels a posting apply or skip.

## 2. Inputs and outputs of each new step

| Step | Module (to write) | Input | Output |
|---|---|---|---|
| Prefilter | `agent/decide.py` `prefilter(posting, profile)` | board title and location | `None` (go on) or a `Verdict` with `label="skip"`, step 1 or 2 |
| Extract | `agent/extract.py` `extract(posting, ask)` | posting text, one Claude call | a dict in the §2.1 shape, or an error |
| Quote check | `agent/quote_check.py` `bad_quotes(extraction, posting_text)` | extraction, posting text | list of quotes not found (empty = ok) |
| Decide | `agent/decide.py` `decide(posting, extraction, profile, resume_skills, aliases)` | the above | `Verdict(label, step, missing, reason)`; runs the quote check first, and any bad quote gives `label="needs_isaac"` (§6) |
| Morning list | `agent/morning_list.py` `make_cards(...)`, `shown(cards)` | verdicts | cards (§5), the shown slice, the leftover |
| Gate | `agent/gate.py` `fingerprint(cards)`, `check(approval, cards, now)`, `record(cards, ask_person, now)` | cards, Isaac's answer | `GateResult(outcome, reason)` |
| Loop | `agent/run.py` `run_once(paths, fetch, ask, limits, now)`; `agent/run.py` `LIMITS` | boards, budgets; tests pass fake `fetch(url) -> bytes` and `ask(system, user) -> Reply` | `RunResult(exit, reason, queued)` and the run folder |

### 2.1 Extraction (what Claude returns, JSON)

```json
{
  "role_kind": {"value": "engineering" | "not_engineering", "quote": "..."},
  "required_skills": [{"skill": "Go", "alternatives": ["Swift", "Objective-C"], "quote": "..."}],
  "required_concepts": [{"concept": "distributed systems", "quote": "..."}],
  "preferred_skills": [{"skill": "AWS", "quote": "..."}],
  "years_required": {"years": 4, "quote": "..."} | null,
  "years_cap": {"years": 1.5, "quote": "..."} | null,
  "no_sponsorship": {"value": true, "quote": "..."} | null,
  "salary_max": {"amount": 285000, "quote": "..."} | null
}
```

- Every `quote` is copied from the posting text. `null` means the JD does not say it.
- `years` is the first number of a range ("3-5 years" -> 3), as in the labeling rule.
- `no_sponsorship` is true for any wording that refuses sponsorship, and for a required security
  clearance ([C1], kept by Isaac in D19).
- `required_concepts` uses only the names in `data/concept_evidence.json` (D25; a closed list,
  drafted by Claude, reviewed by Isaac). An unknown name is an extraction error.
- An answer that is not this shape is an extraction error, never a verdict.
- OpenAI's pay is in the board's compensation field, not the text: the Ashby adapter must ask for
  it (`?includeCompensation=true`) and put it in front of the posting text, so the quote can be
  checked against the same text (F4).

## 3. Loop: exits, budget, stop condition

**Exits** (first match wins, as JS2): `paused` (`state/PAUSE` exists; checked before anything
else, nothing is read or written; D29) · `error` (a shared failure: inputs unreadable, policy
refusal, a failure halfway through the run; audit F3) · `error` (Claude calls were made and none
succeeded; audit F4) · `budget-exhausted` (a budget stopped scheduled work) · `error` (no board
ended ok) · `incomplete` (some boards not ok, or some Claude calls failed) · `finished` (every
board ok and every new posting decided).

**A failed Claude call** (logged out, rate limited, timed out) decides nothing: the posting goes
back to `state/queue.json` for the next run. After two failures in a row the run stops calling
Claude and queues the rest (audit F4). A reply that arrives but cannot be used is different: that
posting goes to Isaac as `needs Isaac` (§6).

**Budget per run** (constants in code; only Isaac changes them, with a written decision):

| Budget | Limit | Why |
|---|---|---|
| Boards | 3 | the watched list (data/boards.json) |
| Board requests | 10 | 3 lists, with room to spare; a board gets one retry on a timeout, a dropped connection, 429 or 5xx, never on another 4xx, and only if a request is left (audit F12, Isaac 2026-12-20) |
| Board phase | 120 s | as JS2 |
| Claude calls | 40 | one per new posting that passed the prefilter; at most 40 a day |
| Claude time | 600 s in total | 40 calls; each call gets at most the Claude time left (and never more than 300 s), so the last call cannot run past the total (audit F5) |

When the Claude-call budget runs out, the postings not yet sent stay in a queue in
`state/queue.json` and go first in the next run. The run ends `budget-exhausted`, never
`finished`, and the list says how many are waiting.

**Stop condition:** the code stops when the queue is empty, a budget is used up, or an error
stops the run. A model answer never ends the run, and "the model said done" is not an exit.

## 4. Decide rules (D9, D19) — code, in this order

The first step that fails gives `skip` with that step and a one-line reason. All pass -> `apply`.

1. **Title.** `role_kind` is `engineering`, and the title has no word from the profile's
   `exclude_title_words` (senior, staff, principal, lead, manager, director, head, quant, sales,
   intern, frontend, contract; D19), and the title names one of the profile's `target_roles`
   (D22, strict: a role the user did not write is cut). target_roles is filled from catalog groups
   by `agent/roles.py` and reviewed by the user (D23). Before comparing, code normalizes the title
   and every phrase (`agent/titles.py`: lowercase, split at non-letters, short forms from
   `data/title_abbreviations.json`, e.g. "Sr." -> senior, "Back-End" -> back end); word order is
   free. No Claude call is used for this. The prefilter checks the
   title before Claude, so no Claude call is spent on it.
2. **Location.** Pass when the board location is empty, is "Remote" with no country, or names a
   US place anywhere (one of several locations is enough). Otherwise skip. Checked on the board
   fields, before Claude.
3. **Sponsorship.** `no_sponsorship.value` true -> skip.
4. **Salary.** `salary_max.amount` below the profile's `min_salary` (75,000) -> skip. No salary ->
   pass.
5. **Years.** `years_required.years` more than 2 + 2 = 4 (for example 4.5 or 5+) -> skip; several numbers -> the
   largest. `years_cap.years` below 2 (a ceiling such as "no more than 18 months" = 1.5, "0-1
   years" = 1) -> skip (D21, JS3 FILTER v2 A). No years written -> pass. The title is never turned
   into years (D19).
6. **Skills.** Count `required_skills` items where neither the skill nor any of its
   `alternatives` is on the résumé (`skills[].keywords[]`, with `data/skill_aliases.json`, case
   ignored). D25: also count `required_concepts` with none of their tools on the résumé
   (`data/concept_evidence.json`; a concept is met by ANY of its tools). Tools and concepts count
   together: 3 or more missing -> skip, and the reason names them ("concept: machine learning").
   D26: a concept is not counted when a required tool is in its own tool list (no double count).
   `preferred_skills` and preferred concepts are never counted.

## 5. The human gate (R26)

**Cards.** One card per posting on the list: board, posting id, title, location, URL, label
(`apply`, or `needs Isaac` with why), the reason, the quotes, and the SHA-256 of the posting text.

**Attention budget.** Isaac reviews at most 20 cards in one list. Cards that waited from an
earlier list come first, in the order they waited, then today's cards (audit F6). The rest wait
for the next list, and the list says how many wait. A card stays in `state/waiting.json` until
Isaac approves or refuses that card at the gate; a list nobody opened comes back on the next list
(audit F2). A waiting card is dropped when its posting is decided again or its board no longer
lists it; the summary counts those.

**Fingerprint.** SHA-256 over the shown cards: each card as JSON with sorted keys and no extra
spaces, cards sorted by (board, posting id), one per line, UTF-8. A change to any field of any
card, one card more or one fewer, gives a different fingerprint. Card order does not.

**Who.** Only Isaac clears the gate. The answer is typed by a person in the terminal
(`python -m agent gate <run folder>`), which shows the cards and the fingerprint first. No code
path writes an approval by itself; with nobody to ask, every card is deferred.

**Per card** (Isaac, 2026-12-20; until then one answer covered the whole list, which could not say
"card 3 yes, card 5 no"). The gate asks two questions by card number, as numbered in the list:
"Approve which cards? (1,3,7, or all; empty = none)" and "Refuse which cards? (empty = none)".
Every card not named is deferred. An answer that cannot be read (not a number, out of range, or a
card already approved named again in the refuse answer) is asked once more; still unclear, it
counts as none. Numbers are typed at a terminal, not ticked in a file, because a file can be
written by any process and would get around "a person at the terminal".

**Card hash.** Each answered card is saved with its own SHA-256 (the fingerprint of that one
card). The approval also keeps the whole-list fingerprint, so the record shows which list was shown.

**Outcomes** of `check(approval, cards, now)`, first per card, then one word for the exit code:

| Per card | When |
|---|---|
| `escalate` (nothing moves) | the cards or the approval cannot be read (missing field, bad JSON): stop and ask Isaac |
| `defer` | no approval yet; nobody was at the terminal; Isaac named the card in neither answer; the card changed after the answer (its hash differs); the card was added after the answer; or the whole answer fails a rule below |
| `refuse` | Isaac named the card in the refuse answer and it is unchanged |
| `approve` | Isaac named the card in the approve answer, it is unchanged, `cleared_by` is Isaac, and the answer is 0-24 hours old |

The whole answer approves nothing (outcome `refuse`, every card deferred) when `cleared_by` is not
Isaac, the time is in the future, or it is older than 24 hours. Otherwise the outcome word is
`approve` if at least one card is approved, else `refuse` if at least one is refused, else `defer`
(exit codes 0 / 1 / 2 as before; `escalate` 3).

Why 24 hours: the list is daily; postings close and change, so an older yes says nothing about
today's boards. Why refuse a future time: JS5's reviewer found an approval dated in the future
never expired (R1 there).

**What each decision does:** approved cards are written to `runs/<stamp>/approved.md` and marked
`approved` in `state/seen.json`; refused cards are marked `refused`; both leave the waiting list.
Deferred cards stay in `state/waiting.json` and come back on the next list. Isaac applies by
hand. Nothing is sent.

## 6. Quote check (D11)

Every quote in the extraction must appear word for word in the posting text. Before comparing,
both sides have HTML removed, entities decoded, curly quotes made straight, and runs of spaces
and line breaks made one space. Nothing else is forgiven: one changed word is a failure.

A posting with any failed quote, or a required skill with an empty quote, is **never** decided
by the rules: it goes on the list as `needs Isaac`, with the failed quotes shown. It is not kept
silently and not cut silently. An extraction error goes the same way.

## 7. Permission policy (code, `agent/common/policy.py`)

- **Network:** HTTPS only, to `boards-api.greenhouse.io` and `api.ashbyhq.com`, and
  `api.anthropic.com` only when Claude runs through the API. Every redirect is checked again.
  When Claude runs through the `claude -p` command line (the default), that program connects by
  itself, outside this allow-list; the command runs with all tools off (`--tools ""`).
- **Files:** reads `data/`, `personas/`, `state/`, `runs/`; writes `runs/`, `state/`,
  `evidence/raw/`. An existing run record is not overwritten without a yes.
- **Actions:** `Policy.check_action(name)` allows only `fetch_board`, `call_claude`,
  `write_list`, `write_state`, `record_gate`. It refuses everything else, and always refuses
  `apply`, `email`, `message`, `login` and `submit_form`, with or without an approval.

## 8. Never

The agent never applies, emails, messages anyone, logs in, fills a form, or fetches a host that
is not on the allow-list. It never stores another person's data: postings are public company
data; recruiters named in them are never contacted. The real résumé never enters this folder;
the fictional persona Aarav Patel stands in.

## 9. Tests that encode this file

| Test file | Covers |
|---|---|
| `tests/test_reused_modules.py` | copied JS1-JS5 modules: allow-list, redirects, adapters on saved real samples, budget counters (pass now) |
| `tests/test_contract_decide.py` | §4 on SEEDED extractions, incl. cases built to fool it |
| `tests/test_contract_quote_check.py` | §6 |
| `tests/test_contract_gate.py` | §5 |
| `tests/test_contract_policy_loop.py` | §3 exits and budget, §7 actions |

Tests of new behaviour are marked `xfail` with "not implemented yet, F4-F7" until the code exists;
`xfail_strict` makes each one fail loudly once the code passes it, so the mark must be removed.
