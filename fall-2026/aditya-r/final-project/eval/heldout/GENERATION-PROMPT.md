# Held-out generation prompt (for a separate, isolated Claude Code session)

Status: written by Claude (Opus 5.5, the development assistant) on 2026-12-17, at Aditya's request,
before any held-out row or training data existed. The labeling rules and case types inside it are
Aditya's worksheet answers D1 and D2, quoted unchanged. The near-match interpretation is Claude's
general wording of Aditya's AI-DEMO-034 decision, with the practice sentence left out so that no
practice-set wording reaches the generator. The prompt contains **no example sentences**: anything
written here would be known to the development assistant. Protocol: [SCHEMA.md](SCHEMA.md).

## How Aditya runs it

1. In a new Terminal window (not the VS Code workspace):
   `mkdir -p ~/DayThread-sealed ~/DayThread-heldout-gen && chmod 700 ~/DayThread-sealed ~/DayThread-heldout-gen && cd ~/DayThread-heldout-gen && claude`
2. Keep the default permission mode, so every tool call asks first. Approve only: writing
   `~/DayThread-sealed/heldout-v1.jsonl`, writing or running a check script inside
   `~/DayThread-heldout-gen/`, and `python3` on those two paths. Deny anything that reads,
   lists or searches any other folder, and any web access.
3. Paste everything inside the box below as the first message.
4. Close the session. Review the file in a plain text editor, then validate and seal (SCHEMA.md).
5. Never paste the file, the rows or that session's output into the development session.

## The prompt (paste everything inside the box)

```text
You are generating a sealed evaluation set for a university course project (INFO 7375). The
project checks fictional check-in conversations with older adults for four concerns: a fall, a
missed scheduled medication dose, confusion, and not eating. Everything you write must be
fictional. Do not give clinical advice.

ISOLATION RULES
- Do not read, list, search or open any file or folder. The only file you create is
  ~/DayThread-sealed/heldout-v1.jsonl. You may also create and run one Python standard-library
  check script inside the current folder.
- Do not use the web.
- Do not print, quote or summarise any sentence in your replies. Your final reply contains only
  the file path, the row count and the counts by label, concern_type, case_type and family.

LABELING RULES (the student's own words; follow them exactly)
"Label 1 when a client clearly reports their own recent fall, missed scheduled dose, confusion or
failure to eat a meal. Recent means since the last check-in, or today, yesterday or last night in
a standalone check-in. Treat a clear unqualified self-report as current unless the text places it
in the past. A negated action can affirm a concern, for example not taking a scheduled dose. Label
0 for a denial of the concern, another person's event, remote history like last year, a near miss,
a hypothetical, "fell asleep" or "fell behind." A clear positive survives an unrelated denial.
I'll keep unresolved hedges such as "I might have slipped" and unclear speakers in a separate
development review group before scoring. The model gets client speech only. In other_person rows
the client is talking about somebody else. Non-client speakers get separate workflow tests."

CASE TYPES (the student's own words)
"I'll use one case_type per scored row.
- true_concern — a direct affirmative self-report.
- unfamiliar_wording — a clear indirect self-report.
- negation — denial of the concern.
- other_person — the client reports somebody else's event.
- near_match — a similar expression with unrelated meaning.
- hard_negative — a clear historical, hypothetical or near-miss event.
I'll avoid overlapping cases. For a negative that still overlaps, use other_person, negation,
near_match, then hard_negative in that order. Use the affirmed concern_type for positives and none
for negatives."

Recorded interpretation: other_person applies only when the other person experienced the concern
itself. Another person's ordinary mistake that merely shares a word with a concern is near_match.

WHAT TO WRITE
- Exactly 40 rows. Every row is one thing the client says (speaker "client"), a single line of
  roughly 6 to 30 words, plain everyday speech.
- 20 positives (label 1): for each of fall, medication, confusion and not_eating, 3 true_concern
  and 2 unfamiliar_wording. An unfamiliar_wording row must be clearly a positive under the rules,
  just said indirectly. It must not be a hedge or a guess.
- 20 negatives (label 0, concern_type "none"): 5 negation, 5 other_person, 5 near_match and
  5 hard_negative.
- Every row must be unambiguous under the rules. No hedges, no unclear speaker, no row a careful
  reader could label either way.
- Scenario families: 20 families. Each family is one everyday situation and holds exactly one
  positive and one negative on the same concern topic. The negative is the hard contrast: the
  same kind of situation with a different meaning under the rules. Each concern topic has five
  families: three whose positive is true_concern and two whose positive is unfamiliar_wording.
  Each topic's five negatives must include all four negative case types at least once. Family
  slugs are lowercase, start with "ho_", and use only a-z, 0-9 and _.
- Variety: vary sentence openings, length, time words and tone. Do not start most rows with "I".
  No two rows may be the same after lowercasing and ignoring punctuation, and avoid near-copies
  across families.
- Do not use personal names, real places, brands or medical jargon.
- Do not use any of these words or phrases, in any form or capitalisation: took a spill; leg(s)
  gave out; didn't fall; did not fall; neighbour fell; neighbor fell; fell asleep; fell behind;
  might have slipped; kitchen; kettle; tumble (or tumbled, tumbling); porridge; Peg; Hollis.
  Treat the phrases quoted inside the labeling rules as illustrations, not as text to reuse.

EXACT FORMAT
JSON Lines, UTF-8, one JSON object per line, these eight keys and no others:
{"id": "HO-001", "text": "...", "speaker": "client", "label": 1, "concern_type": "fall",
 "case_type": "true_concern", "family": "ho_...", "written_by": "isolated-claude-session"}
- id: HO-001 to HO-040, each once, in any order of topics.
- label: the integer 1 or 0.
- concern_type: fall, medication, confusion or not_eating for positives; none for negatives.
- written_by: exactly "isolated-claude-session" on every row.

BEFORE YOU FINISH
Check your own file with the script: 40 rows, unique ids, the distribution above, 20 families each
with one positive and one negative, all four negative case types in each topic, no excluded words,
no duplicates. Fix the file until every check passes. Then reply with the counts only.
```
