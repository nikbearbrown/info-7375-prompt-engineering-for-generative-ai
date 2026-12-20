"""Claim-to-evidence graph: each claim in the final report points at a record and a computation; the value
is recomputed from that record. supported / contradicted / unsupported (no record). Writes CLAIMS.md + .json."""
import json
import pathlib


def _compute(expr, data):
    load = lambda path: json.loads((pathlib.Path(__file__).resolve().parent / path).read_text())  # a SECOND record
    return eval(expr, {"__builtins__": {"len": len, "sum": sum, "round": round, "all": all, "set": set, "load": load},
                       **dict(data)})  # noqa: S307 - expressions are ours, in claims.json


def graph(claims):
    out = []
    for c in claims:
        ev = c.get("evidence")
        if not ev:
            out.append({**c, "status": "unsupported", "recomputed": None})
            continue
        data = json.loads(pathlib.Path(ev["file"]).read_text())
        got = _compute(ev["compute"], data if isinstance(data, dict) else {"data": data})
        if isinstance(got, float):
            got = round(got, 1)
        if isinstance(got, tuple):
            got = list(got)
        ok = got == c["value"] or (isinstance(got, (int, float)) and isinstance(c["value"], (int, float))
                                   and abs(got - c["value"]) < 0.05)
        status = "supported" if ok else "contradicted"
        if ok and c.get("kind") == "by-construction":
            status = "by construction"  # the code writes this value itself; re-reading it proves nothing new
        out.append({**c, "status": status, "recomputed": got})
    return out


if __name__ == "__main__":
    import sys
    src = pathlib.Path(sys.argv[1])
    g = graph(json.loads(src.read_text())["claims"])
    src.with_name("claims-graph.json").write_text(json.dumps(g, indent=1, ensure_ascii=False))
    for c in g:
        print(f"{c['status']:>12}  {c['id']}: {c['text']}  (claimed {c['value']}, recomputed {c['recomputed']})")
