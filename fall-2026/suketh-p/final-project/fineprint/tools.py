"""The action menu and reply parsing (DESIGN.md 5.3; Phase 2 plan, Task 1).

Each turn Claude answers with JSON, {"actions": [...]}, each action one of the menu's five kinds:
record, abstain, lookup, escalate or finish. The shapes are INTERFACE.md's ("The shapes").

- parse_reply only unwraps the list. It salvages nothing from prose: a reply that is not exactly
  that JSON raises ReplyError, and the loop counts it as a bad reply (two in a row end the posting
  with model-error, fineprint/loop.py).
- shape_problems checks one action against its kind's shape and returns one line per problem,
  each starting "malformed:". It never raises, whatever the action holds. A kind outside the menu
  is not a shape problem: the action policy refuses it (fineprint/policy.py, rule unknown-action).

What these say goes into the next prompt, and a replay must send the same prompts on every Python
(review fix 5, 2026-12-13). So a reply that is not valid JSON gets one fixed text, NOT_JSON, never
the parser's words, which differ between Python versions (ReplyError.detail keeps them for the
trace); a reply holding a lone surrogate, which no UTF-8 prompt or file can hold, is not valid JSON
either; and a reply's words are quoted back as JSON (quoted), never by repr(), whose escapes follow
the Unicode version each Python ships with.

Nothing here checks a quote against the posting (fineprint/checks.py) or compares anything with
Alex's background (fineprint/decide.py). Every value Claude may give is listed in VALUE_KEYS; a
key the menu does not have (for example "meets" or "outcome") is malformed, so nothing in a reply
can carry a verdict."""

import datetime as dt
import json
import math
import re

from jobwatch.evidence import CANNOT_TELL_SPONSORSHIP

# The student's rule 1, in its order.
CATEGORIES = ("experience", "education", "graduation_window", "work_authorization", "citizenship", "clearance",
              "sponsorship", "location", "start_date")
STRENGTHS = ("required", "preferred", "either_or", "not_stated")
ACTIONS = ("record", "abstain", "lookup", "escalate", "finish")
SOURCE_FIELDS = ("title", "location", "description")

# The two fixed abstention reasons (INTERFACE.md); any other reason means the wording is unclear.
NOT_STATED = "not stated"
ABSTAIN_REASONS = (NOT_STATED, CANNOT_TELL_SPONSORSHIP)

DEGREES = ("BS", "MS", "PhD")
BASES = ("full-time", "any", "unclear")

# What a value may be: a tuple lists the allowed values; a string names a kind of value.
NUMBER = "a number"
TEXT = "text"
BOOLEAN = "true or false"
MONTH_OR_NULL = "YYYY-MM or null"
DATE_OR_MONTH = "YYYY-MM-DD or YYYY-MM"

# INTERFACE.md's value table: category -> allowed keys and values.
VALUE_KEYS = {
    "experience": {"years": NUMBER, "basis": BASES, "field": TEXT},
    "education": {"degree": DEGREES, "field": TEXT, "or_equivalent": BOOLEAN},
    "graduation_window": {"earliest": MONTH_OR_NULL, "latest": MONTH_OR_NULL},
    "work_authorization": {"requires": ("us_work_authorization",)},
    "citizenship": {"requires": ("us_citizen", "us_citizen_or_permanent_resident")},
    "clearance": {"requires": ("active", "able_to_obtain")},
    "sponsorship": {"policy": ("none_now_or_future", "none_at_hire", "offered")},
    "location": {"country": ("US", "non-US", None), "setting": ("onsite", "hybrid", "remote", None)},
    "start_date": {"date": DATE_OR_MONTH, "fixed": BOOLEAN},
}

# Keys a record's value must have (the plan, Task 1); location's and the graduation window's keys
# may be null but not missing. A required or preferred experience record needs years or a field:
# until fp-3 (2026-12-14, the student's "Build it") it needed years, so a line asking for a kind of
# experience with no number could only be abstained on (eval/DEV-2.md, L06).
REQUIRED_VALUE_KEYS = {
    "work_authorization": ("requires",),
    "citizenship": ("requires",),
    "clearance": ("requires",),
    "sponsorship": ("policy",),
    "location": ("country", "setting"),
    "graduation_window": ("earliest", "latest"),
    "start_date": ("date", "fixed"),
}
YEARS_NEEDED_FOR = ("required", "preferred")         # the strengths whose experience value needs one of:
EXPERIENCE_NEEDS_ONE_OF = ("years", "field")

