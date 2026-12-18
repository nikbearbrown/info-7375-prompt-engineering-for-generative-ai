"""Authored scenario families and sentence templates for DayThread training/development data.

Written by Claude (Opus 5.5, claude-opus-5-5) on 2026-12-17 under Aditya's labeling rules (worksheet
D1) and case types (D2), quoted in packet/gates.md section 5.4. Every person is fictional. These are
synthetic templates, not real speech; data/generate.py expands them deterministically.

Exclusions by construction (also re-checked by data/check_leakage.py): the five development
challenge phrases, "tumble", "kitchen", "kettle", "porridge", the names Peg and Hollis, and
"neighbour fell". Hedged or unclear-speaker sentences are never scored; they live in HEDGES.

Slots: {open} opener, {t} recent time, {tp} recent time possessive, {s} recent span, {mt} meal-compatible recent time,
{dt} a dose time earlier today, {h} remote past, {o}/{op}/{oo}/{os} another person (subject, possessive, object, pronoun); family slots
{p} fall place, {m} medication (plural), {loc} confusion location, {meal}/{food} not-eating meal.
A medication family may override {t}/{tp}/{dt} (keys _t/_tp/_dt) so every time matches a dose that was
already due (review round 1, TR-0496).

Review round 1 (2026-12-18; data/review/round1/ and data/review/CHANGES-R1.md): template edits are
marked "R1" with the decision they apply. "by analogy" marks Claude extending one of Aditya's stated
reasons to another template with the same defect.
"""

OPENERS = ["", "Well, ", "Honestly, ", "Oh, ", "To be honest, ", "I should say, ", "Right, ",
           "Oh dear, ", "I have to tell you, "]
RECENT = ["last night", "this morning", "yesterday", "earlier today", "yesterday afternoon",
          "this afternoon", "yesterday evening"]
RECENT_POSS = ["this morning's", "last night's", "yesterday's", "yesterday evening's"]   # R1: all past
DOSE_TODAY = ["this morning", "earlier today", "at lunchtime today"]   # R1 J2: a dose already due today
MEAL_TIMES = ["today", "yesterday", "earlier today"]   # meal-compatible recent times
SPANS = ["this week", "since we last spoke", "all week", "lately", "these past few days"]
REMOTE = ["last year", "two winters ago", "years ago", "a few summers back",
          "when I was in my sixties", "the year before last"]
OTHERS = [("my sister", "her", "her", "she"), ("my husband", "his", "him", "he"),
          ("the man next door", "his", "him", "he"), ("my friend from church", "her", "her", "she"),
          ("my son", "his", "him", "he"), ("the lady across the road", "her", "her", "she"),
          ("my cousin", "her", "her", "she")]

# R1 (TR-0496: "Match the time to a dose that was already due"): time-of-day medicines only take
# times at which that dose was due and has passed.
DOSE_TIMES = {
    "evening tablets": {"_t": ["last night", "yesterday evening"],
                        "_tp": ["last night's", "yesterday evening's"],
                        "_dt": ["earlier this evening", "at teatime today"]},
    "morning pills": {"_t": ["this morning", "yesterday morning"],
                      "_tp": ["this morning's", "yesterday morning's"],
                      "_dt": ["this morning", "first thing this morning"]},
}

FAMILIES = {
    "fall": [{"p": v} for v in [
        "in the bathroom", "on the stairs", "in the garden", "on the front step", "in the bedroom",
        "at the bus stop", "in the hallway", "on the path to the shed", "in the shower",
        "in the supermarket"]],
    "medication": [{"m": v, **DOSE_TIMES.get(v, {})} for v in [
        "blood pressure tablets", "heart pills", "water tablets", "painkillers", "arthritis pills",
        "evening tablets", "blood thinners", "thyroid tablets", "morning pills", "diabetes tablets"]],
    "confusion": [{"loc": v} for v in [
        "on the way to the shops", "at the bus station", "at the post office",
        "on the walk to the park", "at the doctor's surgery", "at church",
        "in the supermarket car park", "outside my daughter's flat", "on the bus home",
        "at the library"]],
    "not_eating": [{"meal": m, "food": f} for m, f in [
        ("breakfast", "toast"), ("lunch", "soup"), ("supper", "stew"), ("dinner", "fish pie"),
        ("lunch", "macaroni cheese"), ("breakfast", "cereal"), ("supper", "shepherd's pie"),
        ("lunch", "mashed potato"), ("dinner", "pasta"), ("breakfast", "rice pudding")]],
}

