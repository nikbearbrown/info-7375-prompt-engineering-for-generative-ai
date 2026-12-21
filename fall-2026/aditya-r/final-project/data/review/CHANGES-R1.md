# Review round 1: how Aditya's decisions were applied

Aditya's completed review is kept unchanged in [round1/SAMPLE-40.md](round1/SAMPLE-40.md) and
[round1/DECISIONS.md](round1/DECISIONS.md) (commit `7c40c713`). This file records what Claude
(Opus 5.5) changed in response, on 2026-12-18. Every change is a template edit in `data/templates.py`
(marked `# R1`), so it applies to every row generated from that template. Row IDs were reassigned by
regeneration, so the IDs in round 1 name the old rows, not the new ones.

## Decisions taken as given

| decision | applied as |
|---|---|
| BASELINE: APPROVED | `eval/baselines/keyword.py` frozen; hash in `eval/baselines/FROZEN.json` |
| U1: fixed-0.5 | untrained baseline scored at threshold 0.5, no tuning |
| J3, J4, J5, J6, J7: KEEP | templates unchanged |
| J1, J2 and the seven DROP rows | the matching template rewritten in its own split, same label and case type (table below) |
| TR-0496 (time must match a dose already due) | shared slot fix: "evening tablets" and "morning pills" only take times when that dose had passed (`DOSE_TIMES`); "this evening's" removed from the possessive time list |
| TR-1040 LABEL→negation, with "replace the mixed history/denial rows with history-only variants" | template kept as `hard_negative` and rewritten as history only, so the hard-negative count is unchanged |
| DV-0197 LABEL→negation (same instruction) | as TR-1040 |
| CH-1 … CH-5: OK | labels unchanged; CH-2's indirect reading is recorded as a limitation in `packet/gates.md` |
| RV-01 … RV-12: OK | kept unresolved; never trained or scored |
| the other 30 sample rows: OK | no change |

## Template changes (24)

10 apply one of Aditya's decisions directly. 14 are marked **by analogy**: Claude applied the
reason Aditya gave for one row to another template with the same defect. Those 14 are Claude's
judgment, not Aditya's decision. The last column is optional: write OK or your change.