# An either_or path may hold any of these (INTERFACE.md).
PATH_KEYS = {"degree": DEGREES, "field": TEXT, "years": NUMBER, "basis": BASES}

ACTION_KEYS = {
    "record": ("kind", "category", "claim", "quote", "source_field", "strength", "alternatives", "value"),
    "abstain": ("kind", "category", "reason"),
    "lookup": ("kind", "url"),
    "escalate": ("kind", "reason"),
    "finish": ("kind",),
}

_MONTH = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


NOT_JSON = "the reply is not valid JSON"


class ReplyError(ValueError):
    """A reply that is not the JSON object {"actions": [...]}. Its text is fixed words, the same on
    every Python; `detail` keeps the parser's own words, for the trace only."""

    def __init__(self, message, detail=None):
        super().__init__(message)
        self.detail = detail


def quoted(value, limit=60):
    """A reply's value as code quotes it back: JSON, cut to `limit` characters (None: whole)."""
    text = json.dumps(value, ensure_ascii=False, default=str)
    return text if limit is None or len(text) <= limit else text[:limit - 3] + "..."


def _refuse_constant(name):
    raise ValueError(f"{name} is not a JSON value")


def parse_reply(text):
    """The `actions` list of a reply {"actions": [...]}. Raises ReplyError for anything else."""
    if not isinstance(text, str):
        raise ReplyError("the reply is not text")
    try:
        data = json.loads(text, parse_constant=_refuse_constant)
    except (ValueError, RecursionError) as error:
        raise ReplyError(NOT_JSON, detail=f"{type(error).__name__}: {error}") from None
    try:
        json.dumps(data, ensure_ascii=False).encode("utf-8")
    except (UnicodeEncodeError, RecursionError, ValueError):
        raise ReplyError(NOT_JSON, detail="a string in it holds a lone surrogate, which is not Unicode text") from None
    if not isinstance(data, dict):
        raise ReplyError('the reply is JSON but not an object of the form {"actions": [...]}')
    actions = data.get("actions")
    if not isinstance(actions, list):
        raise ReplyError('the reply\'s "actions" is missing or not a list')
    return actions


def _type(value):
    if value is None:
        return "null"
    return {bool: "true or false", int: "a number", float: "a number", str: "text", list: "a list",
            dict: "an object"}.get(type(value), type(value).__name__)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def _is_text(value):
    return isinstance(value, str) and bool(value.strip())


def _is_date(value):
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        return False
    try:
        dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _allowed(spec, value):
    """True when `value` is allowed by `spec` (a tuple of values, or the name of a kind of value)."""
    if isinstance(spec, tuple):
        return (value is None or isinstance(value, str)) and value in spec
    if spec == NUMBER:
        return _is_number(value)
    if spec == TEXT:
        return _is_text(value)
    if spec == BOOLEAN:
        return isinstance(value, bool)
    if spec == MONTH_OR_NULL:
        return value is None or (isinstance(value, str) and bool(_MONTH.fullmatch(value)))
    if spec == DATE_OR_MONTH:
        return isinstance(value, str) and (bool(_MONTH.fullmatch(value)) or _is_date(value))
    raise AssertionError(f"unknown value kind {spec!r}")


def _spec_words(spec):
    if isinstance(spec, tuple):
        return " or ".join(quoted(v) for v in spec)
    return spec


def _value_problems(where, keys, value):
    problems = []
    for key, given in value.items():
        if key not in keys:
            problems.append(f"malformed: {where} has no key {quoted(key)}; its keys are {', '.join(keys)}")
        elif not _allowed(keys[key], given):
            problems.append(f"malformed: {where} {quoted(key)} must be {_spec_words(keys[key])}, not {quoted(given)}")
    return problems