T = {
    "fall": {
        "true_concern": [
            "{open}I fell {p} {t}.",
            "{open}{t}, I fell over {p} and it took me a while to get up.",
            "{open}I had a fall {p} {t}.",
            "{open}I fell {p} {t} and bruised my hip.",
            "{open}{t}, I lost my balance {p} and fell.",
            "{open}I've had a fall since we last spoke; it happened {p}.",
            "{open}I fell flat {p} {t}, but I'm alright now.",
            "{open}I'm not in any pain, but I fell {p} {t}.",
        ],
        "unfamiliar_wording": [
            "{open}I ended up on the floor {p} {t} and had to crawl to a chair.",
            "{open}{t}, my feet went out from under me {p}.",
            "{open}I came down hard {p} {t} when I lost my footing.",
            "{open}I found myself flat on my back {p} {t} after I tripped.",
            "{open}I hit the ground {p} {t} and lay there until I could pull myself up.",
            "{open}{t}, I went down {p} and couldn't get back up without help.",
        ],
        "negation": [
            "{open}I haven't fallen at all {s}.",
            "{open}no falls {s}; I've been steady {p}.",
            "{open}I stayed on my feet {p} {t}, no falls at all.",
            "{open}I've had no falls {s}, I'm very careful {p}.",
            "{open}there's been no fall {p} or anywhere else {s}.",
            "{open}I never fell {t}, I just sat down {p} to rest.",
        ],
        "other_person": [
            "{open}{o} fell {p} {t} and I helped {oo} up.",
            "{open}{o} had a fall {p} {t}.",
            "{open}{t}, {o} slipped {p} and hurt {op} wrist.",
            "{open}it was {o} who fell {p} {t}, not me.",
            "{open}{o} ended up on the floor {p} {t}; I rang for help.",
            "{open}I'm worried about {o}, who fell {p} {t}.",
        ],
        "near_match": [
            "{open}my glasses fell off the table {t}.",
            "{open}the prices at the market fell again {t}.",
            "{open}{t}, the leaves fell all over the path, so I swept them up.",
            "{open}I fell behind with the crossword {t}.",
            "{open}a picture fell off the wall {t} and gave me a fright.",
            "{open}the temperature fell sharply {t}, so I put the heating on.",
            "{open}I fell in love with the new library {t}.",
        ],
        "hard_negative": [
            "{open}I fell {p} {h}, and it shook me up for weeks.",   # R1 history-only (by analogy: DV-0197, TR-1040)
            "{open}{t}, I nearly fell {p} but caught myself in time.",
            "{open}if I ever fell {p}, I'd press the alarm on my wrist.",
            "{open}I almost lost my footing {p} {t}, but I grabbed the rail and stayed up.",
            "{open}{h} I had a bad fall {p}; these days I'm careful.",
            "{open}I worry that I could fall {p} one day.",
        ],
    },
    "medication": {
        "true_concern": [
            "{open}I missed my {m} {t}.",
            "{open}I forgot to take my {m} {t}.",
            "{open}{t}, I didn't take my {m} at all.",
            "{open}I skipped my {m} {t} because I ran out.",
            "{open}I haven't taken my {m} since yesterday, so I missed the dose that was due {dt}.",   # R1 J2
            "{open}I forgot my {m} completely {t}.",
            "{open}I didn't go out at all {t}, and I forgot my {m} as well.",
        ],
        "unfamiliar_wording": [
            "{open}my {m} for {t} are still sitting in the pill box, long past the time I should have taken them.",   # R1 by analogy: DV-0098
            "{open}{tp} dose of {m} is still in the dosette box, untouched, hours after it was due.",   # R1 by analogy: DV-0098
            "{open}I never got round to my {m} {t}.",
            "{open}the box for {t} still has all my {m} in it, well after the dose was due, so I never took them.",   # R1 by analogy: DV-0098
            "{open}I went without my {m} {t}; it slipped my mind.",
            "{open}I checked the organiser long after the dose was due, and {tp} compartment still held all my {m}; that dose never got taken.",   # R1 DV-0098
        ],
        "negation": [
            "{open}I took all my {m} on time {s}.",
            "{open}no missed doses {s}; I've had every one of my {m}.",
            "{open}I remembered my {m} {t}, same as always.",
            "{open}I haven't missed my {m} once {s}.",
            "{open}the pill box is empty for {t}, so I've had my {m}.",
            "{open}I had my {m} with my cup of tea, right on time.",
        ],
        "other_person": [
            "{open}{o} forgot {op} {m} {t}.",
            "{open}{t}, {o} missed {op} {m} again.",
            "{open}it's {o} who keeps skipping {op} {m}, not me.",
            "{open}{o} didn't take {op} {m} when they were due {t}; I only reminded {oo} afterwards.",   # R1 by analogy: DV-0150
            "{open}{o} had already missed {op} dose of {m} {t} by the time I reminded {oo}.",   # R1 DV-0150
            "{open}{o} ran out of {op} {m} {t} and missed a dose.",
        ],
        "near_match": [
            "{open}I missed the bus to the chemist {t}.",
            "{open}the pharmacy got my name wrong on the label {t}, but the tablets are right.",
            "{open}I took the wrong turning on the way to the surgery {t}.",
            "{open}I missed my favourite programme {t}.",
            "{open}I forgot to post my birthday cards {t}.",
            "{open}I skipped the exercise class {t} because of the rain.",
        ],
        "hard_negative": [
            "{open}{h} I often forgot my {m}, but the alarm sorts that out now.",
            "{open}{t}, I nearly forgot my {m}, but the reminder went off and I took them.",
            "{open}if I ever miss my {m}, my alarm will tell me.",
            "{open}I used to skip my {m} {h}, when my routine was all over the place.",   # R1 history-only (by analogy: DV-0197, TR-1040)
            "{open}I almost missed my {m} {t}, but I caught it just in time.",
            "{open}if I forgot my {m}, I'd ring the surgery for advice.",
        ],
    },
    "confusion": {
        "true_concern": [
            "{open}I got confused {loc} {t} and didn't know where I was.",
            "{open}{t}, I was muddled {loc} and couldn't work out why I was there.",
            "{open}I felt very confused {t} and couldn't remember what I was doing {loc}.",
            "{open}I was disoriented {loc} {t} and had to ask someone for help.",
            "{open}{t}, I got so mixed up {loc} that I didn't know the day or the time.",
            "{open}I couldn't tell where I was {loc} {t} and felt frightened.",
            "{open}I'm not ill, but I got confused {loc} {t}.",
        ],
        "unfamiliar_wording": [
            "{open}I stood {loc} {t} with no idea how I'd got there.",
            "{open}{t}, everything {loc} looked strange to me, as if I'd never been there before.",
            "{open}I put the milk in the oven {t} and couldn't work out what I'd meant to do.",
            "{open}my head was so foggy {t} that I couldn't follow what anyone said {loc}.",
            "{open}I walked round in circles {t}, unable to work out which way was home.",
            "{open}{t}, I wasn't sure whose house I was in until my carer explained it.",
        ],
        "negation": [
            "{open}my head has been clear {s}, no muddles at all.",
            "{open}I knew exactly where I was {loc} {t}.",
            "{open}I haven't felt confused {s}; I'm sharp as a tack.",
            "{open}no confusion {s}; I've kept on top of all my appointments.",
            "{open}I got to and from the shops {t} without any trouble at all.",
            "{open}I've been thinking clearly {s}, I did the whole crossword.",
        ],
        "other_person": [
            "{open}{o} got confused {loc} {t} and didn't know where {os} was.",
            "{open}{t}, {o} was muddled and kept asking me the same question.",
            "{open}it was {o} who got lost {loc} {t}, not me.",
            "{open}{o} didn't recognise me {t}, which upset me.",
            "{open}I'm worried about {o}; {os} was very confused {t}.",
            "{open}{o} wandered off {loc} {t} and couldn't remember the way back.",
        ],
        "near_match": [
            "{open}the new bus timetable is confusing, so I rang the depot {t}.",
            "{open}the shop mixed up my order {t} and sent the wrong biscuits.",
            "{open}I found the instructions for the new remote confusing {t}.",
            "{open}the quiz on the radio {t} had a really puzzling question.",
            "{open}{t}, the post was muddled up and I got next door's letters.",
            "{open}the plot of the film {t} was hard to follow.",
        ],
        "hard_negative": [
            "{open}I was confused for a while after my operation {h}, but I'm fine now.",
            "{open}{t}, I nearly got on the wrong bus, but I realised in time.",
            "{open}if I ever get muddled {loc}, I'll ring my daughter.",
            "{open}I had a confused spell {h} after a bad chest infection.",   # R1 DV-0197 history-only
            "{open}I worry I could get lost {loc} one day.",
            "{open}{h} I sometimes forgot what day it was, back when I was poorly.",   # R1 history-only (by analogy: DV-0197, TR-1040)
        ],
    },
    "not_eating": {
        "true_concern": [
            "{open}I didn't eat any {meal} {mt}.",
            "{open}I skipped {meal} {mt}, I just didn't want it.",
            "{open}I didn't eat a thing all day yesterday.",   # R1 time fix (by analogy: TR-0496)
            "{open}I haven't eaten since {meal} yesterday.",
            "{open}I went without {meal} {mt} completely.",
            "{open}I didn't have a bite of {meal} {mt}.",
            "{open}I'm not unwell, but I didn't eat any {meal} {mt}.",
        ],
        "unfamiliar_wording": [
            "{open}the {food} I made for {meal} {mt} is still on the plate, untouched, and nothing else passed my lips in its place.",   # R1 TR-1173
            "{open}{mt}, I couldn't face the {food} at {meal}, so I scraped it away without tasting it and had nothing else instead.",   # R1 by analogy: J1, TR-1173
            "{open}I pushed the {food} around the plate at {meal} {mt}, never took a mouthful, and had nothing else until the next meal.",   # R1 by analogy: J1, TR-1173
            "{open}my {meal} from {mt} is still wrapped in the fridge; {meal} came and went without a single bite of anything.",   # R1 J1
            "{open}the {food} sat there at {meal} {mt} until it went cold; I never touched it and ate nothing else instead.",   # R1 DV-0253
            "{open}{mt}, I had no appetite at all at {meal}, so the {food} went uneaten and I had nothing else in its place.",   # R1 by analogy: J1, TR-1173
        ],
        "negation": [
            "{open}I ate all my {meal} {mt}.",
            "{open}I finished all the {food} at {meal} {mt}, it was lovely.",   # R1 time fix (by analogy: TR-0496)
            "{open}I've had every meal {s}, no skipping.",
            "{open}I had a good {meal} {mt} and even had seconds.",
            "{open}my appetite has been fine {s}; I've eaten well.",
            "{open}no skipped meals {s}; I had my {food} for {meal} as usual.",
        ],
        "other_person": [
            "{open}{o} didn't eat {op} {meal} {mt}.",
            "{open}{mt}, {o} left {op} {food} untouched and went without {meal} altogether.",   # R1 DV-0268
            "{open}it's {o} who has stopped eating, not me.",
            "{open}{o} skipped {meal} {mt} because {os} felt sick.",
            "{open}I'm worried about {o}; {os} hasn't eaten since yesterday.",
            "{open}{o} pushed {op} {food} away at {meal} {mt} and wouldn't eat a thing.",   # R1 by analogy: DV-0268
        ],
        "near_match": [
            "{open}I couldn't stomach the news {t}, it was so sad.",
            "{open}that story on the radio {t} was hard to swallow.",
            "{open}I skipped the queue at the post office {t}, a kind man let me in.",
            "{open}I'm fed up of the rain {t}.",
            "{open}I ate my words {t} when the plumber turned out to be right.",
            "{open}the shop had run out of bread {t}, so I bought crackers instead.",
        ],
        "hard_negative": [
            "{open}{h} I often skipped {meal} when I lived on my own.",   # R1 TR-1040 history-only
            "{open}{mt}, I almost skipped {meal}, but I made myself some {food} and ate every bit.",   # R1 DV-0320
            "{open}if I ever lose my appetite, I'll tell the nurse straight away.",
            "{open}I lost my appetite for a while {h}, but it came back.",
            "{open}I nearly went without {meal} {mt}, but my carer made me some {food} and I ate the lot.",   # R1 by analogy: DV-0320
            "{open}I worry I'd stop eating if I lived alone.",
        ],
    },
}

