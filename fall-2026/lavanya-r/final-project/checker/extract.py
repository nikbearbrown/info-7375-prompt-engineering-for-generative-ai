"""Find shell commands in a README's code blocks, with the README line each starts on."""
import re

from .steps import Step

SHELL_LANGS = {"", "bash", "sh", "shell", "console", "zsh", "terminal"}
FENCE = re.compile(r"^\s*(```|~~~)\s*([A-Za-z0-9_+-]*)\s*$")


def extract_code_steps(readme_text: str) -> list:
    steps, lines = [], readme_text.splitlines()
    in_block, shell, pending, pending_line, pending_text = False, False, "", None, ""
    for n, raw in enumerate(lines, start=1):
        m = FENCE.match(raw)
        if m and not in_block:
            in_block, shell = True, m.group(2).lower() in SHELL_LANGS
            continue
        if m and in_block:
            in_block = False
            continue
        if not (in_block and shell):
            continue
        line = raw.strip()
        if not pending:
            if not line or line.startswith("#"):
                continue
            pending_line, pending_text = n, raw.strip()
            line = re.sub(r"^\$\s+", "", line)
        if line.endswith("\\"):
            pending += line[:-1].rstrip() + " "
            continue
        command = (pending + line).strip()
        pending = ""
        steps.append(Step(id=len(steps) + 1, readme_line=pending_line,
                          text=pending_text, command=command))
    return steps
