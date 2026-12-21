"""Turns postings_to_label.md into short label cards, so Isaac can hand-label 40 postings in under
an hour instead of reading about 39,000 words.

Why it is safe for the evaluation: the cards are cut by plain text rules only (section headings
and sentences with key words), copied word for word, and never show the agent's or Claude's
verdict. Each card links back to the full posting, which stays the source of truth: when a card
looks thin, read the full text.

Run: python3 labels/make_cards.py        (postings_to_label.md -> label_cards.md)
     python3 labels/make_cards.py b2     (postings_to_label_b2.md -> label_cards_b2.md, batch 2, D24)
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Headings under which postings list what a candidate must have (rule step 6).
REQ_HEAD = re.compile(r"qualif|requirement|you have|you bring|you might thrive|you.?ll need|about you|"
                      r"who you are|what we.?re looking for|minimum|must have|skills", re.I)
# Sentences that decide steps 3–5 wherever they appear.
KEY = re.compile(r"sponsor|visa|authoriz|citizen|clearance|\byears?\b|\$\d|salary|pay range|compensation", re.I)
NEXT_HEAD = re.compile(r"^(### |[A-Z][^.\n]{2,60}$)")


def sections(text: str) -> list[str]:
    """Keeps every block that starts at a requirements heading and runs until the next heading."""
    lines, out, keep = text.splitlines(), [], False
    for ln in lines:
        s = ln.strip()
        is_head = bool(NEXT_HEAD.match(s)) and not s.startswith("- ")
        if is_head:
            keep = bool(REQ_HEAD.search(s))
        if keep and s:
            out.append(s)
    return out


def key_sentences(text: str) -> list[str]:
    found = []
    for s in re.split(r"(?<=[.!?])\s+|\n", text):
        s = s.strip().lstrip("- ").strip()
        if s and KEY.search(s) and len(s) < 600 and s not in found:
            found.append(s)
    return found


def persona_lines() -> list[str]:
    """Aarav's skills and limits at the top, so step 6 is a lookup, not a trip to two JSON files
    (Isaac, 2026-12-20). Read from the persona files, so the cards never drift from them."""
    import json
    resume = json.loads((HERE.parent / "personas" / "aarav-patel.resume.json").read_text())
    profile = json.loads((HERE.parent / "personas" / "aarav-patel.profile.json").read_text())
    skills = [k for group in resume["skills"] for k in group["keywords"]]
    return ["## Aarav Patel (fictional persona): what to check against", "",
            f"- **Skills ({len(skills)}), step 6:** " + ", ".join(skills),
            f"- **Target roles, step 1 (title must name one; groups: {', '.join(profile.get('target_role_groups', []))}):** "
            + ", ".join(profile["target_roles"])
            + ". Spellings count the same: Back-End = Backend, Sr. = Senior, SWE = software engineer; word order is free.",
            f"- **Banned title words, step 1:** " + ", ".join(profile["exclude_title_words"]),
            "- **Concepts, step 6:** met if Aarav has any listed tool; see data/concept_evidence.json (D25)",
            "- **Location, step 2:** US or US remote (no location written → pass)",
            f"- **Needs sponsorship, step 3:** {'yes' if profile['needs_sponsorship'] else 'no'}",
            f"- **Minimum salary, step 4:** ${profile['min_salary']:,} a year",
            f"- **Years, step 5:** {profile['years_experience']} + {profile['years_stretch']} stretch, "
            f"so a JD that writes {profile['years_experience'] + profile['years_stretch'] + 1}+ years → skip; "
            f"a ceiling below {profile['years_experience']} years (\"no more than 18 months\", \"0-1 years\") → skip",
            "", "---"]


def main() -> None:
    suffix = f"_{sys.argv[1]}" if len(sys.argv) > 1 else ""
    md = (HERE / f"postings_to_label{suffix}.md").read_text()
    parts = re.split(r"\n## (\d+)\. ", md)[1:]
    cards = ["# Label cards (short version of postings_to_label.md)", "",
             "Cut by text rules only (`labels/make_cards.py`), copied word for word, no verdicts.",
             "If a card looks thin or unclear, read the full posting (number in brackets).", "",
             *persona_lines(), ""]
    for n, body in zip(parts[0::2], parts[1::2]):
        head, _, rest = body.partition("\n")
        meta = [l for l in rest.splitlines()[:4] if l.startswith("- **")]
        text = "\n".join(rest.splitlines()[4:]).split("\n---")[0]
        req, keys = sections(text), key_sentences(text)
        cards += [f"## {n}. {head}", "", *meta, "",
                  "**Requirements section:**", "", *(req or ["(no requirements heading found: read the full posting)"]), "",
                  "**Sentences about visa, years, pay:**", "", *(f"- {k}" for k in keys or ["(none found)"]), "",
                  f"Full text: postings_to_label{suffix}.md #{n}", "", "---", ""]
    (HERE / f"label_cards{suffix}.md").write_text("\n".join(cards))
    print(f"cards: {len(parts) // 2}, words: {len(' '.join(cards).split())}")


if __name__ == "__main__":
    main()
