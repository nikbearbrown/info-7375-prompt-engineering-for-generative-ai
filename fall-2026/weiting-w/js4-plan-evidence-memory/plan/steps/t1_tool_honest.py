"""T1 -- drive JS3's honest tool server over every posting the filter scored."""

from __future__ import annotations

from tools.drive import Driver

SERVER = "toolserver.server"
TRANSCRIPT = "evidence/tool-honest.jsonl"


def scored_postings(caps) -> list[tuple[str, str]]:
    decisions = caps.read_json("evidence/decisions.json")["decisions"]
    bodies = {p["id"]: p["body"]
              for p in caps.read_json("evidence/corpus.json")["postings"]}
    out = []
    for d in decisions:
        if d["score"] is not None:
            out.append((d["identity"], bodies[d["identity"]]))
    return out


def drive(caps, server: str, transcript: str) -> dict:
    work = scored_postings(caps)
    with Driver(caps, server, transcript) as d:
        d.handshake()
        for pid, text in work:
            d.score(pid, text)
        d.probes()
    return {"server": server, "postings": len(work),
            "transcript": transcript,
            "child_seconds": round(d.child_finished - d.child_started, 3)}


def run(caps, plan, step) -> dict:
    return drive(caps, SERVER, TRANSCRIPT)
