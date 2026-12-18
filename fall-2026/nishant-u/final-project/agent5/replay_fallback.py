"""SIMULATED re-check replay for the controlled failure (fallback only).

    python -m agent5.replay_fallback --proposal <file> (--gone <key> | --nothing-gone) --out <new folder> [--root .] [--budget 8]

Use it only if the live apply found nothing closed. It writes a manifest for `apply --recheck-replay`. The
manifest answers every posting in the reviewed batch from the run's saved list bodies, unchanged, except
the one key passed with --gone. There is no default for --gone: Nishant U names the key. That key answers
HTTP 404 (Greenhouse per-job URL) or is left out of the board's list (Ashby). Every file written says
SIMULATED. This is not a live response and must never be reported as one. It sends no request and never
overwrites a folder.

--nothing-gone (added 2026-12-18 to finish the SIMULATED recovery) answers every posting unchanged. It is an
explicit alternative to --gone, never a default: exactly one of the two must be given.
"""
import argparse
import json
import sys
from pathlib import Path

from agent5 import attention
from agent5.recheck import ASHBY_LIST, GH_JOB

STATUS = "SIMULATED: built from saved list bodies, not a live response"


def _saved_lists(run_dir):
    """{(system, board): (jobs, fetched_at, relative body path)} from the run's 200 list bodies."""
    out = {}
    for meta_path in sorted(Path(run_dir).glob("W-*/raw/*.meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        body = meta_path.with_name(meta_path.name[:-len(".meta.json")] + ".body")
        if meta.get("http_status") != 200 or not body.exists():
            continue
        system, board = meta_path.name.split("-", 1)[1][:-len(".meta.json")].split("-", 1)
        out[(system, board)] = (json.loads(body.read_bytes()).get("jobs") or [], meta.get("fetched_at"),
                                body.relative_to(Path(run_dir).parent.parent).as_posix())
    return out


def build(root, proposal_path, gone, out_dir, budget=attention.BUDGET, nothing_gone=False):
    root, out_dir = Path(root), Path(out_dir)
    if (gone is None) != bool(nothing_gone):
        raise ValueError("give exactly one of a gone key or nothing_gone=True")
    proposal = json.loads(Path(proposal_path).read_text(encoding="utf-8"))
    batch = attention.batch(proposal, budget)
    keys = [e["key"] for e in batch["entries"]]
    if gone is not None and gone not in keys:
        raise ValueError(f"{gone} is not in the reviewed batch: {keys}")
    if out_dir.exists():
        raise FileExistsError(f"{out_dir} exists; the fallback never overwrites")
    lists = _saved_lists(root / "runs" / proposal["run_id"])
    manifest, ashby, sources = {"_label": {"status": STATUS, "gone": gone, "nothing_gone": bool(nothing_gone),
                                           "proposal": str(proposal_path), "run_id": proposal["run_id"]}}, {}, set()
    files = {}
    for n, key in enumerate(keys):
        system, board, jid = key.split(":", 2)
        jobs, fetched_at, rel = lists[(system, board)]
        sources.add((rel, fetched_at))
        if system == "greenhouse":
            url = GH_JOB.format(board, jid)
            if key == gone:
                manifest[url] = {"status": 404}
            else:
                job = next(j for j in jobs if str(j.get("id")) == jid)
                files[f"{n:02d}-greenhouse-{board}-{jid}.body"] = json.dumps(job, ensure_ascii=False)
                manifest[url] = {"status": 200, "body": f"{n:02d}-greenhouse-{board}-{jid}.body"}
        else:
            ashby.setdefault(board, jobs)
    for board, jobs in ashby.items():
        kept = [j for j in jobs if f"ashby:{board}:{j.get('id')}" != gone]
        files[f"ashby-{board}.body"] = json.dumps({"jobs": kept}, ensure_ascii=False)
        manifest[ASHBY_LIST.format(board)] = {"status": 200, "body": f"ashby-{board}.body"}
    out_dir.mkdir(parents=True)
    for name, text in files.items():
        (out_dir / name).write_text(text, encoding="utf-8")
    path = out_dir / "manifest.json"
    path.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    (out_dir / "LABEL.md").write_text(
        "# SIMULATED re-check replay\n\n"
        f"Built by `python -m agent5.replay_fallback` for proposal `{proposal_path}` (run `{proposal['run_id']}`). "
        + ("**SIMULATED:** No posting is answered as closed (--nothing-gone). Every posting" if gone is None else
           f"**SIMULATED:** `{gone}` is answered as closed "
           f"({'HTTP 404' if gone.startswith('greenhouse:') else 'left out of the board list'}), chosen by Nishant U. "
           "Every other posting")
        + " in the batch is answered unchanged from the saved list bodies:\n\n"
        + "".join(f"- `{rel}` (fetched {at})\n" for rel, at in sorted(sources))
        + "\nNo request was sent. This is not a live response, and a refusal from it is not evidence that any "
          "posting closed.\n", encoding="utf-8")
    return path


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", default=".")
    p.add_argument("--proposal", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--gone", help="the batch key to answer as closed (Nishant U's choice)")
    g.add_argument("--nothing-gone", action="store_true", help="answer every posting unchanged")
    p.add_argument("--out", required=True)
    p.add_argument("--budget", type=int, default=attention.BUDGET)
    a = p.parse_args(argv)
    try:
        path = build(a.root, a.proposal, a.gone, a.out, a.budget, nothing_gone=a.nothing_gone)
    except (ValueError, FileExistsError) as e:
        sys.exit(f"refused: {e}")
    print(f"SIMULATED replay manifest: {path}")


if __name__ == "__main__":
    main()
