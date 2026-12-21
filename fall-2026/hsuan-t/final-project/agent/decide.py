"""The decide rules (GATE §4): Isaac's labeling rule (D9, D19) applied by code, never by the model.

Why code decides: Claude reads the JD and returns facts with quotes (agent/extract.py); the keep /
cut call stays in code so anyone can recompute it and the same input always gives the same answer
(D10, D11). Claude never labels a posting apply or skip.

Order inside decide(): the prefilter (board fields: title words, location) runs first, the same
check the loop runs before spending a Claude call. Then the extraction shape and the quote check:
a posting whose extraction can't be trusted goes to Isaac (`needs_isaac`), never apply or skip
(GATE §6). Only then steps 1 (role kind), 3, 4, 5, 6.
"""

from dataclasses import dataclass

from . import concepts
from .extraction import problems
from .location import is_us_or_unknown
from .quote_check import bad_quotes
from .titles import first_match


@dataclass(frozen=True)
class Verdict:
    label: str                      # "apply" | "skip" | "needs_isaac"
    step: int | None                # the step that failed, None for apply / needs_isaac
    missing: tuple[str, ...] = ()   # step 6: the missing Required skills, named on the card
    reason: str = ""


def _skip(step: int, reason: str, missing: tuple[str, ...] = ()) -> Verdict:
    return Verdict("skip", step, missing, f"step {step}: {reason}")


def prefilter(posting, profile: dict) -> Verdict | None:
    """Steps 1-2 on the board's own fields. None = go on to Claude."""
    # Both checks read the title through agent/titles.py (D23), so "Sr." meets the banned word
    # "senior" and "Back-End" meets the target role "backend".
    banned = [w for w in profile.get("exclude_title_words", []) if first_match(posting.title, [w])]
    if banned:
        # D19: a word the profile bans cuts the title; the title is never turned into years.
        return _skip(1, f"title has a word the profile bans: {', '.join(banned)}")
    # D22 (Isaac): strict. The title must name one of the roles the user wrote in target_roles
    # (word order free, as JS3 rule 1b). A role the user did not write is cut, even if the work
    # sounds close: the profile is the user's own statement of what they want.
    targets = profile.get("target_roles", [])
    if not first_match(posting.title, targets):
        return _skip(1, f"title names none of the target roles ({', '.join(targets)}): {posting.title!r}")
    if not is_us_or_unknown(posting.location):
        return _skip(2, f"no US place in the location: {posting.location!r}")
    return None


def _canon(name: str, aliases: dict) -> str:
    """One spelling per skill, so 'Postgres' on a JD meets 'PostgreSQL' on the résumé
    (data/skill_aliases.json: canonical name -> other spellings)."""
    n = name.strip().lower()
    for canonical, others in aliases.items():
        if n == canonical.lower() or n in (o.lower() for o in others):
            return canonical.lower()
    return n


def missing_required(required: list[dict], resume_skills: list[str], aliases: dict) -> tuple[str, ...]:
    have = {_canon(s, aliases) for s in resume_skills}
    out = []
    for item in required:
        # "One of Java, Go or Python" is one requirement, met by any of them (LABELING_RULE step 6).
        names = [item["skill"]] + list(item.get("alternatives") or [])
        # A skill Claude lists twice is one requirement, not two (audit F17): without this, one
        # repeated name plus one real gap reaches the 3 that skips at step 6.
        if not any(_canon(n, aliases) in have for n in names) and item["skill"] not in out:
            out.append(item["skill"])
    return tuple(out)


def missing_concepts(required: list[dict], resume_skills: list[str], aliases: dict,
                     required_tools: list[dict] = ()) -> tuple[str, ...]:
    """D25: a Required concept is met when the résumé has ANY tool the table lists for it. Named on
    the card as "concept: <name>" so Isaac can tell a missing concept from a missing tool.

    D26 (Isaac): no double count. When the JD already requires a tool from the concept's own list
    ("machine learning frameworks such as PyTorch"), that tool is already counted, so the concept
    is not counted again: one requirement is one missing item."""
    have = {_canon(s, aliases) for s in resume_skills}
    asked = {_canon(n, aliases) for item in required_tools
             for n in [item["skill"]] + list(item.get("alternatives") or [])}
    table = concepts.load()
    out = []
    for item in required:
        tools = {_canon(t, aliases) for t in table[item["concept"]]["tools"]}
        if tools & asked:
            continue
        if not tools & have and f"concept: {item['concept']}" not in out:
            out.append(f"concept: {item['concept']}")
    return tuple(out)


def decide(posting, extraction: dict, profile: dict, resume_skills: list[str], aliases: dict) -> Verdict:
    first = prefilter(posting, profile)
    if first:
        return first
    shape = problems(extraction)
    if shape:
        return Verdict("needs_isaac", None, (), "extraction error: " + "; ".join(shape))
    bad = bad_quotes(extraction, posting.content)
    if bad:
        return Verdict("needs_isaac", None, (), "quote not found in the posting: " + " | ".join(bad))

    e = extraction
    if e["role_kind"]["value"] != "engineering":
        return _skip(1, f"not an engineering role: \"{e['role_kind']['quote']}\"")
    if e["no_sponsorship"] and e["no_sponsorship"]["value"]:
        return _skip(3, f"no visa sponsorship: \"{e['no_sponsorship']['quote']}\"")
    if e["salary_max"] and e["salary_max"]["amount"] < profile["min_salary"]:
        return _skip(4, f"top pay {e['salary_max']['amount']:,.0f} < minimum {profile['min_salary']:,}: "
                        f"\"{e['salary_max']['quote']}\"")
    limit = profile["years_experience"] + profile["years_stretch"]
    if e["years_required"] and e["years_required"]["years"] > limit:
        return _skip(5, f"asks {e['years_required']['years']:g} years > {limit:g}: \"{e['years_required']['quote']}\"")
    # D21 (JS3 FILTER v2 A): a ceiling below Aarav's years means the role is for people with less
    # experience; without this, "0-1 years" reads as a requirement of 0 and passes.
    if e["years_cap"] and e["years_cap"]["years"] < profile["years_experience"]:
        return _skip(5, f"caps experience at {e['years_cap']['years']:g} years < {profile['years_experience']:g}: "
                        f"\"{e['years_cap']['quote']}\"")
    missing = (missing_required(e["required_skills"], resume_skills, aliases)
               + missing_concepts(e["required_concepts"], resume_skills, aliases, e["required_skills"]))
    if len(missing) >= 3:                 # D9 threshold, D25: tools and concepts count together
        return _skip(6, f"{len(missing)} Required skills or concepts missing: {', '.join(missing)}", missing)
    note = f" (missing Required: {', '.join(missing)})" if missing else ""
    return Verdict("apply", None, missing, "all six steps pass" + note)
