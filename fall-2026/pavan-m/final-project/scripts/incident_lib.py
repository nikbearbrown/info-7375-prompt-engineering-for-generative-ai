"""Turning captured Docker logs into an incident: clean, label, and ablate. Pure functions (tested)."""
import re

ABSTAIN = "insufficient_evidence"
_LINE = re.compile(r"^(?P<svc>[\w.-]+?)(?:-\d+)?\s+\|\s(?P<ts>\d{4}-\d\d-\d\dT[\d:.]+Z)\s?(?P<msg>.*)$")
_PG_PREFIX = re.compile(r"^\d{4}-\d\d-\d\d [\d:.]+ \w+ \[\d+\] ")
_LEVEL = re.compile(r"\b(WARNING|ERROR|FATAL)\b")


def clean(compose_logs: str) -> list:
    """'api-1  | 2026-…Z INFO msg' lines -> time-ordered 'HH:MM:SS.mmm api: msg'. Drops uvicorn chatter."""
    rows = []
    for raw in compose_logs.splitlines():
        m = _LINE.match(raw.rstrip())
        if not m:
            continue
        svc = m["svc"].removeprefix("citeline-")
        msg = _PG_PREFIX.sub("", m["msg"]).strip()
        if not msg or msg.startswith("INFO:"):
            continue
        rows.append((m["ts"], f"{m['ts'][11:23]} {svc}: {msg}"))
    rows.sort(key=lambda r: r[0])
    return [r[1] for r in rows]


def label(lines: list, cause: str, rules: dict, split: str) -> dict:
    """Answer key from the scenario rules. kind is measured, not assumed: hard = more symptom lines than decisive."""
    decisive = [i for i, l in enumerate(lines, 1) if re.search(rules["decisive"], l)]
    evidence = {i for i, l in enumerate(lines, 1) if re.search(rules["evidence"], l)}
    symptom = [i for i, l in enumerate(lines, 1) if _LEVEL.search(l) and i not in evidence]
    if not decisive:
        raise ValueError("fault did not reproduce: no decisive line in the captured log")
    kind = "hard" if len(symptom) > len(decisive) else "normal"
    return {"cause": cause, "decisive_lines": decisive, "symptom_lines": symptom, "split": split, "kind": kind}


def ablate(lines: list, rules: dict) -> tuple:
    """Remove every line that carries the cause. Returns (new_lines, key)."""
    kept = [l for l in lines if not re.search(rules["evidence"], l)]
    symptom = [i for i, l in enumerate(kept, 1) if _LEVEL.search(l)]
    return kept, {"cause": ABSTAIN, "decisive_lines": [], "symptom_lines": symptom, "split": "heldout", "kind": "ablated"}
