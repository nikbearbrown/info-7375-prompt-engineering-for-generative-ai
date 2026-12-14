"""Fine Print's command line. Run every command from the final-project folder.

  python3 -B -m fineprint collect --run-id ID --approve ID:MAX
  python3 -B -m fineprint exposure --capture runs/ID --folder LABEL=PATH --commit LABEL=COMMIT ... \\
                                   --out eval/seen-keys.json
  python3 -B -m fineprint sample --capture runs/ID --seen eval/seen-keys.json --seed SEED \\
                                 --fallback role-level|none [--out-dir eval]
  python3 -B -m fineprint label-page --sample eval/sample.json [--schema labels/schema.json] [--out-dir labels]
  python3 -B -m fineprint run --split development|held-out --run-id ID --approve ID:MAX_CALLS [--lookups N] \\
                              [--labels labels/labels.tsv] [--sample eval/sample.json]
  python3 -B -m fineprint run --split development|held-out --run-id ID --replay runs/OLD [--labels ...]
  python3 -B -m fineprint freeze-prompt --out eval/frozen-prompt.json
  python3 -B -m fineprint score --run runs/ID --labels labels/labels.tsv [--deliberate runs/DID] --out eval/NAME.md

collect touches the network, and run calls Claude (and, with --lookups, a posting's own address),
each only inside the approval it is given; a replay calls nothing. Exit codes: collect and run
0 finished, 1 error, 3 incomplete, 4 budget-exhausted (JS5's); the other commands 0 done,
1 refused; 2 is a usage error. Files are written only inside the project folder, and an existing
output is never replaced."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath

from fineprint import collect, decide, exposure, labelpage, prompt, recheck, sample, score
from fineprint import run as run_module
from fineprint.boards import CAPTURE_BOARDS
from fineprint.policy import NetworkApproval
from fineprint.transport import ClaudeCode
from jobwatch import corpus, net, variants

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXIT_CODES = {"finished": 0, "error": 1, "incomplete": 3, "budget-exhausted": 4}
_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
_COMMIT = re.compile(r"[0-9a-f]{7,40}")


class Refused(Exception):
    """A command that cannot go ahead. `code` is its exit code: 1, or 2 for a usage error."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


# Arguments and paths -------------------------------------------------------------------------

def _approval(text):
    try:
        return NetworkApproval.parse(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def _whole(text):
    if not re.fullmatch(r"[0-9]+", str(text)):
        raise argparse.ArgumentTypeError(f"a whole number from 0, not {text!r}")
    return int(text)


def _labelled(text):
    label, separator, value = text.partition("=")
    if not separator or not _LABEL.fullmatch(label) or not value:
        raise argparse.ArgumentTypeError(f"expected LABEL=VALUE with a short label such as js3, not {text!r}")
    return label, value


def _by_label(pairs, option):
    found = {}
    for label, value in pairs:
        if label in found:
            raise Refused(f"{option} names {label} twice", 2)
        found[label] = value
    return found


def _inside(root, text, what):
    """(the path as given, its full path) for a path inside the project folder; symlinks that lead
    outside are refused."""
    given = PurePosixPath(text)
    if given.is_absolute() or ".." in given.parts or not given.parts:
        raise Refused(f"{what} {text!r}: give a path inside the project folder, without '..'", 2)
    full = Path(root) / given
    resolved, base = full.resolve(), Path(root).resolve()
    if resolved != base and base not in resolved.parents:
        raise Refused(f"{what} {text!r} leads outside the project folder", 2)
    return given.as_posix(), full


def _capture(root, text):
    rel, folder = _inside(root, text, "--capture")
    if not (folder / "trace.json").is_file():
        raise Refused(f"{rel}: no trace.json there, so it is not a capture")
    return rel, folder


def _existing_file(root, text, what):
    rel, path = _inside(root, text, what)
    if not path.is_file():
        raise Refused(f"{what} {rel}: no such file")
    return rel, path


def _file_entry(root, rel):
    """{"path", "sha256"} of a file inside the project, so a reader can check it."""
    return {"path": rel, "sha256": hashlib.sha256((Path(root) / rel).read_bytes()).hexdigest()}


def _new_output(root, text, what="--out"):
    rel, path = _inside(root, text, what)
    if path.exists():
        raise Refused(f"{rel} already exists; an output is never replaced")
    return rel, path


def _write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "xb") as handle:
        handle.write(data)


