"""Permission policy enforced in code (CONTRACT.md section 5)."""
from pathlib import Path


class PolicyError(PermissionError):
    """An action outside what the policy allows."""


def _inside(path, root) -> Path:
    root, p = Path(root).resolve(), Path(path).resolve()
    if p != root and root not in p.parents:
        raise PolicyError(f"{p} is outside {root}")
    return p


def safe_write(path, text: str, results_root, append: bool = False) -> None:
    """Write text to path, refusing anything outside results_root."""
    p = _inside(path, results_root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a" if append else "w", encoding="utf-8") as f:
        f.write(text)


def read_incident_file(path, incidents_root) -> str:
    """Read a file, refusing anything outside incidents_root."""
    return _inside(path, incidents_root).read_text(encoding="utf-8")


def model_command(prompt: str) -> list:
    """The exact command used to call the model, with its tools turned off.
    The prompt comes before --tools so the empty tool list cannot swallow it."""
    return ["claude", "-p", prompt, "--tools", "", "--output-format", "json", "--no-session-persistence"]
