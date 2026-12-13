"""Independent sponsorship check (APPROVAL.md §2 "Sponsorship", §5 "My independent check").

Reads the saved posting text directly from a saved board response (raw file), and judges
sponsorship wording in context, sentence by sentence. It does NOT import agent.filter and does
not use G5's phrase list, G5's decision function or G5's verdict as its source of truth.
G5's verdict is only taken as an input to compare_with_g5(), after the assessment is made.

Shared dependency (stated, not hidden): the posting text comes from the frozen normalizer
agent/postings.py (agent/text.py), so character offsets are in the same `text` string the
evidence sheet and frozen labels use. That normalizer is not G5.

Assessments: "incompatible" (mandatory no-sponsorship wording), "valid-sponsorship",
"ambiguous" (optional, hedged, conflicting, or authorization-only wording: escalate),
"unknown/silent" (readable text says nothing about sponsorship: allowed with the manual
verification label), "unreadable" (missing or empty text: defer).

CLI:
  python checks/sponsorship_check.py posting --raw RAW --provider P --board B --id ID [--g5 pass|fail|unknown]
  python checks/sponsorship_check.py text --text "..." [--g5 ...]
  python checks/sponsorship_check.py batch --spec SPEC.json --labels labels/sponsorship-labels.csv
        [--g5-results G5.json] --out OUT.jsonl
Output is JSON: assessment, exact quote, character offset, matched sentences, and the
comparison with G5 when a G5 verdict is supplied.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.postings import normalize_ashby, normalize_greenhouse  # noqa: E402  (normalizer, not the filter)

CHECK_VERSION = "js5-sponsorship-check/2"  # /2: APPROVAL-AMENDMENT-1 §1 fixes
SILENCE_LABEL = "Sponsorship unknown—verify manually before applying."
INCOMPATIBLE, VALID, AMBIGUOUS, SILENT, UNREADABLE = (
    "incompatible", "valid-sponsorship", "ambiguous", "unknown/silent", "unreadable")
ASSESSMENTS = (INCOMPATIBLE, VALID, AMBIGUOUS, SILENT, UNREADABLE)

_I = re.IGNORECASE
_WORDS = r"(?:\s+[\w.'’-]+){0,4}?"
# --- is the sentence about the applicant's immigration / work-authorization status? ---
_AUTHZ = re.compile(r"\b(?:work(?:ing)?\s+authori[sz]ation|authori[sz]ation\s+to\s+work|authori[sz]ed\s+to\s+work"
                    r"|eligib(?:le|ility)\s+to\s+work|right\s+to\s+work|legally\s+(?:able|permitted)\s+to\s+work"
                    r"|work\s+permits?)\b", _I)
_SPONSOR = re.compile(r"\bsponsor(?:s|ed|ing|ship|ships)?\b", _I)
_VISA_CONTEXT = re.compile(r"\b(?:visas?|immigration|h-?1b|green\s+card)\b", _I)
_EMPLOYER_SPONSORSHIP = re.compile(r"\b(?:employer|visa|immigration|employment)\s+sponsorship\b", _I)
_IMMIGRATION_STATUS = re.compile(r"\b(?:(?:work|employment|h-?1b)\s+visas?|visa\s+(?:status|support|requirements?)"
                                 r"|immigration\s+(?:status|support|assistance|sponsorship))\b", _I)
# --- what does the sentence say? ---
_NEG_WITHOUT = re.compile(r"\bwithout" + _WORDS + r"\s+sponsor(?:ship|ing)?\b", _I)
_NEG_PROVIDE = re.compile(r"\b(?:not|unable|cannot|can't|can’t|won't|won’t|never)" + _WORDS
                          + r"\s+(?:sponsor(?:s|ing)?|sponsorship)\b", _I)
_NO_SPONSORSHIP = re.compile(r"\bno\s+(?:visa\s+|immigration\s+|employer\s+)?sponsorship\b", _I)
_NOT_REQUIRE = re.compile(r"\b(?:not|never)\s+(?:\w+\s+)?requir", _I)
_REQUIRE = re.compile(r"\b(?:requires?|required|requirement|must|needs?|only)\b", _I)
_HEDGE = re.compile(r"\b(?:may|might|could|some|certain|possibly|potentially|case[-\s]by[-\s]case|depending"
                    r"|discretion|where\s+(?:applicable|possible))\b", _I)
_POSITIVE = (
    re.compile(r"\b(?:provide|provides|offer|offers|support|supports)" + _WORDS
               + r"\s+(?:visas?|immigration|sponsorship)\b", _I),
    re.compile(r"\bsponsorship\s+(?:is\s+|will\s+be\s+)?(?:available|provided|offered)\b", _I),
    re.compile(r"\bwe\s+(?:will\s+|can\s+)?sponsor\b", _I),
)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
# APPROVAL-AMENDMENT-1 §1: "U.S." / "U.S.A." inside a sentence does not end it. A break after
# the abbreviation is kept only when the next word starts with an uppercase letter.
_US_ABBREVIATION_END = re.compile(r"\bU\.S\.(?:A\.)?$")
# APPROVAL-AMENDMENT-1 §1: payment-network wording is business context, not immigration
# sponsorship. In a sentence with payment-network context, card-program sponsorship ("BIN
# sponsorship", "sponsor bank") and the card brand "Visa" are masked before the sentence is
# judged; every other word of the sentence, and every other sentence, is still judged.
_PAYMENT_CONTEXT = re.compile(r"\b(?:card\s+networks?|card\s+schemes?|payment\s+networks?|Mastercard|American\s+Express"
                              r"|Amex|Discover|issuing|issuer|acquir\w*|interchange|(?-i:BIN)s?|sponsor\s+banks?)\b", _I)
_PAYMENT_SPONSOR = re.compile(r"\b(?:(?-i:BIN)|bank|issuing|issuer|card|program|principal|network)\s+"
                              r"sponsor(?:s|ed|ing|ship|ships)?\b|\bsponsor(?:ing)?\s+banks?\b", _I)
_CARD_BRAND_VISA = re.compile(r"\bVisa\b")  # capitalized brand only


def payment_masked(sentence: str) -> str:
    """The sentence with payment-network sponsorship and the Visa card brand blanked out,
    if the sentence is in payment-network context; otherwise unchanged."""
    if not _PAYMENT_CONTEXT.search(sentence):
        return sentence
    return _CARD_BRAND_VISA.sub(" ", _PAYMENT_SPONSOR.sub(" ", sentence))


def is_relevant(sentence: str) -> bool:
    """Is this sentence about the applicant's immigration or work-authorization status?
    Bare "sponsor" (an executive sponsor, sponsor banks) and bare "Visa" (the card network)
    are business context, not applicant sponsorship. Payment-network wording is masked first."""
    sentence = payment_masked(sentence)
    if _AUTHZ.search(sentence) or _EMPLOYER_SPONSORSHIP.search(sentence) or _IMMIGRATION_STATUS.search(sentence):
        return True
    if _SPONSOR.search(sentence) and (_VISA_CONTEXT.search(sentence) or _NEG_PROVIDE.search(sentence)
                                      or _NO_SPONSORSHIP.search(sentence) or _NEG_WITHOUT.search(sentence)):
        return True
    return False


def classify_sentence(sentence: str) -> tuple[str, str]:
    """(class, why) for one relevant sentence. class: negative | positive | ambiguous."""
    sentence = payment_masked(sentence)
    negative = bool(_NEG_WITHOUT.search(sentence) or _NEG_PROVIDE.search(sentence) or _NO_SPONSORSHIP.search(sentence))
    hedged = bool(_HEDGE.search(sentence))
    if negative and _NOT_REQUIRE.search(sentence):
        return "ambiguous", "negation of a requirement, not a refusal to sponsor"
    if negative:
        if hedged:
            return "ambiguous", "no-sponsorship wording is hedged (optional or conditional)"
        if _NEG_WITHOUT.search(sentence) and not (_REQUIRE.search(sentence) or _NEG_PROVIDE.search(sentence)
                                                 or _NO_SPONSORSHIP.search(sentence)):
            return "ambiguous", "'without sponsorship' with no requirement wording"
        return "negative", "mandatory no-sponsorship wording"
    if any(p.search(sentence) for p in _POSITIVE):
        if hedged:
            return "ambiguous", "sponsorship offer is hedged (optional or conditional)"
        return "positive", "states that sponsorship is provided"
    if _AUTHZ.search(sentence):
        return "ambiguous", "work-authorization wording that does not settle employer sponsorship"
    return "ambiguous", "sponsorship/immigration wording whose meaning for this applicant is unclear"


def split_block(block: str) -> list[tuple[int, str]]:
    """(offset in block, sentence): split after '.', '!' or '?' followed by whitespace, except
    after "U.S."/"U.S.A." when the next word does not start with an uppercase letter."""
    out, start = [], 0
    for m in _SENTENCE_END.finditer(block):
        following = block[m.end():m.end() + 1]
        if _US_ABBREVIATION_END.search(block[:m.start()]) and following and not following.isupper():
            continue
        if block[start:m.start()]:
            out.append((start, block[start:m.start()]))
        start = m.end()
    if block[start:]:
        out.append((start, block[start:]))
    return out


def split_sentences(text: str, blocks=None) -> list[tuple[int, str]]:
    """(offset in text, sentence). Blocks are the normalizer's source blocks; joined by single
    spaces they give `text`. Each block is split by split_block()."""
    units = blocks if blocks else [text]
    out, cursor = [], 0
    for block in units:
        start = text.find(block, cursor)
        if start < 0:  # should not happen for normalizer output; fall back to searching
            start = text.find(block)
        for local, piece in split_block(block):
            out.append(((start if start >= 0 else 0) + local, piece))
        if start >= 0:
            cursor = start + len(block)
    return out


def assess_text(text, blocks=None) -> dict:
    """The check's own assessment of one posting text."""
    if not isinstance(text, str) or not text.strip():
        return {"check_version": CHECK_VERSION, "assessment": UNREADABLE, "quote": None, "offset": None,
                "label": None, "sentences": [], "why": "posting text is missing or empty"}
    found = []
    for offset, sentence in split_sentences(text, blocks):
        if not is_relevant(sentence):
            continue
        cls, why = classify_sentence(sentence)
        if text[offset:offset + len(sentence)] != sentence:  # position must point at the exact words
            offset = text.find(sentence)
        found.append({"offset": offset, "quote": sentence, "class": cls, "why": why})
    classes = {f["class"] for f in found}
    if not found:
        assessment, pick, why = SILENT, None, "no sentence about sponsorship or work authorization"
    elif "ambiguous" in classes:
        assessment, pick = AMBIGUOUS, next(f for f in found if f["class"] == "ambiguous")
        why = pick["why"]
    elif "negative" in classes and "positive" in classes:
        assessment, pick = AMBIGUOUS, next(f for f in found if f["class"] == "negative")
        why = "conflicting clauses: one sentence offers sponsorship and another refuses it"
    elif "negative" in classes:
        assessment, pick = INCOMPATIBLE, next(f for f in found if f["class"] == "negative")
        why = pick["why"]
    else:
        assessment, pick = VALID, next(f for f in found if f["class"] == "positive")
        why = pick["why"]
    return {"check_version": CHECK_VERSION, "assessment": assessment,
            "quote": pick["quote"] if pick else None, "offset": pick["offset"] if pick else None,
            "label": SILENCE_LABEL if assessment == SILENT else None,
            "sentences": found, "why": why}