| template | split | rows | label / case | before | after | reason | example row (new) | Aditya (optional) |
|---|---|---|---|---|---|---|---|---|
| fall.hard_negative.00 | dev | 6 | 0 / hard_negative | `{open}I fell {p} {h}, but nothing like that since.` | `{open}I fell {p} {h}, and it shook me up for weeks.` | history-only (by analogy: DV-0197, TR-1040) | DV-0036: Well, I fell in the bathroom last year, and it shook me up for weeks. | |
| medication.true_concern.04 | train | 16 | 1 / true_concern | `{open}I haven't taken my {m} since yesterday morning.` | `{open}I haven't taken my {m} since yesterday, so I missed the dose that was due {dt}.` | J2 | TR-0325: Oh, I haven't taken my blood pressure tablets since yesterday, so I missed the dose that was due this morning. | |
| medication.unfamiliar_wording.00 | train | 16 | 1 / unfamiliar_wording | `{open}my {m} for {t} are still sitting in the pill box.` | `{open}my {m} for {t} are still sitting in the pill box, long past the time I should have taken them.` | by analogy: DV-0098 | TR-0333: Oh, my blood pressure tablets for this afternoon are still sitting in the pill box, long past the time I should have taken them. | |
| medication.unfamiliar_wording.01 | train | 16 | 1 / unfamiliar_wording | `{open}{tp} {m} are still in the dosette box, untouched.` | `{open}{tp} dose of {m} is still in the dosette box, untouched, hours after it was due.` | by analogy: DV-0098 | TR-0334: To be honest, last night's dose of blood pressure tablets is still in the dosette box, untouched, hours after it was due. | |
| medication.unfamiliar_wording.03 | train | 16 | 1 / unfamiliar_wording | `{open}the box for {t} still has all my {m} in it.` | `{open}the box for {t} still has all my {m} in it, well after the dose was due, so I never took them.` | by analogy: DV-0098 | TR-0335: Oh dear, the box for last night still has all my blood pressure tablets in it, well after the dose was due, so I never took them. | |
| medication.unfamiliar_wording.05 | dev | 8 | 1 / unfamiliar_wording | `{open}when I checked the organiser, {tp} {m} were still there.` | `{open}I checked the organiser long after the dose was due, and {tp} compartment still held all my {m}; that dose never got taken.` | DV-0098 | DV-0094: To be honest, I checked the organiser long after the dose was due, and yesterday evening's compartment still held all my heart pills; that dose never got taken. | |
| medication.other_person.03 | train | 8 | 0 / other_person | `{open}{o} didn't take {op} {m} {t}, so I reminded {oo}.` | `{open}{o} didn't take {op} {m} when they were due {t}; I only reminded {oo} afterwards.` | by analogy: DV-0150 | TR-0349: Oh, the man next door didn't take his blood pressure tablets when they were due this afternoon; I only reminded him afterwards. | |
| medication.other_person.04 | dev | 6 | 0 / other_person | `{open}{o} forgot about {op} {m} {t}, so I had to remind {oo}.` | `{open}{o} had already missed {op} dose of {m} {t} by the time I reminded {oo}.` | DV-0150 | DV-0106: Right, my husband had already missed his dose of heart pills last night by the time I reminded him. | |
| medication.hard_negative.03 | dev | 4 | 0 / hard_negative | `{open}I used to skip my {m} {h}; not anymore.` | `{open}I used to skip my {m} {h}, when my routine was all over the place.` | history-only (by analogy: DV-0197, TR-1040) | DV-0117: I have to tell you, I used to skip my heart pills years ago, when my routine was all over the place. | |
| confusion.hard_negative.03 | dev | 4 | 0 / hard_negative | `{open}I had a confused spell {h}; nothing like it since.` | `{open}I had a confused spell {h} after a bad chest infection.` | DV-0197 history-only | DV-0197: I should say, I had a confused spell a few summers back after a bad chest infection. | |
| confusion.hard_negative.05 | train | 8 | 0 / hard_negative | `{open}{h} I sometimes forgot what day it was, but not anymore.` | `{open}{h} I sometimes forgot what day it was, back when I was poorly.` | history-only (by analogy: DV-0197, TR-1040) | TR-0679: Well, years ago I sometimes forgot what day it was, back when I was poorly. | |
| not_eating.true_concern.02 | train | 9 | 1 / true_concern | `{open}{t}, I didn't eat a thing all day.` | `{open}I didn't eat a thing all day yesterday.` | time fix (by analogy: TR-0496) | TR-0963: I should say, I didn't eat a thing all day yesterday. | |
| not_eating.unfamiliar_wording.00 | train | 16 | 1 / unfamiliar_wording | `{open}the {food} I made for {meal} is still sitting on the plate, untouched.` | `{open}the {food} I made for {meal} {mt} is still on the plate, untouched, and nothing else passed my lips in its place.` | TR-1173 | TR-0973: To be honest, the toast I made for breakfast earlier today is still on the plate, untouched, and nothing else passed my lips in its place. | |
| not_eating.unfamiliar_wording.01 | train | 16 | 1 / unfamiliar_wording | `{open}{t}, I couldn't face the {food}, so I scraped it away without tasting it.` | `{open}{mt}, I couldn't face the {food} at {meal}, so I scraped it away without tasting it and had nothing else instead.` | by analogy: J1, TR-1173 | TR-0974: I should say, today, I couldn't face the toast at breakfast, so I scraped it away without tasting it and had nothing else instead. | |
| not_eating.unfamiliar_wording.02 | train | 16 | 1 / unfamiliar_wording | `{open}I pushed the {food} around the plate {t} and never took a mouthful.` | `{open}I pushed the {food} around the plate at {meal} {mt}, never took a mouthful, and had nothing else until the next meal.` | by analogy: J1, TR-1173 | TR-0975: Oh dear, I pushed the toast around the plate at breakfast yesterday, never took a mouthful, and had nothing else until the next meal. | |
| not_eating.unfamiliar_wording.03 | train | 16 | 1 / unfamiliar_wording | `{open}my {meal} is still wrapped in the fridge from {mt}.` | `{open}my {meal} from {mt} is still wrapped in the fridge; {meal} came and went without a single bite of anything.` | J1 | TR-0976: My breakfast from yesterday is still wrapped in the fridge; breakfast came and went without a single bite of anything. | |
| not_eating.unfamiliar_wording.04 | dev | 8 | 1 / unfamiliar_wording | `{open}the {food} sat there {t} until it went cold, and I didn't touch it.` | `{open}the {food} sat there at {meal} {mt} until it went cold; I never touched it and ate nothing else instead.` | DV-0253 | DV-0253: Honestly, the cereal sat there at breakfast today until it went cold; I never touched it and ate nothing else instead. | |
| not_eating.unfamiliar_wording.05 | dev | 8 | 1 / unfamiliar_wording | `{open}{t}, I had no appetite at all and left the {food} uneaten.` | `{open}{mt}, I had no appetite at all at {meal}, so the {food} went uneaten and I had nothing else in its place.` | by analogy: J1, TR-1173 | DV-0254: Earlier today, I had no appetite at all at breakfast, so the cereal went uneaten and I had nothing else in its place. | |
| not_eating.negation.01 | dev | 6 | 0 / negation | `{open}I finished all the {food} {t}, it was lovely.` | `{open}I finished all the {food} at {meal} {mt}, it was lovely.` | time fix (by analogy: TR-0496) | DV-0261: Oh dear, I finished all the cereal at breakfast yesterday, it was lovely. | |
| not_eating.other_person.01 | dev | 6 | 0 / other_person | `{open}{t}, {o} left {op} {food} untouched.` | `{open}{mt}, {o} left {op} {food} untouched and went without {meal} altogether.` | DV-0268 | DV-0266: Earlier today, my sister left her cereal untouched and went without breakfast altogether. | |
| not_eating.other_person.05 | dev | 4 | 0 / other_person | `{open}{o} pushed {op} {food} away {t} and wouldn't eat.` | `{open}{o} pushed {op} {food} away at {meal} {mt} and wouldn't eat a thing.` | by analogy: DV-0268 | DV-0267: Well, my friend from church pushed her cereal away at breakfast yesterday and wouldn't eat a thing. | |
| not_eating.hard_negative.00 | train | 16 | 0 / hard_negative | `{open}{h} I often skipped {meal}, but now I never miss it.` | `{open}{h} I often skipped {meal} when I lived on my own.` | TR-1040 history-only | TR-0996: Oh dear, last year I often skipped breakfast when I lived on my own. | |
| not_eating.hard_negative.01 | dev | 6 | 0 / hard_negative | `{open}{mt}, I almost skipped {meal}, but I made myself some {food} in the end.` | `{open}{mt}, I almost skipped {meal}, but I made myself some {food} and ate every bit.` | DV-0320 | DV-0276: Oh, earlier today, I almost skipped breakfast, but I made myself some cereal and ate every bit. | |
| not_eating.hard_negative.04 | dev | 4 | 0 / hard_negative | `{open}I nearly went without {meal} {mt}, but my carer made me some {food}.` | `{open}I nearly went without {meal} {mt}, but my carer made me some {food} and I ate the lot.` | by analogy: DV-0320 | DV-0277: I nearly went without breakfast yesterday, but my carer made me some cereal and I ate the lot. | |

