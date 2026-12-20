"""Ask Claude whether a failed step is the README's fault; the reply must follow the contract."""
import os

from .extraction import numbered
from .verdicts import parse_claude_reply

PROMPT_FILE = os.path.join(os.path.dirname(__file__), "prompts", "judge.txt")


def files_block(files):
    if not files:
        return "(not available: no file list was taken)"
    body = "\n".join(files["paths"]) or "(no files)"
    if files.get("truncated"):
        body += "\n(list cut off after the first entries)"
    return body


def build_prompt(step, receipt, readme_text, files=None):
    lines = readme_text.splitlines()
    lo, hi = max(0, step.readme_line - 8), min(len(lines), step.readme_line + 8)
    context = "\n".join(numbered(readme_text).splitlines()[lo:hi])
    with open(PROMPT_FILE) as f:
        t = f.read()
    for k, v in {"{{LINE}}": str(step.readme_line), "{{TEXT}}": step.text,
                 "{{COMMAND}}": receipt.command, "{{EXIT}}": str(receipt.exit_code),
                 "{{TIMED_OUT}}": str(receipt.timed_out).lower(),
                 "{{OUTPUT}}": (receipt.stdout + "\n" + receipt.stderr).strip(),
                 "{{CONTEXT}}": context,
                 "{{CWD}}": (files or {}).get("cwd", "(not available)"),
                 "{{FILES}}": files_block(files)}.items():
        t = t.replace(k, v)
    return t


def parse(text, step):
    return parse_claude_reply(text, step)
