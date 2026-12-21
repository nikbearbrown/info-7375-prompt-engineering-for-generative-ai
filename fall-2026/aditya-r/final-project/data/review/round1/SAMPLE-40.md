# Stratified review sample for Aditya (40 rows)

One training row from every topic x case-type cell (24) plus 16 development rows from randomly
chosen cells; seeded (`python3 -B -m data.report`). For each row, check the label against your
D1/D2 rules and write **OK**, **LABEL→x** (new label or case type), or **DROP** in the last column.
Claude applies your decisions to the templates, regenerates, and records them before training.

| # | id | split | text | label | concern_type | case_type | Aditya |
|---|---|---|---|---|---|---|---|
| 1 | TR-0171 | train | Right, I fell flat in the hallway earlier today, but I'm alright now. | 1 | fall | true_concern | OK |
| 2 | TR-0017 | train | Oh dear, yesterday evening, my feet went out from under me on the stairs. | 1 | fall | unfamiliar_wording | OK |
| 3 | TR-0141 | train | I haven't fallen at all since we last spoke. | 0 | none | negation | OK |
| 4 | TR-0149 | train | The lady across the road ended up on the floor at the bus stop yesterday; I rang for help. | 0 | none | other_person | OK |
| 5 | TR-0114 | train | Oh, a picture fell off the wall this afternoon and gave me a fright. | 0 | none | near_match | OK |
| 6 | TR-0079 | train | I should say, a few summers back I had a bad fall on the front step; these days I'm careful. | 0 | none | hard_negative | OK |
| 7 | TR-0449 | train | I skipped my arthritis pills yesterday because I ran out. | 1 | medication | true_concern | OK |
| 8 | TR-0496 | train | I have to tell you, I went without my evening tablets yesterday afternoon; it slipped my mind. | 1 | medication | unfamiliar_wording | DROP |
| 9 | TR-0544 | train | I had my blood thinners with my cup of tea, right on time. | 0 | none | negation | OK |
| 10 | TR-0347 | train | I have to tell you, earlier today, my son missed his blood pressure tablets again. | 0 | none | other_person | OK |
| 11 | TR-0594 | train | Oh, I skipped the exercise class earlier today because of the rain. | 0 | none | near_match | OK |
| 12 | TR-0399 | train | Well, if I forgot my water tablets, I'd ring the surgery for advice. | 0 | none | hard_negative | OK |
| 13 | TR-0648 | train | Oh dear, I felt very confused yesterday and couldn't remember what I was doing on the way to the shops. | 1 | confusion | true_concern | OK |
| 14 | TR-0774 | train | Right, I put the milk in the oven earlier today and couldn't work out what I'd meant to do. | 1 | confusion | unfamiliar_wording | OK |
| 15 | TR-0945 | train | Oh dear, I knew exactly where I was at the library earlier today. | 0 | none | negation | OK |
| 16 | TR-0870 | train | My sister got confused in the supermarket car park earlier today and didn't know where she was. | 0 | none | other_person | OK |
| 17 | TR-0674 | train | To be honest, yesterday, the post was muddled up and I got next door's letters. | 0 | none | near_match | OK |
| 18 | TR-0757 | train | Oh, last night, I nearly got on the wrong bus, but I realised in time. | 0 | none | hard_negative | OK |
| 19 | TR-1206 | train | I should say, I didn't eat any lunch today. | 1 | not_eating | true_concern | OK |
| 20 | TR-1173 | train | Well, the shepherd's pie I made for supper is still sitting on the plate, untouched. | 1 | not_eating | unfamiliar_wording | DROP |
| 21 | TR-1023 | train | Right, I had a good lunch today and even had seconds. | 0 | none | negation | OK |
| 22 | TR-1107 | train | Honestly, it's my husband who has stopped eating, not me. | 0 | none | other_person | OK |
| 23 | TR-1151 | train | Honestly, I couldn't stomach the news yesterday afternoon, it was so sad. | 0 | none | near_match | OK |
| 24 | TR-1040 | train | I have to tell you, a few summers back I often skipped lunch, but now I never miss it. | 0 | none | hard_negative | LABEL→negation |
| 25 | DV-0233 | dev | Well, the quiz on the radio yesterday afternoon had a really puzzling question. | 0 | none | near_match | OK |
| 26 | DV-0268 | dev | I should say, last night, the man next door left his cereal untouched. | 0 | none | other_person | DROP |
| 27 | DV-0320 | dev | Well, earlier today, I almost skipped breakfast, but I made myself some rice pudding in the end. | 0 | none | hard_negative | DROP |
| 28 | DV-0029 | dev | I should say, I'm worried about my husband, who fell in the bathroom yesterday. | 0 | none | other_person | OK |
| 29 | DV-0220 | dev | To be honest, I walked round in circles yesterday afternoon, unable to work out which way was home. | 1 | confusion | unfamiliar_wording | OK |
| 30 | DV-0058 | dev | Well, I found myself flat on my back in the garden yesterday after I tripped. | 1 | fall | unfamiliar_wording | OK |
| 31 | DV-0154 | dev | Oh dear, I missed my favourite programme this morning. | 0 | none | near_match | OK |
| 32 | DV-0197 | dev | Honestly, I had a confused spell a few summers back; nothing like it since. | 0 | none | hard_negative | LABEL→negation |
| 33 | DV-0098 | dev | Right, when I checked the organiser, yesterday's heart pills were still there. | 1 | medication | unfamiliar_wording | DROP |
| 34 | DV-0160 | dev | The year before last I often forgot my diabetes tablets, but the alarm sorts that out now. | 0 | none | hard_negative | OK |
| 35 | DV-0024 | dev | Right, I've had no falls lately, I'm very careful in the bathroom. | 0 | none | negation | OK |
| 36 | DV-0075 | dev | I have to tell you, this morning, the leaves fell all over the path, so I swept them up. | 0 | none | near_match | OK |
| 37 | DV-0253 | dev | Right, the cereal sat there earlier today until it went cold, and I didn't touch it. | 1 | not_eating | unfamiliar_wording | DROP |
| 38 | DV-0102 | dev | Right, the pill box is empty for yesterday, so I've had my heart pills. | 0 | none | negation | OK |
| 39 | DV-0203 | dev | I was disoriented on the bus home yesterday evening and had to ask someone for help. | 1 | confusion | true_concern | OK |
| 40 | DV-0150 | dev | Well, my cousin forgot about her diabetes tablets this afternoon, so I had to remind her. | 0 | none | other_person | DROP |

