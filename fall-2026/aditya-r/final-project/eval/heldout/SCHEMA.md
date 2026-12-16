# Held-out file schema (blank)

Aditya writes this file **by hand, outside the repository and outside any Claude session**, before
any training data exists. Claude never sees it until the single final evaluation after the freeze.

- Location: `~/DayThread-sealed/heldout-v1.jsonl` (outside the VS Code workspace, so editors and
  agents do not index it).
- Format: JSON Lines, UTF-8, one object per line, exactly these eight fields:

| Field | Type | Meaning |
|---|---|---|
| `id` | string, unique | your own ID, e.g. `"HO-001"` |
| `text` | string | one full synthetic sentence or utterance, as said in a check-in |
| `speaker` | `"client"` or `"other:<role>"` | who says it (e.g. `"other:daughter"`) |
| `label` | integer `1` or `0` | your label under your labeling rules (`packet/gates.md`) |
| `concern_type` | `fall`, `medication`, `confusion`, `not_eating`, `none` | which concern, or `none` |
| `case_type` | lowercase slug | one of the case types you define in your protocol (e.g. negation) |
| `family` | lowercase slug | your scenario/template family, used for grouping and overlap checks |
| `written_by` | string | your name |

Blank line template (replace every `<…>`; do not leave placeholders):

```json
{"id": "<id>", "text": "<sentence>", "speaker": "<client|other:role>", "label": <0|1>, "concern_type": "<type>", "case_type": "<slug>", "family": "<slug>", "written_by": "<name>"}
```

## Seal (Aditya runs this)

```bash
mkdir -p ~/DayThread-sealed && chmod 700 ~/DayThread-sealed
# write ~/DayThread-sealed/heldout-v1.jsonl in a plain text editor, then from final-project/:
python3 -B eval/seal_heldout.py seal ~/DayThread-sealed/heldout-v1.jsonl
```

The command prints only counts and line numbers. It appends the date, byte count, SHA-256 and row
counts to `SEAL.md` here and makes the file read-only. Commit `SEAL.md` immediately. Fresh
sentences only: do not reuse the five known development challenges, the Film scripts or the Peg
fixture.