def _json_bytes(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


# Commands ------------------------------------------------------------------------------------

def _collect(args, *, root, get, clock, sleep, wall, **_):
    clock = clock or time.monotonic
    if get is None:
        def get(url, deadline):
            return net.https_get(url, deadline, clock=clock)
    result = collect.collect(args.run_id, CAPTURE_BOARDS, root, args.approve, get=get, clock=clock,
                             sleep=sleep or time.sleep, wall=wall or collect.utc_now)
    print(f"collect {result['run_id']}: {result['exit']}: {result['reason']}")
    for entry in result["boards"]:
        http = "" if entry["status"] is None else f"HTTP {entry['status']}"
        count = "" if entry["count"] is None else f"{entry['count']} postings"
        why = f" ({entry['reason']})" if entry["reason"] and entry["reason"] != http else ""
        print(f"  {entry['board']:32} {entry['outcome']:14} {http:9} {count}{why}")
    used = result["used"]
    print(f"  used {used['requests']} of {result['budget']['max_requests'] or 0} approved requests, {used['seconds']:g} s")
    if result["folder"]:
        folder = result["folder"]
        print(f"  evidence: {folder}/results.md, {folder}/trace.json, {folder}/raw/")
    return EXIT_CODES[result["exit"]]


def _exposure(args, *, root, **_):
    folders = _by_label(args.folder, "--folder")
    commits = _by_label(args.commit, "--commit")
    if not folders:
        raise Refused("name at least one folder: --folder LABEL=PATH --commit LABEL=COMMIT", 2)
    unmatched = sorted(set(folders) ^ set(commits))
    if unmatched:
        raise Refused(f"every --folder needs its --commit and the other way round; unmatched: {', '.join(unmatched)}", 2)
    bad = sorted(label for label, commit in commits.items() if not _COMMIT.fullmatch(commit))
    if bad:
        raise Refused(f"a commit is 7 to 40 lowercase hex digits; check: {', '.join(bad)}", 2)
    capture_rel, capture_dir = _capture(root, args.capture)
    out_rel, out_path = _new_output(root, args.out)
    paths = {label: Path(folder) for label, folder in folders.items()}
    for label, folder in paths.items():
        if not folder.is_dir() or not exposure.document_paths(folder):
            raise Refused(f"{label}: no .md, .html or .tsv file in that folder; check the extraction")
    items, _boards = corpus.load(capture_dir)
    keys = {(item.board, item.key) for item in items}
    trace_sha256 = hashlib.sha256((capture_dir / "trace.json").read_bytes()).hexdigest()
    document = exposure.seen_list(capture_rel, keys, paths, commits, trace_sha256)
    _write_new(out_path, _json_bytes(document))
    read = sum(f["documents"] for f in document["folders"])
    print(f"exposure {capture_rel}: {document['seen_count']} of {len(keys)} postings are named in {read} documents; "
          f"wrote {out_rel}")
    return 0


def _sample(args, *, root, **_):
    capture_rel, capture_dir = _capture(root, args.capture)
    seen_rel, seen_path = _existing_file(root, args.seen, "--seen")
    variant_rel, variant_path = _existing_file(root, args.variant, "--variant")
    sample_rel, sample_path = _new_output(root, f"{args.out_dir}/sample.json", "--out-dir")
    summary_rel, summary_path = _new_output(root, f"{args.out_dir}/SAMPLE.md", "--out-dir")
    try:
        seen_list = json.loads(seen_path.read_bytes())
        spec = variants.load(variant_path)
        items, boards = corpus.load(capture_dir)
    except (OSError, ValueError, KeyError, corpus.CorpusError) as error:
        raise Refused(f"an input could not be read: {error}") from None
    if seen_list.get("capture") != capture_rel:
        raise Refused(f"{seen_rel} was made from {seen_list.get('capture')}, not {capture_rel}; "
                      f"run the exposure command on {capture_rel} first")
    trace_sha256 = hashlib.sha256((capture_dir / "trace.json").read_bytes()).hexdigest()
    if seen_list.get("capture_trace_sha256") != trace_sha256:
        raise Refused(f"{seen_rel} does not name this capture's trace.json by its SHA-256; "
                      f"run the exposure command on {capture_rel} again")
    drawn = sample.draw(variants.rescore(items, spec), exposure.seen_pairs(seen_list), args.seed,
                        fallback=args.fallback, groups=sample.twin_groups(items))
    inputs = {"capture": {"folder": capture_rel, "trace": _file_entry(root, f"{capture_rel}/trace.json"),
                          "raw": [_file_entry(root, f"{capture_rel}/{b['raw']}") for b in boards if b.get("raw")]},
              "variant": _file_entry(root, variant_rel), "seen": _file_entry(root, seen_rel)}
    document = sample.document(inputs=inputs, seed=args.seed, fallback=args.fallback, keeps=30, rejects=30,
                               drawn=drawn, seen_folders=seen_list.get("folders", []))
    data = _json_bytes(document)
    _write_new(sample_path, data)
    _write_new(summary_path, sample.summary_md(document, hashlib.sha256(data).hexdigest()).encode("utf-8"))
    count = drawn["counts"]["drawn"]
    print(f"sample {capture_rel}: drew {len(drawn['items'])} postings (keep {count['keep']}, fill {count['fill']}, "
          f"reject {count['reject']}); wrote {sample_rel} and {summary_rel}")
    return 0


def _label_page(args, *, root, **_):
    sample_rel, sample_path = _existing_file(root, args.sample, "--sample")
    _schema_rel, schema_path = _existing_file(root, args.schema, "--schema")
    page_rel, page_path = _new_output(root, f"{args.out_dir}/{labelpage.PAGE}", "--out-dir")
    template_rel, _template_path = _new_output(root, f"{args.out_dir}/{labelpage.TEMPLATE}", "--out-dir")
    try:
        drawn = json.loads(sample_path.read_bytes())
        schema = json.loads(schema_path.read_bytes())
        capture = drawn["inputs"]["capture"]
        inputs = [capture["trace"], *capture["raw"]]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Refused(f"{sample_rel} or the schema could not be read: {error}") from None
    for entry in inputs:                     # the page shows exactly the capture the sample was drawn from
        rel, path = _inside(root, entry["path"], f"{sample_rel} input")
        if not path.is_file() or _file_entry(root, rel)["sha256"] != entry["sha256"]:
            raise Refused(f"{rel} is missing or is not the file {sample_rel} was drawn from (its SHA-256 differs)")
    _capture_rel, capture_dir = _capture(root, capture["folder"])
    try:
        items, _boards = corpus.load(capture_dir)
        by_pair = {(item.board, item.key): item for item in items}
        items_by_id = {member["label_id"]: by_pair[(member["board"], member["key"])] for member in drawn["items"]
                       if (member["board"], member["key"]) in by_pair}
        labelpage.build(drawn, items_by_id, schema, page_path.parent)
    except (corpus.CorpusError, ValueError, KeyError) as error:
        raise Refused(f"the page could not be built: {error}") from None
    print(f"label-page: {len(items_by_id)} postings from {sample_rel}; wrote {page_rel} and {template_rel}")
    return 0


def _cli_version():
    """`claude --version`, recorded with every reply of a live run (DESIGN 5.4)."""
    try:
        done = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as error:
        return f"unknown (claude --version failed: {error})"
    return (done.stdout or done.stderr).strip() or f"unknown (claude --version exited with {done.returncode})"


def _run(args, *, root, get, clock, wall, transport, cli_version, **_):
    if args.replay is not None and args.lookups:
        raise Refused("--lookups goes with --approve; a replay makes no request", 2)
    _sample_rel, sample_path = _existing_file(root, args.sample, "--sample")
    _labels_rel, labels_path = _inside(root, args.labels, "--labels")
    try:
        drawn = json.loads(sample_path.read_bytes())
        capture_folder = drawn["inputs"]["capture"]["folder"]
        background = json.loads((Path(root) / "persona" / "alex_background.json").read_bytes())["background"]
        field_rules = decide.load_field_rules(Path(root) / "contract" / "field-rules.json")
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Refused(f"an input could not be read: {error}") from None
    _capture_rel, capture_dir = _capture(root, capture_folder)
    replay_from = None
    if args.replay is not None:
        _replay_rel, replay_from = _inside(root, args.replay, "--replay")
    clock = clock or time.monotonic
    if get is None:
        def get(url, deadline):
            return net.https_get(url, deadline, clock=clock)
    if args.approve is not None:                      # only a live run asks Claude Code anything
        transport = transport or ClaudeCode()
        cli_version = cli_version or _cli_version()
    result = run_module.run_split(args.run_id, args.split, root, sample=drawn, capture_dir=capture_dir,
                                  labels_path=labels_path, background=background, field_rules=field_rules,
                                  approval=args.approve, replay_from=replay_from, lookups=args.lookups,
                                  transport=transport, get=get, clock=clock, wall=wall or collect.utc_now,
                                  cli_version=cli_version)
    print(f"run {result['run_id']} ({result['split']}, {result['mode']}): {result['exit']}: {result['reason']}")
    if result["folder"]:
        counts, used, folder = result["counts"], result["used"], result["folder"]
        status = ", ".join(f"{counts['status'][name]} {name}" for name in run_module.STATUSES
                           if counts["status"].get(name))
        print(f"  postings: {counts['postings']} in the split: {status}")
        print("  decisions: " + ", ".join(f"{name} {n}" for name, n in counts["decision"].items()))
        if result["mode"] == "live":
            print(f"  used {used['calls']} of {result['budget']['calls']} approved model calls, {used['lookups']} of "
                  f"{result['lookups_approved']} lookups, {used['seconds']:g} s")
        replay = result["replay"]
        if replay is not None:
            same = {True: "yes", False: "no", None: "not known (the replay stopped)"}[replay["same_decisions"]]
            differ = ", ".join(d["label_id"] for d in replay["differences"])
            print(f"  replay of {replay['from']}: same decisions: {same}" + (f" ({differ} differ)" if differ else ""))
        print(f"  evidence: {folder}/RESULTS.md, {folder}/results.json, {folder}/trace.jsonl")
    return EXIT_CODES[result["exit"]]


def _freeze_prompt(args, *, root, **_):
    out_rel, out_path = _new_output(root, args.out)
    document = {"version": prompt.PROMPT_VERSION, "sha256": prompt.version_sha256()}
    _write_new(out_path, _json_bytes(document))
    print(f"freeze-prompt: prompt {document['version']}, SHA-256 {document['sha256']}; wrote {out_rel}")
    return 0


def _score(args, *, root, **_):
    run_rel, run_dir = _inside(root, args.run, "--run")
    if not (run_dir / "results.json").is_file():
        raise Refused(f"{run_rel}: no results.json there, so it is not a run")
    labels_rel, labels_path = _existing_file(root, args.labels, "--labels")
    _sample_rel, sample_path = _existing_file(root, args.sample, "--sample")
    _schema_rel, schema_path = _existing_file(root, args.schema, "--schema")
    _conventions_rel, conventions_path = _existing_file(root, args.conventions, "--conventions")
    out_rel, out_path = _new_output(root, args.out)
    try:
        run = json.loads((run_dir / "results.json").read_bytes())
        drawn = json.loads(sample_path.read_bytes())
        schema = json.loads(schema_path.read_bytes())
        conventions = score.load_conventions(conventions_path)
        labels = score.load_labels(labels_path, schema, conventions)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Refused(f"an input could not be read: {error}") from None
    deliberate = None
    if args.deliberate is not None:
        deliberate_rel, deliberate_dir = _inside(root, args.deliberate, "--deliberate")
        try:
            deliberate = json.loads((deliberate_dir / "deliberate.json").read_bytes())["cases"]
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise Refused(f"{deliberate_rel}/deliberate.json could not be read: {error}") from None
    capture_folder = (run.get("capture") or {}).get("folder") if isinstance(run, dict) else None
    if not isinstance(capture_folder, str):
        raise Refused(f"{run_rel}/results.json names no capture, so its quotes cannot be rechecked")
    _capture_rel, capture_dir = _capture(root, capture_folder)
    try:
        rechecked = recheck.quotes(run_dir, capture_dir)
        result = score.score(run, labels, drawn, deliberate=deliberate, recheck=rechecked, conventions=conventions,
                             labels_file=_file_entry(root, labels_rel))
    except (recheck.RecheckError, ValueError, KeyError, TypeError) as error:
        raise Refused(f"{run_rel} could not be scored: {error}") from None
    _write_new(out_path, score.report_md(result).encode("utf-8"))
    verdict = "PASS" if result["passed"] else "FAIL" if any(line["status"] == "fail" for line in result["lines"]) \
        else "not passed (lines not checked)"
    print(f"score {run_rel}: {verdict}: {result['agreed']} of {result['scored']} scored rows agree "
          f"({result['required']} needed); wrote {out_rel}")
    return 0


def _parser():
    parser = argparse.ArgumentParser(prog="python3 -B -m fineprint",
                                     description="Fine Print: capture, sampling, labelling and the agent's runs.")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("collect", help="one approved capture of the capture boards (the network)")
    run.add_argument("--run-id", required=True, help="a new name for this run's folder under runs/")
    run.add_argument("--approve", type=_approval, metavar="RUN_ID:MAX",
                     help="the student's approval: this run's ID and the most requests it may send")
    run.set_defaults(handler=_collect)

    seen = commands.add_parser("exposure", help="list the captured postings that earlier work already names")
    seen.add_argument("--capture", required=True, help="the capture's folder, for example runs/ID")
    seen.add_argument("--folder", type=_labelled, action="append", default=[], metavar="LABEL=PATH",
                      help="a git archive extraction of an earlier folder, for example js3=/tmp/js3")
    seen.add_argument("--commit", type=_labelled, action="append", default=[], metavar="LABEL=COMMIT",
                      help="the commit that folder was extracted from, for example js3=ae850602")
    seen.add_argument("--out", default="eval/seen-keys.json", help="where to write the list (a new file)")
    seen.set_defaults(handler=_exposure)

    pick = commands.add_parser("sample", help="draw the seeded sample and its development / held-out split")
    pick.add_argument("--capture", required=True, help="the capture's folder, for example runs/ID")
    pick.add_argument("--seen", default="eval/seen-keys.json", help="the exposure command's list for that capture")
    pick.add_argument("--seed", required=True, help="the seed, any text; it is recorded in the sample")
    pick.add_argument("--fallback", required=True, choices=sample.FALLBACKS,
                      help="if the keep pool is short: fill it with postings that pass the role and level rules "
                           "(role-level) or not (none)")
    pick.add_argument("--variant", default="variants/v0.2-experience-minimum.json", help="the filter variant")
    pick.add_argument("--out-dir", default="eval", help="where sample.json and SAMPLE.md go (new files)")
    pick.set_defaults(handler=_sample)

    page = commands.add_parser("label-page", help="build the blind labelling page and the label template")
    page.add_argument("--sample", default="eval/sample.json", help="the sample command's sample.json")
    page.add_argument("--schema", default="labels/schema.json", help="the label columns")
    page.add_argument("--out-dir", default="labels", help=f"where {labelpage.PAGE} and {labelpage.TEMPLATE} go")
    page.set_defaults(handler=_label_page)

    go = commands.add_parser("run", help="read one split of the sample with the agent: live within an approval, "
                                         "or replayed from a run's saved replies")
    go.add_argument("--split", required=True, choices=sample.SPLITS)
    go.add_argument("--run-id", required=True, help="a new name for this run's folder under runs/")
    mode = go.add_mutually_exclusive_group(required=True)
    mode.add_argument("--approve", type=_approval, metavar="RUN_ID:MAX_CALLS",
                      help="the student's approval: this run's ID and the most model calls it may make (150 at most)")
    mode.add_argument("--replay", metavar="runs/OLD", help="replay that run from its saved replies; no model call")
    go.add_argument("--lookups", type=_whole, default=0, metavar="N",
                    help="with --approve: the most lookups of a posting's own address the run may make (default 0)")
    go.add_argument("--labels", default="labels/labels.tsv", help="the student's committed labels")
    go.add_argument("--sample", default="eval/sample.json", help="the sample command's sample.json")
    go.set_defaults(handler=_run)

    mark = commands.add_parser("score", help="score a run against the student's labels by rule 10")
    mark.add_argument("--run", required=True, help="the run's folder, for example runs/ID")
    mark.add_argument("--labels", default="labels/labels.tsv", help="the student's committed labels")
    mark.add_argument("--deliberate", metavar="runs/DID", help="the deliberate run whose cases count (rule 10)")
    mark.add_argument("--out", required=True, help="where to write the report (a new file), for example eval/DEV-1.md")
    mark.add_argument("--sample", default="eval/sample.json", help="the sample command's sample.json")
    mark.add_argument("--schema", default="labels/schema.json", help="the label columns")
    mark.add_argument("--conventions", default="labels/conventions.json", help="the student's label conventions")
    mark.set_defaults(handler=_score)

    freeze = commands.add_parser("freeze-prompt", help="record the prompt's version and SHA-256 before the held-out run")
    freeze.add_argument("--out", default=run_module.FROZEN_PROMPT, help="where to write it (a new file)")
    freeze.set_defaults(handler=_freeze_prompt)
    return parser


def main(argv=None, *, root=None, get=None, clock=None, sleep=None, wall=None, transport=None, cli_version=None):
    try:
        args = _parser().parse_args(argv)
    except SystemExit as stop:              # a usage error (2) or --help (0); argparse printed why
        return stop.code if isinstance(stop.code, int) else 2
    root = Path(root) if root is not None else PROJECT_ROOT
    try:
        return args.handler(args, root=root, get=get, clock=clock, sleep=sleep, wall=wall, transport=transport,
                            cli_version=cli_version)
    except Refused as refusal:
        print(f"{args.command}: {refusal}", file=sys.stderr)
        return refusal.code


if __name__ == "__main__":
    sys.exit(main())