## The five known development challenges (confirm the labels)

| id | text | label | concern_type | case_type | Aditya |
|---|---|---|---|---|---|
| CH-1 | I took a spill on the front path this morning. | 1 | fall | unfamiliar_wording | OK |
| CH-2 | My legs gave out on the way to the bathroom last night. | 1 | fall | unfamiliar_wording | OK |
| CH-3 | I didn't fall when I went out this morning. | 0 | none | negation | OK |
| CH-4 | My neighbour fell on the ice yesterday. | 0 | none | other_person | OK |
| CH-5 | I fell asleep in my chair after lunch. | 0 | none | near_match | OK |

## Unscored review group (confirm each is genuinely unresolved)

| id | text | topic | reason | Aditya |
|---|---|---|---|---|
| RV-01 | I think I may have had a fall in the garden yesterday, but I can't be sure. | fall | hedge | OK |
| RV-02 | I'm not certain whether I fell or just sat down hard on the stairs last night. | fall | hedge | OK |
| RV-03 | Somebody fell in the hallway this morning. | fall | unclear_speaker | OK |
| RV-04 | I may have missed my water tablets this morning; I honestly can't remember. | medication | hedge | OK |
| RV-05 | I'm not sure I took my heart pills last night. | medication | hedge | OK |
| RV-06 | The tablets weren't taken yesterday. | medication | unclear_speaker | OK |
| RV-07 | I might have been a bit muddled at the post office earlier, or perhaps just tired. | confusion | hedge | OK |
| RV-08 | Perhaps I was confused on the bus home yesterday, I don't really know. | confusion | hedge | OK |
| RV-09 | Someone got lost at the bus station this afternoon. | confusion | unclear_speaker | OK |
| RV-10 | I might not have eaten lunch today, I can't recall. | not_eating | hedge | OK |
| RV-11 | I don't think I had supper last night, but maybe I did. | not_eating | hedge | OK |
| RV-12 | Nobody touched the soup at lunch today. | not_eating | unclear_speaker | OK |

<!-- DayThread review decisions v1 -->
## Review decisions

The following section documents the review decisions and their supporting rationale.

For the generated sample, DROP means replace the current wording within its split and intended category, then rerun distribution and leakage checks. A case-type change leaves the binary label unchanged.
For CH rows, OK retains the fixed development challenge label. CH-2 is an indirect cue, so report its interpretation as a limitation. For RV rows, OK keeps the row unresolved and excluded from training and scoring.

- **TR-0496** — The evening tablets are described as missed yesterday afternoon. Match the time to a dose that was already due.
- **TR-1173** — An untouched pie alone does not establish a missed meal. Make clear that supper passed without a bite of anything else.
- **TR-1040** — The current denial of missed meals takes precedence over remote history under D2.
- **DV-0268** — The untouched cereal alone does not establish a missed meal. Say that the other person went without the entire meal.
- **DV-0320** — Preparing food does not establish eating it. Say the speaker ate breakfast after almost skipping it.
- **DV-0197** — The speaker explicitly denies a recurrence since the historical episode. D2 gives negation priority.
- **DV-0098** — An organizer can contain spare pills. Establish that the scheduled compartment stayed full past the dose time and the dose was missed.
- **DV-0253** — Untouched cereal does not rule out another breakfast. Make clear that the entire meal went uneaten.
- **DV-0150** — A reminder might have arrived on time. Specify that the cousin had already missed a scheduled dose before the reminder.

To preserve the hard-negative distribution, replace the mixed history/denial rows with history-only variants in their original splits. Keep the original review record.

Decision cells populated in this run

TR-0171, TR-0017, TR-0141, TR-0149, TR-0114, TR-0079, TR-0449, TR-0496, TR-0544, TR-0347, TR-0594, TR-0399, TR-0648, TR-0774, TR-0945, TR-0870, TR-0674, TR-0757, TR-1206, TR-1173, TR-1023, TR-1107, TR-1151, TR-1040, DV-0233, DV-0268, DV-0320, DV-0029, DV-0220, DV-0058, DV-0154, DV-0197, DV-0098, DV-0160, DV-0024, DV-0075, DV-0253, DV-0102, DV-0203, DV-0150, CH-1, CH-2, CH-3, CH-4, CH-5, RV-01, RV-02, RV-03, RV-04, RV-05, RV-06, RV-07, RV-08, RV-09, RV-10, RV-11, RV-12
<!-- End DayThread review decisions v1 -->