Kept on purpose (judgment calls by Claude): three hard negatives pair past history with a statement
about the present that is not a denial of a new event: "… after my operation {h}, but I'm fine now",
"I lost my appetite for a while {h}, but it came back", and "{h} I often forgot my {m}, but the
alarm sorts that out now". The last one is DV-0160, which Aditya marked OK.

## A generator fault found and fixed while applying the review

The first regeneration moved 4 families and 36 templates in the confusion and not-eating topics
between train and dev. The cause: one random stream both drew the split and sampled rows, so the
longer medication templates used more random draws and shifted the later topics' split. The split
Aditya reviewed (from commit `c5cccec8`) is now frozen in `data/SPLIT.json`. The generator reads it
and never redraws it. `tests/unit/test_split_frozen.py` checks every row against it. After the fix,
0 families and 0 templates differ from the reviewed split.

## Disclosure: possible shortcut words

Following J1 and TR-1173, every indirect not-eating positive now says no substitute was eaten
("nothing else", "without a single bite of anything"). Following DV-0098, the indirect medication
positives say the dose was overdue ("long after the dose was due"). Those phrases appear only in
positive rows, so the fine-tuned model could learn them as shortcuts. The held-out set, written
separately without these templates, is the test of whether it did.

## Checks after the changes (2026-12-18)

- Rows: train 1,280 (640 / 640), dev 320 (160 / 160). Every topic × case-type cell is unchanged
  (train 96/64/40/40/40/40 and dev 24/16/10/10/10/10 per topic). 0 families and 0 templates are
  shared between train and dev.
- Regenerating twice gives byte-identical files.
- Leakage (`data/check_leakage.py`): 0 exact copies and 0 near-duplicates (Jaccard ≥ 0.80) against
  the acceptance tests, Claude's reference tests, the challenges, 9,204 film sentences and the
  practice set. 0 near-duplicates across train and dev. 0 excluded phrases, 0 duplicates within a
  split. The closest practice-set row scores 0.583.
- Meal and time words never contradict each other ("breakfast … last night"), and neither do
  medicine and time words ("evening tablets … this morning"): 0 rows each.
- Unit tests: 15 pass.
