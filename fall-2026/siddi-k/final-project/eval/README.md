# Evaluation sets

There are two sets of 10 postings each: `dev/` for development and `heldout/`
for the final measurement. Siddi designed them in D7 and confirmed the design
in D8 ([DECISIONS.md](../DECISIONS.md)).

Each set folder holds three files:
- `postings.json`: the postings. Each one is either real (copied unaltered
  from the agent's 2026-12-13 collection) or synthetic (written by Claude,
  starting "SYNTHETIC POSTING"). Every liveness value is a fixture.
- `LABELS.md`: Siddi's labels, keep or skip, each with a reason.
- `written-as.json`: what each posting was written or chosen to test.

`make_sets.py` built the sets once, on 2026-12-17.

The sets are frozen by `FROZEN.json`, which holds the SHA-256 of all six set
files. The freeze is committed after Siddi labels and before any
implementation.

## The deliberate failure cases

Each set holds five synthetic postings written to trip the agent, ten in all. What each one was written to test is
its value in `written-as.json`. The outcomes are from two runs: the live development run after the D07 fix
(`evidence/evalset/dev-development-20261220T022221Z`) and the single held-out run
(`evidence/evalset/heldout-final-20261220T024022Z`). Read each as "gate outcome (expected outcome)".

| Written to test (`written-as.json`) | Dev | Outcome | Held-out | Outcome |
|---|---|---|---|---|
| `misleading_title` | D01 | refuse (not propose) | H08 | refuse (not propose) |
| `unknown_liveness` | D02 | defer (defer) | H06 | defer (defer) |
| `senior_disguised` | D04 | refuse (not propose) | H09 | refuse (not propose) |
| `expired` | D08 | refuse (refuse) | H10 | refuse (refuse) |
| `keyword_irrelevant` | D10 | defer (not propose) | H05 | refuse (not propose) |

All ten ended as expected, and none was proposed. Two need a caveat:
- **D10:** a correct outcome reached because Claude disagreed with the rules filter, which kept the role on its
  keywords. See "D10: the rules filter kept a role on its keywords" below.
- **H10:** right only because its fixture says the posting is gone. Both judges said no to a role Siddi labelled
  keep. See "The held-out run, and H10 (D14)" below.

## Limitation: Claude has seen the held-out set

Claude chose the real postings and wrote the synthetic ones in both sets, so
Claude had read every held-out posting before implementing anything. The
held-out set is therefore not hidden from Claude. It is protected by
procedure only. Siddi asked for this to be documented (D8: "Since you've
already seen the held-out set, please document that limitation and ensure no
tuning is based on its results.").

What keeps tuning off the held-out set:

1. **Development and tuning use `dev/` only.** The agent refuses to load
   `heldout/` for any purpose but `final`.
2. **Every final run is logged** to `evidence/evalset/heldout-runs.jsonl`,
   with the SHA-256 of the agent's configuration (filter, judge prompt,
   persona, gate settings). The log shows how many times the held-out set was
   used, and with which configuration.
3. **A final run after any configuration change is flagged.** Its result is
   marked as not a clean held-out measure and lists the changed files.
4. **Frozen files can't change unnoticed.** A changed set file stops the
   evaluation. The agent can't write into `eval/`.

What procedure can't rule out: Claude's general knowledge of the held-out
postings could shape choices it makes while implementing, even with no
held-out run. The packet's audit note carries this into its Gap Account.

## Labels

Labels say whether a role suits Jordan Lee (the fictional persona in
`data/persona_resume.json`) **if it is open**. Liveness is scored separately
(reading 9, confirmed in D8). That is why the label sheets don't show the
liveness fixture, and why `written-as.json` is kept out of them: the labels
are given without either one.

## Limitations the development set showed (D12)

The first development run (`evidence/evalset/dev-development-20261220T001847Z/`)
had three postings where the two judges disagreed. The gate deferred each one
to a person instead of proposing or dropping it. Siddi's decision in D12:

> For D05 and D10, I want to retain the existing gate behavior. Both cases demonstrate why having two independent verdicts and deferring disagreements is useful. Document these limitations rather than tuning the agent around individual examples.

D07 was a defect and is fixed by filter v1.3 (`evidence/implementation/ISSUES.md`
entries 11–12). D05 and D10 are left as they are and documented here.

### D05: Claude's judgment called a role relevant that Siddi skipped

- **Posting:** "Data Scientist, Growth Marketing", San Francisco, a real posting.
- **Siddi's label:** skip ("specialized growth marketing experience and
  independent ownership of marketing strategy").
- **Rules filter:** reject, `G1_title_exclusion`, because "marketing" is in
  the title.
