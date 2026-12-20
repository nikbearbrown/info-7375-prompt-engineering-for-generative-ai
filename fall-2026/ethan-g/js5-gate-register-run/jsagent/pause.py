"""JS5: the pause switch (REGISTER.md, Owners). A file named PAUSED in the repo stops the agent: the scripts that collect, look
postings up, approve or release refuse to start. Removing the file un-pauses it. The file's text says who paused it and why."""
import sys
from pathlib import Path


def reason(root):
    f = Path(root) / "PAUSED"
    return (f.read_text().strip() or "paused") if f.exists() else None


def refuse_if_paused(root):
    r = reason(root)
    if r:
        print(f"refused: the agent is paused ({r}). Remove the file PAUSED to resume.")
        sys.exit(3)
