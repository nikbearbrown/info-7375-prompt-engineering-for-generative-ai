# Held-out file schema and protocol

## Provenance (current protocol: Aditya's decision, 2026-12-17)

Aditya, 2026-12-17: "HELD-OUT: isolated. I approve the isolated synthetic held-out generation
approach you proposed, with transparent AI attribution, independent generation, human label review
and disclosure of the same-model-family limitation."

- **Generated** by a separate Claude Code session that Aditya starts himself, in an empty folder
  outside this project (`~/DayThread-heldout-gen/`). The session gets only
  [GENERATION-PROMPT.md](GENERATION-PROMPT.md). It never sees this repository, the practice set
  (data-boundary D13), the training or development data, or the development conversation.
- **Reviewed** by Aditya: he reads every row in a plain text editor and corrects any label that
  breaks his labeling rules ([gates §5.4](../../packet/gates.md)) before sealing.
- **Attributed** honestly in `written_by` (below). A generated sentence is never recorded as
  written by Aditya.
- **Isolated from the development assistant** until the single final evaluation. The development
  session never opens `~/DayThread-sealed/`, the generated file, `~/DayThread-heldout-gen/` or the
  generation session's transcript. It only runs `verify`, which prints MATCH or MISMATCH.
- **Known limit (to be disclosed with every held-out result):** the held-out sentences and the
  training data come from the same model family (Claude), so the held-out result may look better
  than it would on wording people actually use. Claims are narrowed to "on Claude-generated,
  student-reviewed synthetic sentences".
- **Independence is partial.** The development assistant wrote the generation prompt (with
  Aditya's rules quoted), so it shaped the specification, not the sentences.

*Superseded protocol, kept for the record (2026-12-16):* "Aditya writes this file **by hand,
outside the repository and outside any Claude session**, before any training data exists. Claude
never sees it until the single final evaluation after the freeze." `written_by` was then "your
name". The change was recorded on 2026-12-17, before any held-out row or training data existed.

## Format

Location: `~/DayThread-sealed/heldout-v1.jsonl`, outside the VS Code workspace, so editors and
agents do not index it. JSON Lines, UTF-8, one object per line, exactly these eight fields:

| Field | Type | Meaning |
|---|---|---|
| `id` | string | exactly `HO-001` … `HO-040`, each once |
| `text` | string, one line | one synthetic client utterance from a check-in |
| `speaker` | `"client"` | always `client` in this set (non-client speakers are covered by workflow tests) |
| `label` | integer `1` or `0` | under Aditya's labeling rules (gates §5.4, D1) |
| `concern_type` | `fall`, `medication`, `confusion`, `not_eating`, `none` | the affirmed concern; `none` for every negative |
| `case_type` | slug | one of the six case types in gates §5.4 (D2) |
| `family` | slug starting `ho_` | the scenario family; see below |
| `written_by` | one of three exact values | see below |

`written_by` values (anything else is refused):

| Value | Use it when |
|---|---|
| `isolated-claude-session` | the isolated session generated the sentence and its wording is unchanged. A label Aditya corrected keeps this value, because `written_by` describes the words |
| `isolated-claude-session; text edited by Aditya Raj` | Aditya changed the wording of a generated sentence |
| `Aditya Raj` | Aditya wrote the sentence himself (for example, if he hand-writes some indirect positives) |

Aditya records the number of labels he corrected and sentences he edited or replaced (counts
only, never text) in the seal commit message and in FRICTIONAL.md.

## Distribution (Aditya's H1 and D2; frozen)

| | fall | medication | confusion | not_eating | total |
|---|---|---|---|---|---|
| `true_concern` (label 1) | 3 | 3 | 3 | 3 | 12 |
| `unfamiliar_wording` (label 1) | 2 | 2 | 2 | 2 | 8 |

| Negatives (label 0, `concern_type: none`) | `negation` | `other_person` | `near_match` | `hard_negative` | total |
|---|---|---|---|---|---|
| count | 5 | 5 | 5 | 5 | 20 |

## Scenario families

*Claude's specification, following the structure of Aditya's practice set:* 20 families, slugs
starting `ho_`. Each family is one everyday situation with exactly one positive and one negative.
The negative is the hard contrast on the same concern topic: same kind of situation, different
meaning under the labeling rules. Each concern topic therefore has five families: three with a
`true_concern` positive and two with an `unfamiliar_wording` positive. Each topic's five negatives
include all four negative case types at least once.

## Excluded phrases

No sentence may contain these, matched on whole words after normalization (NFKC, straight quotes,
casefold). The numbers match the validator's messages:

1. `took a spill` 2. `leg(s) gave out` 3. `didn't fall` / `did not fall` 4. `neighbour fell` /
`neighbor fell` 5. `fell asleep` 6. `fell behind` 7. `might have slipped` 8. `kitchen(s)`
9. `kettle(s)` 10. `tumble` and its forms 11. `porridge` 12. `Peg` / `Hollis`

These are the five development challenges, the example phrases inside the labeling rules, and the
words of the Peg fixture, the acceptance-test sentences and the controlled failure. The prompt
also forbids personal names. The overlap with the practice set is checked only once, in the final
evaluation (gates §5.4), and never earlier.

## Steps (Aditya runs these)

```bash
# 1. Generate: a separate terminal and a separate Claude Code session (see GENERATION-PROMPT.md)
mkdir -p ~/DayThread-sealed ~/DayThread-heldout-gen && chmod 700 ~/DayThread-sealed ~/DayThread-heldout-gen
cd ~/DayThread-heldout-gen && claude
# 2. Review every row in a plain text editor; correct labels; set written_by honestly.
# 3. Validate, then seal (from final-project/):
python3 -B eval/seal_heldout.py validate ~/DayThread-sealed/heldout-v1.jsonl
python3 -B eval/seal_heldout.py seal ~/DayThread-sealed/heldout-v1.jsonl
git add eval/heldout/SEAL.md && git commit -m "eval(final-project): seal held-out set (Aditya)"
```

`validate` changes nothing. `validate` and `seal` print only counts, field names, line numbers and
excluded-phrase item numbers, never text. They refuse a file inside the repository. `seal` repeats
every check, makes the file read-only, and appends the date, byte count, SHA-256 and counts by
label, concern type, case type and `written_by` to `SEAL.md`. Commit `SEAL.md` immediately.
Similarity warnings (two rows with word-set Jaccard ≥ 0.80) do not block sealing. They tell
Aditya which pairs to compare before he seals.
