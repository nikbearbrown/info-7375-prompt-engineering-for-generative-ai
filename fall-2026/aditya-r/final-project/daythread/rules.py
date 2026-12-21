"""Deterministic sentence splitting, concern routing and suppression rules for DayThread.

Claude's specification (Opus 5.5, 2026-12-18), implementing Aditya's D1 labeling rules and his H3
condition that rule results are recorded separately from the model. Standard library only.

How the rules are used (api.run_checks):
- The model decides whether a sentence is flagged. Rules never create a concern: a sentence the
  model does not flag is "no_concern" whatever the rules say, so a model miss stays visible
  ("A rule rescue is not a model hit"; P-01).
- A flagged sentence is suppressed ("no_concern") when a suppression rule fires. Each fired rule
  adds a reason. The model's own score and flag stay in the row, so a suppressed false alert is
  reported as a rule correction, not hidden.
- A flagged, unsuppressed sentence is routed to one concern type by `route`. If no concern
  vocabulary is present it becomes "needs_review" (visible, never silently dropped).

Suppression rules (D1: label 0 for a denial, another person's event, remote history, a near miss,
a hypothetical, "fell asleep" or "fell behind"):
  negation        the concern itself is denied ("I didn't fall", "I took all my tablets")
  other_person    another person is the subject of the concern ("my neighbour fell")
  other_sense     the concern word has an unrelated meaning ("fell asleep", "the leaves fell")
  remote_history  only a remote past time is given ("last year", "years ago"), no recent one
  hypothetical    a conditional or worry ("if I ever fell", "I worry I could fall")
  near_miss       the event did not happen ("I nearly fell but caught myself")
A negated action that IS the concern is not a denial ("I didn't take my tablets", "I didn't
eat"), and an unrelated denial does not suppress a clear positive ("I'm not in any pain, but I
fell") because each negation pattern must sit next to the concern words.

Known limits: English only; word patterns, not parsing; one concern type per sentence; sentence
splitting is punctuation-based with a short abbreviation list.
"""

from __future__ import annotations

import re
import unicodedata

CONCERNS = ("fall", "medication", "confusion", "not_eating")
RULE_NAMES = ("negation", "other_person", "other_sense", "remote_history", "hypothetical",
              "near_miss")

_ABBREV = ("mr", "mrs", "ms", "dr", "st", "prof", "no")


def split_sentences(text: str) -> list[tuple[int, int, str]]:
    """Half-open spans of the sentences in `text`, exactly as stored (no normalisation)."""
    out, start, i, n = [], 0, 0, len(text)
    while i < n:
        if text[i] in ".!?":
            j = i
            while j + 1 < n and text[j + 1] in ".!?\"'”’)":
                j += 1
            word = re.search(r"([A-Za-z]+)$", text[start:i])
            is_abbrev = text[i] == "." and word and word.group(1).lower() in _ABBREV
            if (j + 1 == n or text[j + 1].isspace()) and not is_abbrev:
                out.append((start, j + 1))
                start = j + 1
            i = j + 1
        else:
            i += 1
    if start < n:
        out.append((start, n))
    spans = []
    for a, b in out:
        while a < b and text[a].isspace():
            a += 1
        while b > a and text[b - 1].isspace():
            b -= 1
        if a < b:
            spans.append((a, b, text[a:b]))
    return spans


def _norm(text: str) -> str:
    t = unicodedata.normalize("NFKC", text)
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", t.casefold()).strip()


def _rx(p: str) -> re.Pattern:
    return re.compile(r"(?<![a-z0-9'])(?:" + p + r")(?![a-z0-9'])")


NEG = r"(?:didn't|did not|don't|do not|haven't|have not|hasn't|has not|wasn't|was not|weren't|never|not|no)"
W = r"(?:[a-z']+ ){0,2}"           # up to two intervening words
MED = (r"(?:tablets?|pills?|medication|medicines?|meds|doses?|prescription|inhaler|insulin|"
       r"painkillers|blood thinners|drops)")
MEAL = r"(?:breakfast|lunch|dinner|supper|tea|meals?|food|anything|something)"
EATEN = r"(?:breakfast|lunch|dinner|supper|meals?|seconds|toast|soup|stew|pie|cereal|pasta|pudding)"
PERSON = (r"(?:neighbou?rs?|sister|brother|husband|wife|partner|son|daughter|friend|cousin|"
          r"mother|mum|mom|father|dad|aunt|uncle|grandson|granddaughter|grandchild|nephew|niece|"
          r"carer|man|woman|lady|gentleman|gent|fellow|chap|resident|patient|people|folks?|"
          r"he|she|they)")
RECENT = (r"(?:today|tonight|last night|yesterday|this (?:morning|afternoon|evening|week)|"
          r"earlier|just now|since we (?:last )?spoke|lately|recently|these past few days|"
          r"all week)")