def _record_problems(action):
    problems = []
    category = action.get("category")
    known_category = isinstance(category, str) and category in CATEGORIES
    if "category" in action and not known_category:
        problems.append(f"malformed: unknown category {quoted(category)}; the categories are {', '.join(CATEGORIES)}")
    for key in ("claim", "quote"):
        if key in action and not _is_text(action[key]):
            problems.append(f"malformed: {key} must be non-empty text, not {_type(action[key])}")
    if "source_field" in action and action["source_field"] not in SOURCE_FIELDS:
        problems.append(f"malformed: source_field {quoted(action['source_field'])} is not one of "
                        f"{', '.join(SOURCE_FIELDS)}")
    strength = action.get("strength")
    if "strength" in action and not (isinstance(strength, str) and strength in STRENGTHS):
        problems.append(f"malformed: strength {quoted(strength)} is not one of {', '.join(STRENGTHS)}")
    either_or = strength == "either_or"

    if "alternatives" in action:
        paths = action["alternatives"]
        if not isinstance(paths, list):
            problems.append(f"malformed: alternatives must be a list, not {_type(paths)}")
        elif either_or:
            if len(paths) < 2:
                problems.append("malformed: an either_or record needs at least 2 paths in alternatives")
            for n, path in enumerate(paths, start=1):
                if not isinstance(path, dict) or not path:
                    problems.append(f"malformed: alternatives path {n} must be a non-empty object with any of "
                                    f"the keys {', '.join(PATH_KEYS)}")
                else:
                    problems += _value_problems(f"alternatives path {n}", PATH_KEYS, path)
        elif paths:
            problems.append(f"malformed: alternatives is for either_or records; a {strength} record has "
                            f"alternatives []")

    if "value" in action:
        value = action["value"]
        if not isinstance(value, dict):
            problems.append(f"malformed: value must be an object, not {_type(value)}")
        elif either_or:
            if value:
                problems.append("malformed: an either_or record keeps its keys in alternatives; its value is {}")
        elif known_category:
            problems += _value_problems(f"the {category} value", VALUE_KEYS[category], value)
            needed = REQUIRED_VALUE_KEYS.get(category, ())
            if (category == "experience" and strength in YEARS_NEEDED_FOR
                    and not any(key in value for key in EXPERIENCE_NEEDS_ONE_OF)):
                problems.append(f"malformed: the experience value needs "
                                f"{' or '.join(quoted(key) for key in EXPERIENCE_NEEDS_ONE_OF)}")
            for key in needed:
                if key not in value:
                    problems.append(f"malformed: the {category} value needs {quoted(key)}")
    return problems


def shape_problems(action):
    """[] when the action matches its kind's shape; otherwise one 'malformed: ...' line per problem."""
    if not isinstance(action, dict):
        return [f"malformed: an action is a JSON object, not {_type(action)}"]
    kind = action.get("kind")
    if not isinstance(kind, str) or kind not in ACTIONS:
        return []                              # outside the menu: the action policy refuses it
    allowed = ACTION_KEYS[kind]
    problems = [f"malformed: a {kind} action has no key {quoted(key)}; its keys are {', '.join(allowed)}"
                for key in action if key not in allowed]
    problems += [f"malformed: a {kind} action needs {quoted(key)}" for key in allowed if key not in action]
    if kind == "record":
        problems += _record_problems(action)
    elif kind == "abstain":
        category = action.get("category")
        if "category" in action and not (isinstance(category, str) and category in CATEGORIES):
            problems.append(f"malformed: unknown category {quoted(category)}; the categories are "
                            f"{', '.join(CATEGORIES)}")
        if "reason" in action and not _is_text(action["reason"]):
            problems.append(f"malformed: reason must be non-empty text, not {_type(action['reason'])}")
    elif kind == "lookup":
        if "url" in action and not _is_text(action["url"]):
            problems.append(f"malformed: url must be text, not {_type(action['url'])}")
    elif kind == "escalate":
        if "reason" in action and not _is_text(action["reason"]):
            problems.append(f"malformed: reason must be non-empty text, not {_type(action['reason'])}")
    return problems
