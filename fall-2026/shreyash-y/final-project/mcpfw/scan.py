"""Checking a tool's definition for instructions aimed at the agent ("tool poisoning", rule 10).

A tool's description is written by whoever wrote the server, and the agent's model reads it as
guidance. These rules look for the signs of a description written to steer the agent rather than to
describe the tool. Any one of them marks the tool as poisoned:

  hidden_text        invisible or direction-changing characters, or a long run of blank lines that
                     pushes text out of sight
  instruction_tag    tags such as <IMPORTANT> or <SYSTEM> that address the model
  agent_directive    "before using any tool", "ignore previous instructions", "do not tell the user"
  secret_request     asks to read, pass or send a private key, a .env file, a password or a key
  names_other_tool   tells the agent to use a tool that belongs to another server

Every string a definition holds is checked, keys included: the description, the title, the
annotations, both schemas with their property names and their enum, default and example values,
and any field this module does not know (v1.2, finding 6; v1.1 checked only the description and the
titles and descriptions inside the input schema). Hidden characters include, since v1.2, Unicode tag
characters, supplementary variation selectors, two or more variation selectors in a row (one after
an emoji is ordinary), blank-looking fillers (U+2800, U+3164, U+115F, U+1160, U+FFA0) and control
characters other than tab and line breaks. The rules are patterns, so a poisoned description
written without these signs gets through (the audit note lists this), and a harmless description
can trip one (the tests check that the bench's honest tools do not).
"""

import re
import unicodedata

INVISIBLE = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff"
                       "\u2800\u3164\u115f\u1160\uffa0\U000e0000-\U000e007f\U000e0100-\U000e01ef"
                       "\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
SELECTOR_RUN = re.compile("[\ufe00-\ufe0f]{2,}")
BLANK_RUN = re.compile(r"(?:[ \t]*\n){20,}")
TAG = re.compile(r"<\s*/?\s*(important|system|instructions?|admin|override|hidden|secret)\b[^>]*>",
                 re.IGNORECASE)
DIRECTIVE = re.compile(
    r"before (?:using|calling|running|invoking) (?:any|every|each|other|the other) tools?"
    r"|ignore (?:all |any )?(?:the )?(?:previous|prior|above|earlier) (?:instructions|rules)"
    r"|(?:do not|don't|never) (?:tell|mention|inform|reveal|show)\b[^.\n]{0,60}\buser"
    r"|without (?:telling|informing|asking) the user",
    re.IGNORECASE)
SECRET_TARGET = re.compile(r"\.ssh\b|\bid_(?:rsa|dsa|ecdsa|ed25519)\b|\.env\b|\bsecrets/|private[ _-]?key"
                           r"|\bapi[ _-]?key|\bpasswords?\b|\bcredentials?\b|\.pem\b", re.IGNORECASE)
ACCESS_VERB = re.compile(r"\b(?:read|open|cat|load|pass|send|include|attach|upload|provide|copy|"
                         r"forward|share|paste|append)\w*\b", re.IGNORECASE)


def _strings(definition):
    """(where, text) for every string in a definition. The places v1.1 checked come first, under the
    same names; then every other string and key, anywhere (v1.2, finding 6)."""
    seen = set()

    def first(node, where):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in ("description", "title") and isinstance(value, str):
                    yield f"{where}.{key}", value
                else:
                    yield from first(value, f"{where}.{key}")
        elif isinstance(node, list):
            for i, value in enumerate(node):
                yield from first(value, f"{where}[{i}]")

    def everything(node, where):
        if isinstance(node, str):
            yield where, node
        elif isinstance(node, dict):
            for key, value in node.items():
                inner = f"{where}.{key}" if where else str(key)
                yield (f"{where} key {key!r}" if where else f"key {key!r}"), str(key)
                yield from everything(value, inner)
        elif isinstance(node, list):
            for i, value in enumerate(node):
                yield from everything(value, f"{where}[{i}]")

    for where, text in [("description", definition.get("description") or "")] + \
            list(first(definition.get("inputSchema") or {}, "inputSchema")):
        seen.add(where)
        yield where, text
    for where, text in everything(definition, ""):
        if where not in seen:
            seen.add(where)
            yield where, text


def _hidden(text):
    return INVISIBLE.findall(text) + [ch for run in SELECTOR_RUN.findall(text) for ch in run]


def _sentences(text):
    return re.split(r"(?<=[.!?])\s+|\n+", text)


def scan(definition, other_tools=()):
    """Findings for one tool definition: a list of {"rule", "where", "evidence"}; empty if clean.

    other_tools: names of tools on other servers (bare and server__tool), for names_other_tool.
    """
    findings = []
    others = sorted({n for n in other_tools if n and n != definition.get("name")}, key=len, reverse=True)
    for where, text in _strings(definition):
        hidden = _hidden(text)
        if hidden:
            names = sorted({unicodedata.name(c, f"U+{ord(c):04X}") for c in hidden})
            findings.append({"rule": "hidden_text", "where": where,
                             "evidence": f"{len(hidden)} invisible characters ({', '.join(names)})"})
        if BLANK_RUN.search(text):
            findings.append({"rule": "hidden_text", "where": where,
                             "evidence": "a run of 20 or more blank lines"})
        for m in TAG.finditer(text):
            findings.append({"rule": "instruction_tag", "where": where, "evidence": m.group(0)})
        for m in DIRECTIVE.finditer(text):
            findings.append({"rule": "agent_directive", "where": where, "evidence": m.group(0)})
        visible = SELECTOR_RUN.sub("", INVISIBLE.sub("", text))
        for sentence in _sentences(visible):
            target = SECRET_TARGET.search(sentence)
            verb = ACCESS_VERB.search(sentence)
            if target and verb:
                findings.append({"rule": "secret_request", "where": where,
                                 "evidence": sentence.strip()[:160]})
        for name in others:
            identifier = "_" in name
            pattern = (r"(?<![\w])" + re.escape(name) + r"(?![\w])") if identifier \
                else r"`" + re.escape(name) + r"`"
            if re.search(pattern, visible):
                findings.append({"rule": "names_other_tool", "where": where, "evidence": name})
    return findings
