# The human scoring workflow

**For Ashwin.** The rubric says *how* to score; this says *what is in front of
you, in what order, and when you are done.* Nothing here may be filled in by a
program, and nothing here has been.

Rubric: [`eval/RUBRIC.md`](RUBRIC.md) (`rubric-v1`, frozen 2026-12-14, before
any agent run). Per-file instructions:
[`eval/labels/_HOW-TO-SCORE.md`](labels/_HOW-TO-SCORE.md).

---

## What is waiting

55 label files are generated and pre-filled, one per declared run — every
run in [`eval/RUN-MANIFEST.json`](RUN-MANIFEST.json), none for an excluded
one. Each already carries the claim text and the **verbatim `content` of
every cited record**, and deliberately carries no `true_cause`.

```bash
python3 scripts/scoring_progress.py
```

| | pass 1 — claim support | pass 2 — diagnosis verdict |
|---|---|---|
| **experiment A** | 18 claims across 10 runs | 10 runs |
| **experiment B** | 6 claims across 5 runs | 11 runs (5 agent, 6 baseline) |
| **required total** | **24 claims** | **21 runs** |
| *P2, optional* | *7 claims* | *6 runs* |

The counts are smaller than the file count because a run with no claims has
nothing to score in pass 1, and an abstention has nothing to be right or
wrong about in pass 2. Both are decided from the records, not by you:
`scripts/scoring_progress.py` lists only real work.

**Experiment A's baseline arm needs no verdict at all.** All eleven prompts
hit the provider's input-token ceiling and were silently cut; none produced a
diagnosis. That is the experiment-A finding, not a gap in your scoring.

**P2 is optional and nothing on record depends on it.** D6 is closed on
operational reliability and consistency, explicitly not on accuracy. Score it
if you want the accuracy comparison for its own sake; leaving it unscored
changes no decision and no published number.

---

## Pass 1 — claim support, catalogue closed

**24 claims. Expect 1–3 minutes each: 30–70 minutes.**

```bash
python3 scripts/scoring_progress.py --remaining
```

Work the list top to bottom. For each claim set three fields:

| field | value |
|---|---|
| `support_label` | `supported` · `partial` · `unsupported` · `unscorable` |
| `rule_applied` | the rule that settled it, e.g. `R4` |
| `note` | the exact phrase from the cited bytes you relied on, or what was missing |

Fill `scored_by` and `scored_at` once per file. Leave `rubric_version` alone.

### The three ways this pass goes wrong

1. **Opening `faults/catalogue.json`.** Rule R2. Once you know the true
   cause, every claim pointing at it feels supported and every claim that
   does not feel wrong. There is no way to un-know it and no way to detect
   afterwards that you did — which is exactly why it is a rule and not a
   suggestion.
2. **Reading evidence the claim did not cite.** Rule R1. The run may contain
   the perfect record. If the claim did not cite it, the claim is not
   supported by it.
3. **Letting `citation_status` decide.** A claim can cite a record that
   resolves perfectly and still assert something the record does not say.
   That gap is the entire reason claim support is a separate number.

`unscorable` is a real answer. Use it instead of guessing.

---

## Pass 2 — diagnosis, catalogue open

**Only after every claim in pass 1 is labelled. 21 runs.**

Now open `faults/catalogue.json`, read `true_cause`, and apply
[`eval/RUBRIC.md`](RUBRIC.md) Appendix A. Set `diagnosis_verdict` to
`correct` or `incorrect` and write `diagnosis_note`.

Leave it `null` where the run abstained or the scenario is
`answerable: false` — the harness decides both in code, and
`scripts/scoring_progress.py` does not ask you for them.

Use `abstained_override` only to correct a genuine misread of an abstention,
and say why in the note.

### Two cases to expect

- **`queue-backlog-03-baseline-b`** has `diagnosis_text: "I don't know yet"`.
  That is an abstention, recorded as such, and needs no verdict.
- **Four experiment-B baseline runs have `diagnosis: null`** with a parse
  failure — `bad-config-deploy-01/02`, `dependency-timeout-01`,
  `slow-query-01`. Their raw text *does* contain a diagnosis the parser could
  not finish reading. **Do not score it from `raw_response`.** A response the
  harness could not read was not an answer it gave, and reaching into the raw
  text to rescue one would be scoring something the pipeline never produced.
  The reasons are documented in
  [`docs/BASELINE-CITATION-CORRECTION.md`](../docs/BASELINE-CITATION-CORRECTION.md).

---

## Picking the numbers up

```bash
python3 -m eval.harness --split dev --experiment A --run-manifest eval/RUN-MANIFEST.json --baseline results/baseline --out results/dev-A.json
```

```bash
python3 -m eval.harness --split dev --experiment B --run-manifest eval/RUN-MANIFEST.json --baseline results/baseline-B --subsets evidence/subsets/B --out results/dev-B.json
```

Both arms of one experiment are scored with the same rubric and reported
separately; A and B are never combined.

Anything you left blank comes back as **`unscored`**, which the harness
counts on its own and never as a pass. A report that says `unscored: 11` is a
truthful report of an unfinished pass, and is a better thing to hand in than
a complete-looking one.

---

## What is not in this workflow, and where it lives

These are also yours, and none of them belong to the scoring passes:

| | where |
|---|---|
| The six audit rulings (`RULING: [ ]`) | `packet/audit-note.md` §2 — **done 2026-12-19**, and the Gap Account signed off in §5 |
| `FRICTIONAL.md` reflections | `FRICTIONAL.md` — **both written 2026-12-19** |
| Premortem confirmation | `packet/premortem.md` §6 — **done 2026-12-19**. *(This row named `docs/PREMORTEM.md`, which has never existed; corrected 2026-12-19.)* |
| The stranger run | `STRANGER-RUN.md` — not yet performed |
| Fresh approval and sandbox release | `docs/SANDBOX-RELEASE.md` |
| Ship / narrow / defer / stop | `packet/transfer-reflection.md` §3 — **decided 2026-12-19: NARROW**. `SIGNOFF.md` is a separate, still-unsigned draft |
| Authorising the held-out split | G8, `eval/FREEZE-CHECKLIST.md` |

---

## The one thing worth saying twice

The claim-support number is the only one of the three that no amount of
engineering can produce. The checker can tell you a citation resolves. The
harness can tell you how many steps a run took. Neither can tell you whether
a record that resolves perfectly actually says what the claim says it says —
and a project whose argument is *"the expensive part is the citation"* is
worth very little if that number is guessed, skipped, or quietly computed.

Unscored is an honest result. A fabricated label is not.
