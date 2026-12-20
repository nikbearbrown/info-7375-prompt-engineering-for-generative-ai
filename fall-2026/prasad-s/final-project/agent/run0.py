"""Run 0: state version 1 from the checked 2026-11-17 bodies (PLAN.md v2.1 §0; CONTRACT v0.13 item 4).

Command line: python3.13 -m agent.run0 [--config config.json] [--seed-dir evidence/seed_2026-11-17]
                                       [--sums SHA256SUMS_2026-11-17T195339Z.txt]

Run 0 makes no request. It reads the seed folder, the sums file beside the bodies, each body's
sidecar, the config and the sealed list, all through the tool layer, and writes only
state/state_v1.json and its report under output/. It never writes into the seed folder.

Before anything is used, every file the sums file lists must be in the folder with that SHA-256,
and every file in the folder (other than the sums file) must be listed. Any mismatch, missing
file or unlisted file stops Run 0, and nothing is written. Each body needs its sidecar: the live
flags take the body (its path under evidence/ and its SHA-256) as their source and the sidecar's
fetched_at as their observation time.
"""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .adapters import ADAPTERS, UnexpectedShape
from .config import parse_config
from .errors import Refusal, RunError
from .fetch import SIDECAR_SUFFIX, utc_stamp
from .lookup import parse_sealed
from .memory import StaleWrite, diff_board, load_state, next_state, write_state
from .policy import Policy, PolicyRefusal
from .tool_layer import ToolLayer

SEED_DIR = "evidence/seed_2026-11-17"
SUMS = "SHA256SUMS_2026-11-17T195339Z.txt"
SEALED = "vault/final_heldout_ids.tsv"
RUN_LABEL = "run0 (seeded, 2026-11-17 bodies)"
RUN_A_LABEL = "seeded run (a)'s constructed prior state (EVIDENCE_MATRIX.md v1.3 §4)"


def _leave_out(diffs, board_key, count):
    """Drop a board's first `count` listed ids (body order, sealed ids already dropped by S2) from
    what the state will hold. Returns the constructed label; raises Run0Error when it cannot."""
    diff = next((d for d in diffs if d.board == board_key), None)
    if diff is None or diff.status != "ok" or diff.held:
        raise Run0Error(f"{board_key} has no valid body in the seed folder to leave ids out of")
    if len(diff.listed) < count:
        raise Run0Error(f"{board_key} holds {len(diff.listed)} unsealed ids, fewer than the {count} to leave out")
    left_out = diff.listed[:count]
    diff.listed = diff.listed[count:]
    return {"label": "constructed", "for": "seeded run (a), the planted error (EVIDENCE_MATRIX.md v1.3 §4)",
            "board": board_key, "left_out_count": count, "left_out": left_out,
            "rule": f"the first {count} ids in the body's order that are not in vault/final_heldout_ids.tsv"}


class Run0Error(RunError):
    """Run 0 stops: nothing is written."""


def read_sums(text):
    """{name: sha256} from a sha256sum/shasum file ("<hex>  <name>" or "<hex> *<name>")."""
    sums = {}
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        digest, _, name = line.partition(" ")
        name = name.lstrip(" *")
        if len(digest) != 64 or not name or any(c not in "0123456789abcdef" for c in digest.lower()):
            raise Run0Error(f"sums file line {number} is not '<sha256>  <name>'")
        if name in sums:
            raise Run0Error(f"sums file lists {name} twice")
        sums[name] = digest.lower()
    return sums


def check_seed(tools, seed_dir, sums_name):
    """{name: bytes} for every listed file, after every check has passed. Raises Run0Error."""
    names = tools.list_dir(seed_dir)
    if sums_name not in names:
        raise Run0Error(f"{seed_dir}/{sums_name} is missing")
    sums = read_sums(tools.read(f"{seed_dir}/{sums_name}").decode("utf-8"))
    unlisted = sorted(set(names) - set(sums) - {sums_name})
    if unlisted:
        raise Run0Error(f"not in {sums_name}, so not checked: {', '.join(unlisted)}")
    files, problems = {}, []
    for name, digest in sorted(sums.items()):
        if name not in names:
            problems.append(f"{name}: missing")
            continue
        data = tools.read(f"{seed_dir}/{name}")
        actual = hashlib.sha256(data).hexdigest()
        if actual != digest:
            problems.append(f"{name}: SHA-256 {actual} does not match {digest}")
        files[name] = data
    if problems:
        raise Run0Error("Run 0 stopped, nothing written: " + "; ".join(problems))
    return files


