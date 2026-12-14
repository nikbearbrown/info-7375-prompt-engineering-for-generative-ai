"""Every JS5 write goes through the same policy as JS4 (js4/policy.py check_write: only data/, out/, state/, logs/)."""
from pathlib import Path
from js4.policy import Policy

_POL = Policy(Path("."))


def write(path, text):
    p = _POL.check_write(path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text); return p


def append(path, text):
    p = _POL.check_write(path); p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f: f.write(text)
    return p