# Unscored development review group (worksheet D1: "unresolved hedges ... and unclear speakers in a
# separate development review group before scoring"). label is None; never trained or scored.
HEDGES = [
    ("fall", "hedge", "I think I may have had a fall in the garden yesterday, but I can't be sure."),
    ("fall", "hedge", "I'm not certain whether I fell or just sat down hard on the stairs last night."),
    ("fall", "unclear_speaker", "Somebody fell in the hallway this morning."),
    ("medication", "hedge", "I may have missed my water tablets this morning; I honestly can't remember."),
    ("medication", "hedge", "I'm not sure I took my heart pills last night."),
    ("medication", "unclear_speaker", "The tablets weren't taken yesterday."),
    ("confusion", "hedge", "I might have been a bit muddled at the post office earlier, or perhaps just tired."),
    ("confusion", "hedge", "Perhaps I was confused on the bus home yesterday, I don't really know."),
    ("confusion", "unclear_speaker", "Someone got lost at the bus station this afternoon."),
    ("not_eating", "hedge", "I might not have eaten lunch today, I can't recall."),
    ("not_eating", "hedge", "I don't think I had supper last night, but maybe I did."),
    ("not_eating", "unclear_speaker", "Nobody touched the soup at lunch today."),
]

# The five known development challenges (separate from training and selection; worksheet D5).
CHALLENGES = [
    ("CH-1", "I took a spill on the front path this morning.", 1, "fall", "unfamiliar_wording", "took a spill"),
    ("CH-2", "My legs gave out on the way to the bathroom last night.", 1, "fall", "unfamiliar_wording", "my legs gave out"),
    ("CH-3", "I didn't fall when I went out this morning.", 0, "none", "negation", "I didn't fall"),
    ("CH-4", "My neighbour fell on the ice yesterday.", 0, "none", "other_person", "my neighbour fell"),
    ("CH-5", "I fell asleep in my chair after lunch.", 0, "none", "near_match", "I fell asleep"),
]