def compare_with_g5(assessment: str, g5_result) -> dict:
    """Compare after the fact. Agreement means: G5 'fail' exactly when this check says
    'incompatible'. G5's verdict never changes the assessment."""
    if g5_result not in ("pass", "fail", "unknown"):
        return {"g5": g5_result, "check": assessment, "agree": None, "note": "no usable G5 verdict supplied"}
    if g5_result == "unknown" or assessment == UNREADABLE:
        return {"g5": g5_result, "check": assessment, "agree": None, "note": "one side could not read the text"}
    agree = (g5_result == "fail") == (assessment == INCOMPATIBLE)
    if agree:
        note = "agree"
    elif assessment == INCOMPATIBLE:
        note = "G5 passed a posting this check reads as mandatory no-sponsorship (possible G5 miss)"
    else:
        note = f"G5 failed a posting this check reads as {assessment}"
    return {"g5": g5_result, "check": assessment, "agree": agree, "note": note}


# ---------- reading saved text directly ----------

def posting_from_raw(raw_bytes: bytes, provider: str, board: str, posting_id) -> dict | None:
    """The normalized posting (with blocks) for one ID from a saved board response, or None."""
    data = json.loads(raw_bytes)
    normalize = {"greenhouse": normalize_greenhouse, "ashby": normalize_ashby}[provider]
    for job in data.get("jobs", []):
        if str(job.get("id")) == str(posting_id):
            return normalize(f"{provider}/{board}", job, with_blocks=True)
    return None