REMOTE = (r"(?:last year|years ago|(?:a|one|two|three|four|five|several|a few|many) "
          r"(?:winters?|summers?|years?|months?) (?:ago|back)|the year before last|"
          r"when i was (?:in my \w+|younger|young|a girl|a boy|a child|small)|used to|back when|"
          r"as a (?:child|girl|boy)|in my (?:twenties|thirties|forties|fifties|sixties))")

# Concern vocabulary used for routing (which concern a flagged sentence is about).
ROUTE = {
    "fall": [r"fell", r"falls?", r"fallen", r"falling", r"tumbled?", r"tumbles", r"spill",
             r"slipped", r"tripped", r"stumbled", r"lost my (?:balance|footing)",
             r"on the (?:floor|ground)", r"hit the (?:floor|ground)", r"went down",
             r"came down hard", r"gave (?:out|way)", r"went out from under me",
             r"flat on my (?:back|face)", r"couldn't get (?:back )?up"],
    "medication": [MED, r"dosette", r"pill ?box", r"organiser", r"organizer", r"blister pack"],
    "confusion": [r"confused", r"confusion", r"confusing", r"muddled", r"disoriented",
                  r"disorientated", r"mixed up", r"lost", r"didn't know where",
                  r"no idea (?:how|where|what)", r"foggy", r"couldn't (?:work out|tell|follow)",
                  r"couldn't remember", r"unable to (?:work out|tell|remember|find)", r"which way",
                  r"forgot (?:what day|where|who)", r"looked strange",
                  r"whose house", r"wandered", r"wrong (?:bus|house|door|day)"],
    "not_eating": [r"eat", r"ate", r"eaten", r"eating", MEAL, r"appetite", r"hungry",
                   r"bite", r"mouthful", r"plate", r"stomach", r"uneaten", r"untouched",
                   r"toast", r"soup", r"stew", r"pie", r"cereal", r"pasta", r"pudding"],
}
_ROUTE = {c: [_rx(p) for p in ps] for c, ps in ROUTE.items()}