def build(root, seed_dir=SEED_DIR, sums_name=SUMS, config_name="config.json", now=None, leave_out=None):
    """Run 0. Returns its report; writes state/state_v1.json and the report, or raises Run0Error/StaleWrite.

    leave_out, for seeded run (a) only (EVIDENCE_MATRIX.md v1.3 §4): (board key, n). That board's
    first n ids in the body's order that are not sealed are left out of the state, which is then
    marked constructed. Run 0 itself never passes it.
    """
    now = now or (lambda: datetime.now(timezone.utc))
    root = Path(root).resolve()
    started_at = now()
    bootstrap = ToolLayer(Policy(root, ()))
    config = parse_config(bootstrap.read(config_name), config_name)
    tools = ToolLayer(Policy(root, config.board_pairs))
    files = check_seed(tools, seed_dir, sums_name)
    sealed = parse_sealed(tools.read(SEALED))
    state = load_state(tools, config.state_dir)
    if state.version != 0:
        raise Run0Error(f"state/ already holds version {state.version}; Run 0 builds version 1 only")

    evidence_root = tools.policy.resolve(config.evidence_dir)
    folder = tools.policy.resolve(seed_dir)
    if not folder.is_relative_to(evidence_root):
        raise Refusal(f"{seed_dir} is not under {config.evidence_dir}")
    prefix = folder.relative_to(evidence_root).as_posix()
    bodies = sorted(n for n in files if not n.endswith(SIDECAR_SUFFIX))
    keys = {board.key: board for board in config.boards}
    diffs, lines = [], []
    for name in bodies:
        sidecar_name = name + SIDECAR_SUFFIX
        if sidecar_name not in files:
            raise Run0Error(f"{name} has no sidecar, so it has no fetch time")
        note = json.loads(files[sidecar_name])
        body = files[name]
        board_key = note.get("board")
        if board_key not in keys:
            raise Run0Error(f"{sidecar_name} names board {board_key!r}, which is not in the config")
        if note.get("sha256") != hashlib.sha256(body).hexdigest():
            raise Run0Error(f"{sidecar_name}'s sha256 is not {name}'s")
        line = {"board": board_key, "file": f"{prefix}/{name}", "status": note.get("status")}
        if note.get("status") != 200:
            line.update(result="failed", reason=f"HTTP {note.get('status')} in the 2026-11-17 run: no section")
            lines.append(line)
            continue
        try:
            postings = ADAPTERS[keys[board_key].ats](body)
        except UnexpectedShape as exc:
            line.update(result="failed", reason=f"unexpected shape: {exc}")
            lines.append(line)
            continue
        source = {"file": f"{prefix}/{name}", "sha256": note["sha256"], "at": note["fetched_at"]}
        diff = diff_board(state, board_key, postings, sealed, source)
        diffs.append(diff)
        line.update(result=diff.status, fetched=diff.fetched, baseline=diff.baseline)
        lines.append(line)
    # The state's run name is its report's file name (Prasad, 2026-11-27), written before the report.
    constructed = None
    if leave_out is not None:
        constructed = _leave_out(diffs, *leave_out)
    prefix_name = "run_a_prior_report" if constructed else "run0_report"
    run_name = f"{prefix_name}_{utc_stamp(started_at)}"
    report_path = f"{config.output_dir}/{run_name}.json"
    data = next_state(state, diffs, run_name, started_at.isoformat(timespec="seconds"), report_file=report_path)
    if constructed:
        data["constructed"] = constructed
    path = write_state(tools, config.state_dir, state.version, data)
    report = {"run": RUN_A_LABEL if constructed else RUN_LABEL, "constructed": constructed, "run_at": started_at.isoformat(timespec="seconds"), "requests": 0,
              "checked": sorted(files), "boards": lines, "state": {"read_version": 0, "written": path},
              "report_file": report_path}
    try:
        tools.write(report_path, json.dumps(report, indent=2) + "\n")
    except (PolicyRefusal, OSError) as exc:
        report["report_file"] = None
        report["report_error"] = str(exc)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3.13 -m agent.run0", description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--seed-dir", default=SEED_DIR)
    parser.add_argument("--sums", default=SUMS)
    args = parser.parse_args(argv)
    config = Path(args.config).resolve()
    try:
        report = build(config.parent, args.seed_dir, args.sums, config.name)
    except (Run0Error, StaleWrite, Refusal, RunError) as exc:
        print(f"Run 0 stopped: {exc}", file=sys.stderr)
        return 1
    for line in report["boards"]:
        print(f"- {line['board']}: {line['result']}" + (f", {line['fetched']} ids" if "fetched" in line else ""))
    print(f"state: {report['state']['written']}")
    if report.get("report_error"):
        print(f"report_error: {report['report_error']}", file=sys.stderr)
        return 5  # as agent/__main__.py's REPORT_NOT_WRITTEN: the state landed, the report did not
    print(f"report: {report['report_file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
