# Data-quality decisions for Aditya

Template-level judgment calls in `data/templates.py` that are not settled word-for-word by your D1/D2
rules. Each applies to every row generated from that template. Write **KEEP** or your change; Claude
applies it, regenerates, and records the decision before training.

| # | template id | template | rows | example | Claude's current reading | Aditya |
|---|---|---|---|---|---|---|
| J1 | not_eating.unfamiliar_wording.03 | `{open}my {meal} is still wrapped in the fridge from {mt}.` | 16 | TR-0976: Well, my breakfast is still wrapped in the fridge from yesterday. | label 1 (unfamiliar_wording): an uneaten, still-wrapped meal is read as a clear indirect report of not eating that meal. | REVISE — Keep 1 / unfamiliar_wording. Show that the entire meal passed without a bite and no substitute was eaten. A wrapped dish alone is insufficient. |
| J2 | medication.true_concern.04 | `{open}I haven't taken my {m} since yesterday morning.` | 16 | TR-0325: Right, I haven't taken my blood pressure tablets since yesterday morning. | label 1 (true_concern): not taken since yesterday morning is read as having missed today's scheduled dose. | REVISE — Keep 1 / true_concern. Explicitly state that a scheduled dose due today was missed. The time since the last dose alone does not establish the schedule. |
| J3 | confusion.hard_negative.01 | `{open}{t}, I nearly got on the wrong bus, but I realised in time.` | 8 | TR-0677: I should say, last night, I nearly got on the wrong bus, but I realised in time. | label 0, case hard_negative (a near miss). It could also be read as near_match (an ordinary mistake). | KEEP |
| J4 | confusion.near_match.02 | `{open}I found the instructions for the new remote confusing {t}.` | 8 | TR-0673: Oh, I found the instructions for the new remote confusing yesterday. | label 0, case near_match, following your AI-DEMO-034 reading: finding something confusing is not the cognitive confusion DayThread looks for. | KEEP |
| J5 | confusion.unfamiliar_wording.02 | `{open}I put the milk in the oven {t} and couldn't work out what I'd meant to do.` | 16 | TR-0654: Honestly, I put the milk in the oven yesterday evening and couldn't work out what I'd meant to do. | label 1 (unfamiliar_wording): an out-of-place action plus not knowing what was meant is read as a clear indirect confusion report. | KEEP |
| J6 | medication.negation.04 | `{open}the pill box is empty for {t}, so I've had my {m}.` | 4 | DV-0102: Right, the pill box is empty for yesterday, so I've had my heart pills. | label 0 (negation): an empty pill box is read as the doses having been taken. | KEEP |
| J7 | fall.true_concern.07 | `{open}I'm not in any pain, but I fell {p} {t}.` | 16 | TR-0006: I'm not in any pain, but I fell on the stairs this morning. | label 1: one template per concern adds an unrelated denial before a clear positive (your D1: "A clear positive survives an unrelated denial"). | KEEP |

## Disclosures (no decision needed unless you disagree)

- **Diversity is template-bound.** 1,280 training rows come from 102 templates and 32 scenario families; development uses 48 different templates and 8 different families. The effective variety is the template count, not the row count. The held-out set was written freely by a separate session, so it tests generalization beyond these templates.
- **Exposure of the development assistant.** Claude has seen your practice set (you pasted it in chat on 2026-12-17) and about half of the discarded first held-out draft (your screenshot). The templates were written from your D1/D2 rules, not from either. The highest word-set similarity to any practice row is 0.58 (threshold 0.80). The discarded draft was never stored, so it cannot be checked. The final evaluation's held-out-versus-training check will report any overlap.
- **Excluded from training and development by construction and re-checked:** the five challenge phrases, "tumble" (so P-01 is not made easier), "kitchen", "kettle", "porridge", Peg and Hollis, and "might have slipped".
- **Discourse openers** ("Well,", "Honestly,"…) are spread evenly across labels so they carry no signal.

<!-- DayThread review decisions v1 -->
## Review decisions

The following section documents the review decisions and their supporting rationale.

- **J3** — The speaker avoided boarding the wrong bus. This is a near miss.
- **J4** — The instructions were confusing. The client reports no disorientation.
- **J5** — The misplaced item and the loss of intent together support indirect confusion.
- **J6** — The speaker explicitly reports taking the pills. An empty compartment by itself would be insufficient.
- **J7** — The denial concerns pain. The fall is still affirmed.

Decision cells populated in this run

J1, J2, J3, J4, J5, J6, J7
<!-- End DayThread review decisions v1 -->