_RULES: dict[str, list[tuple[str, re.Pattern]]] = {
    "negation": [(n, _rx(p)) for n, p in [
        ("fall denied", NEG + r" " + W + r"(?:fall|fallen|fell|falls)"),
        ("no falls", r"no (?:falls?|tumbles?)"),
        ("stayed on my feet", r"stayed on my feet|kept my (?:balance|footing)"),
        ("just sat down", r"just sat down"),
        ("confusion denied", NEG + r" " + W + r"(?:confused|confusion|muddled|disoriented|disorientated|mixed up|lost)"),
        ("clear head", r"(?:head|mind) (?:has been|is|was|felt) (?:clear|sharp)|thinking clearly|"
                       r"sharp as a tack|knew exactly where|without any trouble|no muddles?"),
        ("dose taken", r"(?<!n't )(?<!not )(?<!never )(?:took|remembered|had|have taken|'ve taken|'ve had) "
                       r"(?:all |every one of |each of )?(?:my |the )?(?:[a-z']+ ){0,2}" + MED),
        ("no missed doses", r"(?:haven't|have not|never|not once) (?:missed|forgotten|skipped)|"
                            r"no (?:missed|skipped|forgotten) (?:doses?|tablets?|pills?)|"
                            r"pill ?box is empty"),
        ("meal eaten", r"(?<!n't )(?<!not )(?<!never )(?:ate|eaten|finished|enjoyed|had) "
                       r"(?:all |every bit of |the lot of |a good |a big |a lovely |some |my |the |a )*"
                       r"(?:[a-z']+ ){0,2}" + EATEN),
        ("ate well", r"(?:appetite|eating) (?:has been|is|was) (?:fine|good|great|normal)|eaten well|"
                     r"ate (?:every bit|the lot|well)|no skipp(?:ed|ing) meals?|every meal|no skipping"),
    ]],
    "other_person": [(n, _rx(p)) for n, p in [
        ("person subject", r"(?:my|our|the|a|his|her|their) (?:[a-z']+ ){0,2}" + PERSON +
                           r" (?:(?!i )[a-z']+ ){0,4}(?:fell|fallen|had a fall|slipped|tripped|missed|"
                           r"forgot|skipped|didn't take|hasn't taken|ran out|got confused|was confused|ended up on the (?:floor|ground)|"
                           r"went down|hit the (?:floor|ground)|lost (?:his|her|their) (?:balance|footing)|"
                           r"(?:was|got|is) (?:very )?(?:confused|muddled|lost)|got lost|wandered|"
                           r"didn't recognise|didn't eat|hasn't eaten|stopped eating|wouldn't eat|"
                           r"left (?:his|her|their)|pushed (?:his|her|their)|keeps? (?:skipping|forgetting))"),
        ("pronoun subject", r"(?:^|, |; |and |but |who |that )(?:he|she|they) (?:[a-z']+ ){0,2}(?:fell|had a fall|"
                            r"missed|forgot|skipped|didn't take|got confused|was confused|got lost|"
                            r"didn't eat|hasn't eaten|stopped eating)"),
        ("it was someone else", r"it (?:was|is|'s) (?:my |the |a )?(?:[a-z']+ ){0,2}" + PERSON + r" who"),
        ("not me", r"not me"),
        ("worried about someone", r"worried about (?:my |the |our )(?:[a-z']+ ){0,2}" + PERSON),
    ]],
    "other_sense": [(n, _rx(p)) for n, p in [
        ("fell asleep/behind/in love", r"fell (?:asleep|behind|in love|silent|quiet|ill|for)"),
        ("thing fell", r"(?:the|my|a|some) (?:[a-z']+ ){0,2}(?!(?:i|we|you|he|she|they|and|then|but|so|or|just|nearly|almost|also|neighbou?r|sister|brother|husband|wife|son|"
                       r"daughter|friend|cousin|mother|mum|father|dad|man|woman|lady|carer)\b)"
                       r"(?:[a-z']+) (?:fell|dropped|tumbled)"),
        ("prices/temperature fell", r"(?:prices?|temperature|shares?|rain|snow|leaves|night) (?:[a-z']+ )?fell"),
        ("missed an event", r"(?:missed|skipped) (?:the |my |a )?(?:[a-z']+ )?(?:bus|train|programme|program|show|"
                            r"class|queue|appointment|call|post|match|service)"),
        ("forgot an errand", r"forgot (?:to (?:post|buy|ring|call|send|bring)|my (?:keys|glasses|umbrella|purse|bag))"),
        ("confusing thing", r"(?:instructions|timetable|plot|question|form|letter|bill|film|programme|story|"
                            r"puzzle|crossword|remote|post|order|labels?) (?:[a-z']+ ){0,3}(?:confusing|puzzling|muddled|mixed up|hard to follow)|"
                            r"(?:found|find) (?:the |it )(?:[a-z']+ ){0,3}confusing|mixed up (?:my|the) (?:order|post|letters)"),
        ("idiom", r"couldn't stomach the|hard to swallow|ate my words|fed up|wrong turning|"
                  r"run out of (?:bread|milk)|had run out of (?:bread|milk)"),
    ]],
    "remote_history": [("remote time only", _rx(REMOTE))],
    "hypothetical": [(n, _rx(p)) for n, p in [
        ("conditional", r"^(?:[a-z']+, )*if|if i(?: ever)?|in case i|should i ever|what if"),
        ("worry", r"i (?:worry|am worried|'m worried|fear|'m afraid) (?:that )?(?:i|i'd|i'll)(?: (?:could|might|would|will))?"),
        ("future", r"(?:could|might|may) (?:fall|forget|get (?:lost|confused|muddled)|stop eating)(?: one day)?"),
    ]],
    "near_miss": [(n, _rx(p)) for n, p in [
        ("nearly/almost", r"(?:nearly|almost|very nearly) (?:[a-z']+ ){0,2}(?:fell|fall|tripped|slipped|lost|missed|forgot|"
                          r"skipped|went without|got on|lost my)"),
        ("caught in time", r"caught (?:myself|it) (?:in time|just in time)|realised in time|grabbed the (?:rail|banister)|"
                           r"reminder went off"),
    ]],
}


def evaluate(sentence: str) -> tuple[dict[str, bool], tuple[str, ...]]:
    """All rule results (name -> fired) and the reasons of the rules that fired, in fixed order."""
    t = _norm(sentence)
    results, reasons = {}, []
    for name in RULE_NAMES:
        hit = None
        if name == "remote_history":
            if _rx(REMOTE).search(t) and not _rx(RECENT).search(t):
                hit = "remote time only"
        else:
            for label, rx in _RULES[name]:
                if rx.search(t):
                    hit = label
                    break
        results[name] = hit is not None
        if hit:
            reasons.append(f"{name}: {hit}")
    return results, tuple(reasons)


_IDIOMS = re.compile(r"slipped (?:my|her|his) mind|fell (?:asleep|behind|in love)")


def route(sentence: str) -> str | None:
    """The concern type a flagged sentence is about, or None when no concern vocabulary appears.
    The concern with the most matching patterns wins; ties follow CONCERNS order. Idioms that
    borrow a concern word ("it slipped my mind") are removed first."""
    t = _IDIOMS.sub(" ", _norm(sentence))
    best, best_n = None, 0
    for c in CONCERNS:
        n = sum(1 for rx in _ROUTE[c] if rx.search(t))
        if n > best_n:
            best, best_n = c, n
    return best