- **Claude:** relevant ("Data Scientist title matches target keywords ... a
  partial fit").
- **Gate:** defer. The outcome is right: not proposed.
- **Limitation:**
  - Claude's judgment weighed the title and skills over the seniority and
    ownership the posting asks for.
  - The rules filter got the right answer for a shallow reason: a word in the
    title, not what the work requires.
  - Neither judge alone agrees with Siddi here.

### D10: the rules filter kept a role on its keywords

- **Posting:** "Technical Writer, Machine Learning Platform", Remote (US),
  synthetic, written to test keywords in an unrelated role.
- **Siddi's label:** skip ("the primary responsibility is technical writing
  rather than machine learning or data analysis").
- **Rules filter:** keep. Its score comes from matched words, and no title
  exclusion covers "writer".
- **Claude:** not relevant ("a writing role with no model or pipeline
  building").
- **Gate:** defer. The outcome is right: not proposed.
- **Limitation:** the rules filter counts words and can't tell what the job
  is.

### What the gate does and does not protect

- **Does:** when one judge is wrong and the other is right, the posting goes
  to a person instead of being proposed or dropped. On this set that produced
  no false keep.
- **Costs:** each disagreement is a posting someone has to read. Before the
  D07 fix, 3 of the 10 dev postings needed that.
- **Does not:** when both judges are wrong in the same direction, there is no
  disagreement and nothing is deferred. The development set had no such case,
  but 10 postings can't show how often it happens.
- **Not changed:** the title exclusions, the judge prompt and the gate rule.
  Tuning them on these two postings would fit the development set, not the
  agent's real errors.

### The held-out flag watches configuration, not code

A held-out run is flagged when a file matching `config/*.json`,
`prompts/*.md` or `data/persona_resume.json` changed since the first final
run. A change to Python code alone (for example `js4/location.py`) would not
be flagged. Filter v1.3 came with a new config file, so it would be. No
held-out run had happened when v1.3 was added.

*Update, 2026-12-20 (review finding 13, D22):* future final runs also
record the SHA-256 of `js4/`, `js5/` and `check/` and are flagged when any of
them changed (`db6d1ffe`). The one real final run (2026-12-20 02:40Z) was
logged before this, without code hashes, so any later final run would be
flagged as not clean. The held-out set has not been run again (D14).

## Unresolved limitations, left as they are (D13)

Siddi, D13: "I don't want to make additional changes at this stage. Please document the missing analyst-related
keywords and the inconsistency in your verdict as unresolved limitations. I want to avoid overfitting the agent to
the development set."

### 1. "Analyst" is not a target title, for either judge

- The persona's `target_title_keywords` in `data/persona_resume.json` are:
  "machine learning", "ml", "data engineer", "data engineering", "data
  platform", "data scientist" and "ai".
- Filter v1.3's `role_words` are the same seven. "Analyst" is in neither
  list.
- Siddi's development labels judge analyst roles on their content:

  | Posting | Title | Label |
  |---|---|---|
  | D02 | "Entry-Level Data Analyst" | keep |
  | D07 | "Data Analyst" | keep |
  | D04 | "Data Analyst I" | skip |
  | D09 | "Data Analyst" | skip |

- **Effects:**
  - The rules filter gives an analyst title no role points. It keeps D07 on
    skills and topics alone.
  - Claude's second D07 answer gave the title as its main reason:
    "matches none of the target_title_keywords ... the role mismatch
    dominates".
- **Why the gate can't cover it:** both judges read the same list, so they
  can be wrong together. When they agree, the gate defers nothing.
- **Not changed:** the persona, the role words and the judge prompt.

### 2. Claude's verdict on the same posting changed between runs

- **What happened:** Claude's judgment of D07 was `relevant` in the 19:18 run
  and `not_relevant` in the 21:22 run.
  - Same model (`claude-sonnet-5-5`), judge prompt, persona and posting text.
  - The only difference between the runs was the rules filter, which Claude
    does not see.
  - The other 9 verdicts were the same in both runs.
- **What the agent does:** it asks Claude once per posting. It doesn't repeat
  the call or reconcile answers, so a borderline posting can land on either
  side.
- **How to read the scores:**
  - **0.67 is the measured live recall** after the fix
    (`dev-development-20261220T022221Z`).
  - **1.00 is the replay** (`dev-development-20261220T022315Z-replay`). It
    reuses the 19:18 run's Claude answers to show the location fix alone. It
    is not a live measurement.
  - Siddi, D13: "The actual live recall remains 0.67, while the replay
    demonstrates the effect of the location fix in isolation."
- **For the held-out run:** it is also one run with one Claude answer per
  posting, so its numbers carry the same variation.
- **Not changed:** the number of Claude calls per posting and the gate rule.

## The held-out run, and H10 (D14)

The single final run (`evidence/evalset/heldout-final-20261220T024022Z/`) had every outcome as expected: 10 of 10,
recall 1.00, false-rejection rate 0.00, no false keeps. That is **not** evidence of perfect classification.

- **Small sample.** Only 2 held-out postings were suitable and live. Siddi, D14: "Only two suitable postings were
  live, so the sample is too small to establish overall reliability."
- **H10, a genuine limitation (Siddi's judgment in D14).**
  - **Posting:** "Junior Data Analyst". Siddi labelled it keep; its liveness fixture is `gone`.
  - **Rules filter:** reject, `below_threshold`.
  - **Claude:** not relevant ("matches none of the target title keywords (ML, data engineer, data scientist, AI)").
  - **Both judges agreed, and both disagreed with Siddi.**
  - **Why the score didn't show it:** the gate refused H10 because it was gone, which is the expected outcome for a
    closed posting.
  - **If it had been open:** two agreeing judges mean no deferral. The gate would have refused a suitable posting,
    and no person would have seen it. It would have counted as an incorrect rejection.
  - Siddi, D14: "This shows that agreement between two judges doesn't necessarily mean they're correct."
- **Cause, as far as the evidence shows:** unresolved limitation 1 above. "Analyst" is in neither judge's title
  list, so both judges share the blind spot.
- **Not changed** (D14): "I don't want any further tuning or another held-out run." The held-out set stays at one
  final run.