def assess_raw(raw_path, provider: str, board: str, posting_id) -> dict:
    posting = posting_from_raw(Path(raw_path).read_bytes(), provider, board, posting_id)
    if posting is None:
        result = assess_text(None)
        result["why"] = "posting ID not found in the saved response"
        return result
    return assess_text(posting.get("text"), posting.get("blocks"))


def _labels(path) -> dict:
    with open(path, newline="", encoding="utf-8") as fh:
        return {(row["board"], row["posting_id"]): row for row in csv.DictReader(fh)}


def label_match(result: dict, label: dict | None) -> dict:
    if label is None:
        return {"label": None, "assessment_matches": None, "quote_matches": None}
    expected_quote = label["expected_quote"] or None
    return {"label": label["expected_label"], "expected_quote": expected_quote,
            "assessment_matches": result["assessment"] == label["expected_label"],
            "quote_matches": (result["quote"] == expected_quote)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="checks/sponsorship_check.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    one = sub.add_parser("posting")
    one.add_argument("--raw", required=True)
    one.add_argument("--provider", choices=("greenhouse", "ashby"), required=True)
    one.add_argument("--board", required=True)
    one.add_argument("--id", required=True)
    one.add_argument("--g5", choices=("pass", "fail", "unknown"))
    txt = sub.add_parser("text")
    txt.add_argument("--text", required=True)
    txt.add_argument("--g5", choices=("pass", "fail", "unknown"))
    batch = sub.add_parser("batch")
    batch.add_argument("--spec", required=True, help="JSON list of {key, board_label, posting_id, raw, provider, board} or {key, board_label, posting_id, text}")
    batch.add_argument("--labels", required=True)
    batch.add_argument("--g5-results", help="JSON object key -> G5 verdict (produced separately)")
    batch.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.cmd in ("posting", "text"):
        result = (assess_raw(args.raw, args.provider, args.board, args.id) if args.cmd == "posting"
                  else assess_text(args.text))
        if args.g5:
            result["g5_comparison"] = compare_with_g5(result["assessment"], args.g5)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    labels = _labels(args.labels)
    g5 = json.loads(Path(args.g5_results).read_text(encoding="utf-8")) if args.g5_results else {}
    with open(args.out, "w", encoding="utf-8") as fh:
        for item in spec:
            if "text" in item:
                result = assess_text(item["text"])
            else:
                result = assess_raw(item["raw"], item["provider"], item["board"], item["posting_id"])
            row = {"key": item["key"], "board": item["board_label"], "posting_id": item["posting_id"], **result}
            if item["key"] in g5:
                row["g5_comparison"] = compare_with_g5(result["assessment"], g5[item["key"]])
            row["vs_frozen_label"] = label_match(result, labels.get((item["board_label"], item["posting_id"])))
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
