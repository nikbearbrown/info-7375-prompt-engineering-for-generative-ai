"""Claude lists the README's steps; the code checks every one against the README.

A step Claude lists is accepted only if its text is on the cited line, its command (if any)
is copied from that line or the lines just below it, and its promised output is written in
the README. Anything else breaks the contract: Claude may not invent or repair a step.
"""
import json
import os
import re

from .steps import Step
from .verdicts import ContractError

PROMPT_FILE = os.path.join(os.path.dirname(__file__), "prompts", "extract.txt")
WINDOW = 6  # a command may continue onto the next lines (code blocks, backslashes)


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("\\\n", " ")).strip()


def numbered(readme_text):
    return "\n".join(f"{n:04d}| {line}" for n, line in enumerate(readme_text.splitlines(), 1))


def build_prompt(readme_text):
    with open(PROMPT_FILE) as f:
        return f.read().replace("{{README}}", numbered(readme_text))


def parse_extraction(text, readme_text):
    t = (text or "").strip()
    if not (t.startswith("{") and t.endswith("}")):
        raise ContractError("extraction reply is not a single JSON object")
    try:
        obj = json.loads(t)
    except json.JSONDecodeError as e:
        raise ContractError(f"extraction reply is not valid JSON: {e}") from None
    if set(obj) != {"steps"} or not isinstance(obj["steps"], list):
        raise ContractError('extraction reply must be {"steps": [...]}')
    lines = readme_text.splitlines()
    whole = _norm(readme_text)
    out = []
    for i, st in enumerate(obj["steps"]):
        if set(st) != {"readme_line", "text", "command", "promised_output"}:
            raise ContractError(f"step {i}: fields must be readme_line, text, command, promised_output")
        n = st["readme_line"]
        if not isinstance(n, int) or not 1 <= n <= len(lines):
            raise ContractError(f"step {i}: readme_line {n!r} is not a line of this README")
        if not isinstance(st["text"], str) or not _norm(st["text"]) or _norm(st["text"]) not in _norm(lines[n - 1]):
            raise ContractError(f"step {i}: text is not on README line {n}")
        cmd = st["command"]
        if cmd is not None:
            window = _norm("\n".join(lines[n - 1:n - 1 + WINDOW]))
            if not isinstance(cmd, str) or not _norm(cmd) or _norm(cmd) not in window:
                raise ContractError(f"step {i}: command {cmd!r} is not written at README line {n}")
        promised = st["promised_output"]
        if promised is not None and (not isinstance(promised, str) or _norm(promised) not in whole):
            raise ContractError(f"step {i}: promised output {promised!r} is not written in the README")
        out.append((n, st["text"].strip(), cmd if cmd is None else _norm(cmd), promised))
    out.sort(key=lambda x: x[0])
    return [Step(id=k, readme_line=n, text=txt, command=cmd, promised_output=p)
            for k, (n, txt, cmd, p) in enumerate(out, start=1)]
