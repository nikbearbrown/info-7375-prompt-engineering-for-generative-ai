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
  python3 -B -m fineprint liveness --run-id ID --approve ID:MAX --results runs/HELD-OUT
  python3 -B -m fineprint propose --results runs/HELD-OUT --open-status runs/ID [--issued-at now|TIME]
  python3 -B -m fineprint review --proposal proposals/P.json
  python3 -B -m fineprint gate-decide --proposal proposals/P.json --fingerprint SHA \\
                                      --verdict "BOARD KEY=approve|refuse|defer" ... [--acknowledge "BOARD KEY"] \\
                                      --approver NAME
  python3 -B -m fineprint deliberate --cases eval/deliberate/cases.json --run-id ID [--labels labels/labels.tsv ...]
  python3 -B -m fineprint controlled-failure --run-id ID --posting PATH --reply PATH (--label PATH | --unlabelled)

collect and liveness touch the network, and run calls Claude (and, with --lookups, a posting's own
address), each only inside the approval it is given; a replay calls nothing. Exit codes: collect,
run and liveness 0 finished, 1 error, 3 incomplete, 4 budget-exhausted (JS5's); gate-decide
0 accepted, 1 not accepted; the other commands 0 done, 1 refused; 2 is a usage error. Files are
written only inside the project folder, and an existing output is never replaced (the gate's
decision log is only appended to). deliberate runs only PLANTED replies and lookup answers through
the real code, and controlled-failure one PLANTED reply on one SYNTHETIC posting; both label
everything they write and print PLANTED, and neither builds a transport. Every command writes its
output as UTF-8, also on Windows."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath

from fineprint import collect, decide, deliberate, exposure, gate, labelpage, liveness, prompt, recheck, sample, score
from fineprint import controlled_failure, labelfile
from fineprint import run as run_module
from fineprint.boards import CAPTURE_BOARDS
from fineprint.policy import RUN_ID, NetworkApproval, NetworkPolicy
from fineprint.transport import ClaudeCode
from jobwatch import corpus, net, variants
from jobwatch.errors import PolicyDenied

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


def _verdict(text):
    """("BOARD KEY", verdict) from "BOARD KEY=approve|refuse|defer"; an Ashby key is a URL, so the
    verdict is split off at the last '='."""
    key, separator, verdict = str(text).rpartition("=")
    if not separator or not key.strip() or verdict not in gate.VERDICTS:
        raise argparse.ArgumentTypeError(f'a verdict looks like "BOARD KEY=approve", "...=refuse" or "...=defer", '
                                         f'not {text!r}')
    return key, verdict


def _issued_at(text):
    if text != "now":
        try:
            gate.parse_time(text)
        except ValueError as error:
            raise argparse.ArgumentTypeError(f"now, or {error}") from None
    return text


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
    try:
        items, _boards = corpus.load(capture_dir)
    except (OSError, ValueError, KeyError, corpus.CorpusError) as error:
        raise Refused(f"an input could not be read: {error}") from None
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
    if result["passed"]:
        verdict = "PASS"
    elif any(line["status"] == "fail" for line in result["lines"]):
        verdict = "FAIL"
    elif result["labels_line"]["status"] != "pass":
        verdict = "not passed (the labels file is not the one the run recorded)"
    else:
        verdict = "not passed (lines not checked)"
    print(f"score {run_rel}: {verdict}: {result['agreed']} of {result['scored']} scored rows agree "
          f"({result['required']} needed); wrote {out_rel}")
    return 0


def _results_of(root, text):
    """(the run folder as given, its results) for a run's results.json."""
    rel, folder = _inside(root, text, "--results")
    if not (folder / "results.json").is_file():
        raise Refused(f"{rel}: no results.json there, so it is not a run")
    try:
        results = json.loads((folder / "results.json").read_bytes())["results"]
        if not isinstance(results, list) or not all(isinstance(found, dict) for found in results):
            raise TypeError("its results are not a list of posting results")
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Refused(f"{rel}/results.json could not be read: {error}") from None
    return rel, results


def _outcome(found):
    decision = found.get("decision")
    return decision.get("outcome") if isinstance(decision, dict) else None


def _in_label_order(results):
    return sorted(results, key=lambda found: run_module.label_order(found.get("label_id")))


def _liveness(args, *, root, get, clock, sleep, wall, **_):
    results_rel, results = _results_of(root, args.results)
    needing = _in_label_order(found for found in results
                              if _outcome(found) in decide.OUTCOMES and _outcome(found) != gate.RULED_OUT)
    if not needing:
        raise Refused(f"no result in {results_rel} needs a verdict (each is ruled out or has no decision); "
                      f"nothing to check")
    postings = [{"label_id": found.get("label_id"), "board": (found.get("posting") or {}).get("board"),
                 "key": (found.get("posting") or {}).get("key")} for found in needing]
    clock = clock or time.monotonic
    if get is None:
        def get(url, deadline):
            return net.https_get(url, deadline, clock=clock)
    result = liveness.check_open(postings, args.run_id, root, args.approve, get=get, clock=clock,
                                 sleep=sleep or time.sleep, wall=wall or collect.utc_now)
    print(f"liveness {result['run_id']}: {result['exit']}: {result['reason']}")
    for entry in result["postings"]:
        print(f"  {entry['label_id']} {entry['board']} {entry['key']}: {entry['state']} ({entry['reason']})")
    if result["folder"]:
        print(f"  used {result['used']['requests']} of {args.approve.max_requests} approved requests")
        print(f"  evidence: {result['folder']}/open-status.json, {result['folder']}/raw/")
    return EXIT_CODES[result["exit"]]


def _propose(args, *, root, wall, **_):
    results_rel, results = _results_of(root, args.results)
    status_rel, status_folder = _inside(root, args.open_status, "--open-status")
    if not (status_folder / "open-status.json").is_file():
        raise Refused(f"{status_rel}: no open-status.json there; run the liveness command first")
    try:
        status = json.loads((status_folder / "open-status.json").read_bytes())
        run_id, checked = status["run_id"], [entry for entry in status["postings"] if isinstance(entry, dict)]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Refused(f"{status_rel}/open-status.json could not be read: {error}") from None
    if run_id != PurePosixPath(status_rel).name:
        raise Refused(f"{status_rel}/open-status.json names run {run_id!r}, not {PurePosixPath(status_rel).name!r}")
    decided = _in_label_order(found for found in results if _outcome(found) in decide.OUTCOMES)
    if not decided:
        raise Refused(f"no result in {results_rel} has a decision; nothing to propose")
    by_pair = {(entry.get("board"), entry.get("key")): entry for entry in checked}
    issued_at = (wall or collect.utc_now)() if args.issued_at == "now" else args.issued_at
    batches = [decided[start:start + gate.MAX_POSTINGS] for start in range(0, len(decided), gate.MAX_POSTINGS)]
    made, unchecked = [], []
    for number, batch in enumerate(batches, start=1):
        proposal_id = f"{run_id}-p{number}"
        json_rel, json_path = _new_output(root, f"proposals/{proposal_id}.json", "a proposal")
        page_rel, page_path = _new_output(root, f"proposals/{proposal_id}.md", "a proposal's page")
        copies = []
        for found in batch:
            posting = found.get("posting") or {}
            entry = by_pair.get((posting.get("board"), posting.get("key")))
            copy = dict(found)
            if entry is not None:
                copy["open_status"] = {"run_id": run_id, **{key: entry.get(key) for key in
                                                            ("state", "checked_at", "source", "http", "reason",
                                                             "evidence")}}
            elif _outcome(found) != gate.RULED_OUT:
                unchecked.append(str(found.get("label_id")))
            copies.append(copy)
        try:
            proposal = gate.new_proposal(proposal_id, copies, issued_at=issued_at)
        except ValueError as error:
            raise Refused(f"proposal {proposal_id} could not be made: {error}") from None
        made.append((json_path, page_rel, page_path, proposal))
    for json_path, _page_rel, page_path, proposal in made:      # every output was checked to be new first
        _write_new(json_path, _json_bytes(proposal))
        _write_new(page_path, gate.review_page(proposal)[0].encode("utf-8"))
    print(f"propose: {len(decided)} postings from {results_rel} in {len(made)} proposals of at most "
          f"{gate.MAX_POSTINGS}, issued {issued_at}, expiring {made[0][3]['expires_at']} (24 hours)")
    for _json_path, page_rel, _page_path, proposal in made:
        _page, fingerprint = gate.review_page(proposal)
        needing = sum(1 for entry in proposal["postings"] if _outcome(entry["result"]) != gate.RULED_OUT)
        print(f"  {page_rel}: {len(proposal['postings'])} postings, {needing} need a verdict; "
              f"SHA-256 of the page: {fingerprint}")
    if unchecked:
        print(f"  no open status in {status_rel} for {', '.join(unchecked)}: gate-decide will defer them")
    skipped = len(results) - len(decided)
    if skipped:
        print(f"  {skipped} results in {results_rel} have no decision and are not proposed")
    return 0


def _review(args, *, root, **_):
    rel, path = _existing_file(root, args.proposal, "--proposal")
    try:
        proposal = json.loads(path.read_bytes())
        page, fingerprint = gate.review_page(proposal)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise Refused(f"{rel} could not be read as a proposal: {error}") from None
    print(page)
    print(f"SHA-256 of this page: {fingerprint}")
    print(f"To decide: python3 -B -m fineprint gate-decide --proposal {rel} --fingerprint {fingerprint} "
          f"--verdict \"BOARD KEY=approve|refuse|defer\" ... [--acknowledge \"BOARD KEY\"] "
          f"--approver \"{gate.SOLE_APPROVER}\"")
    return 0


def _gate_decide(args, *, root, wall, **_):
    rel, path = _existing_file(root, args.proposal, "--proposal")
    verdicts = {}
    for key, verdict in args.verdict:
        if key in verdicts:
            raise Refused(f"--verdict names {key} twice", 2)
        verdicts[key] = verdict
    try:
        proposal = json.loads(path.read_bytes())
    except (OSError, ValueError) as error:
        raise Refused(f"{rel} could not be read: {error}") from None
    now = (wall or collect.utc_now)()
    try:
        outcome = gate.decide(proposal, fingerprint=args.fingerprint, verdicts=verdicts, acknowledged=args.acknowledge,
                              approver=args.approver, now=now, root=root)
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise Refused(f"{rel} could not be decided: {error}") from None
    name = proposal.get("proposal_id")
    if outcome["accepted"]:
        print(f"gate-decide {name}: accepted at {now} by {args.approver}")
        for bucket, label in (("shortlisted", "shortlisted"), ("deferred", "deferred"), ("refused", "refused"),
                              ("ruled_out", "ruled out (no verdict needed)")):
            if outcome[bucket]:
                print(f"  {label}: {'; '.join(outcome[bucket])}")
        print("  reasons:")
    else:
        print(f"gate-decide {name}: not accepted at {now}; nothing was shortlisted")
    for reason in outcome["reasons"]:
        print(f"    {reason}" if outcome["accepted"] else f"  {reason}")
    if outcome["shortlisted"]:
        print(f"  wrote {gate.SHORTLIST}")
    print(f"  logged in {gate.DECISIONS}")
    return 0 if outcome["accepted"] else 1


def _deliberate(args, *, root, **_):
    cases_rel, cases_path = _existing_file(root, args.cases, "--cases")
    try:
        cases = json.loads(cases_path.read_bytes())["cases"]
        waiting = deliberate.unpicked(cases)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise Refused(f"{cases_rel} could not be read: {error}") from None
    if waiting:
        raise Refused(f"{cases_rel}: case {', '.join(str(n) for n in waiting)} has no posting or plant yet; "
                      f"{deliberate.NOT_PICKED}")
    if not RUN_ID.fullmatch(args.run_id):
        raise Refused(f"invalid run ID {args.run_id!r}: letters, digits, '.', '_' or '-'", 2)
    out_rel, out_dir = _new_output(root, f"runs/{args.run_id}", "--run-id")
    _schema_rel, schema_path = _existing_file(root, args.schema, "--schema")
    _conventions_rel, conventions_path = _existing_file(root, args.conventions, "--conventions")
    _sample_rel, sample_path = _existing_file(root, args.sample, "--sample")
    labels, label_files = {}, []
    try:
        schema = json.loads(schema_path.read_bytes())
        conventions = score.load_conventions(conventions_path)
        for text in args.labels or ["labels/labels.tsv"]:
            rel, path = _existing_file(root, text, "--labels")
            rows = score.load_labels(path, schema, conventions)
            twice = sorted(set(rows) & set(labels), key=run_module.label_order)
            if twice:
                raise Refused(f"{rel} labels {', '.join(twice)} again")
            labels.update(rows)
            label_files.append(_file_entry(root, rel))
        drawn = json.loads(sample_path.read_bytes())
        capture = drawn["inputs"]["capture"]
        capture_folder, expected = capture["folder"], capture["trace"]["sha256"]
        in_sample = {item["label_id"]: (item["board"], item["key"]) for item in drawn["items"]}
        background = json.loads((Path(root) / "persona" / "alex_background.json").read_bytes())["background"]
        field_rules = decide.load_field_rules(Path(root) / "contract" / "field-rules.json")
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Refused(f"an input could not be read: {error}") from None
    capture_rel, capture_dir = _capture(root, capture_folder)
    if _file_entry(root, f"{capture_rel}/trace.json")["sha256"] != expected:
        raise Refused(f"{capture_rel}/trace.json is not the capture the sample was drawn from (its SHA-256 differs)")
    try:
        items, _boards = corpus.load(capture_dir)
    except (OSError, ValueError, KeyError, TypeError, corpus.CorpusError) as error:
        raise Refused(f"the capture {capture_rel} could not be read: {error}") from None
    captured = {}
    for item in items:
        captured.setdefault((item.board, item.key), {"board": item.board, "key": item.key, "title": item.title,
                                                     "location": item.location, "description": item.description,
                                                     "captured_at": item.captured_at})
    postings, real = {}, {}
    for case in cases:
        n, named = case.get("case"), case.get("posting")
        if not isinstance(named, dict):
            continue                                    # run_cases names the problem
        pair = (named.get("board"), named.get("key"))
        if pair not in captured:
            raise Refused(f"case {n}: {pair[0]} {pair[1]} is not in the capture {capture_rel}")
        if in_sample.get(named.get("label_id"), pair) != pair:
            raise Refused(f"case {n}: {named.get('label_id')} is {' '.join(in_sample[named['label_id']])} in the "
                          f"sample, not {pair[0]} {pair[1]}")
        postings[pair] = captured[pair]
        if case.get("real_run"):
            real_rel, real_dir = _inside(root, str(case["real_run"]), f"case {n} real_run")
            try:
                results = json.loads((real_dir / "results.json").read_bytes())["results"]
                found = [r for r in results if isinstance(r, dict) and r.get("label_id") == named.get("label_id")
                         and (r.get("posting") or {}).get("key") == pair[1]]
            except (OSError, ValueError, KeyError, TypeError) as error:
                raise Refused(f"case {n}: {real_rel}/results.json could not be read: {error}") from None
            if not found or found[0].get("decision") is None:
                raise Refused(f"case {n}: {real_rel} has no reading of {named.get('label_id')}")
            real[n] = found[0]
    try:
        results = deliberate.run_cases(cases, postings, background, labels, field_rules=field_rules, real=real)
    except ValueError as error:
        raise Refused(str(error)) from None
    inputs = {"cases": _file_entry(root, cases_rel), "labels": label_files,
              "capture": {"folder": capture_rel, "trace_sha256": expected}}
    document = deliberate.document(args.run_id, results, inputs=inputs)
    out_dir.mkdir(parents=True)
    _write_new(out_dir / "deliberate.json", _json_bytes(document))
    _write_new(out_dir / "DELIBERATE.md", deliberate.report_md(document).encode("utf-8"))
    handled = [case["handled"] for case in results]
    print(f"PLANTED deliberate {args.run_id}: {document['caught']} of {len(results)} planted faults caught; handled "
          f"by the real reading: {sum(1 for h in handled if h is True)} yes, {sum(1 for h in handled if h is False)} "
          f"no, {sum(1 for h in handled if h is None)} not known")
    for case in results:
        print(f"PLANTED   case {case['case']} ({case['posting']['label_id']}): caught {deliberate.word(case['caught'])}; "
              f"handled {deliberate.word(case['handled'])}")
    print(f"PLANTED   evidence: {out_rel}/DELIBERATE.md, {out_rel}/deliberate.json "
          f"(score --deliberate {out_rel} reads it)")
    return 0


def _marked(root, text, what, check):
    """(the file's JSON, {"path", "sha256"} of the bytes read) for a posting or reply file that passes
    `check`, which wants its marker ("SYNTHETIC" or "PLANTED")."""
    rel, path = _existing_file(root, text, what)
    try:
        data = path.read_bytes()
        found = json.loads(data)
    except (OSError, ValueError) as error:
        raise Refused(f"{what} {rel} could not be read: {error}") from None
    try:
        check(found)
    except ValueError as error:
        raise Refused(f"{what} {rel}: {error}") from None
    return found, {"path": rel, "sha256": hashlib.sha256(data).hexdigest()}


def _controlled_failure(args, *, root, **_):
    """The student's premortem (fineprint/controlled_failure.py). Every check comes before anything is
    written; the transport and the request function it is given are never used."""
    if not RUN_ID.fullmatch(args.run_id):
        raise Refused(f"invalid run ID {args.run_id!r}: letters, digits, '.', '_' or '-'", 2)
    out_rel, _out_dir = _new_output(root, f"runs/{args.run_id}", "--run-id")
    policy = NetworkPolicy(root, args.run_id, [], None)          # writes only inside runs/<ID>/, as a run's
    try:
        folder = policy.check_write(out_rel)
    except PolicyDenied as denied:
        raise Refused(f"{out_rel} cannot be written: {denied}") from None
    posting, posting_entry = _marked(root, args.posting, "--posting", controlled_failure.check_posting)
    planted, reply_entry = _marked(root, args.reply, "--reply", controlled_failure.check_plant)
    label_id = label = label_entry = None
    if args.label is not None:
        label_rel, label_path = _existing_file(root, args.label, "--label")
        try:
            schema = json.loads((Path(root) / run_module.SCHEMA_PATH).read_bytes())
            conventions = score.load_conventions(Path(root) / run_module.CONVENTIONS_PATH)
            rows = labelfile.checked_rows(label_path, schema, conventions)
        except labelfile.LabelFileError as error:
            raise Refused(f"--label {label_rel} must hold one complete, valid row: {error}") from None
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise Refused(f"--label {label_rel} could not be checked with {run_module.SCHEMA_PATH} and "
                          f"{run_module.CONVENTIONS_PATH}: {error}") from None
        if len(rows) != 1:
            raise Refused(f"--label {label_rel} holds {len(rows)} label rows; the controlled failure is scored "
                          f"against exactly one")
        [(label_id, label)] = rows.items()
        label_entry = {**_file_entry(root, label_rel), "label_id": label_id}
    try:
        background = json.loads((Path(root) / "persona" / "alex_background.json").read_bytes())["background"]
        field_rules = decide.load_field_rules(Path(root) / "contract" / "field-rules.json")
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Refused(f"an input could not be read: {error}") from None
    reading = controlled_failure.read(posting, planted, background, field_rules=field_rules)
    scored = None if label is None else controlled_failure.score_against(label_id, label, reading)
    document = controlled_failure.document(args.run_id, inputs={"posting": posting_entry, "reply": reply_entry,
                                                                "label": label_entry},
                                           posting=posting, reading=reading, label=label, scored=scored)
    summary = controlled_failure.summary(document)
    files = ((controlled_failure.RESULT, _json_bytes(document)),
             (controlled_failure.TRACE, _json_bytes(controlled_failure.trace_document(args.run_id, posting, reading))),
             (controlled_failure.SUMMARY, summary.encode("utf-8")))
    try:
        folder.mkdir(parents=True)
        for name, data in files:
            run_module._write_file(policy, f"{out_rel}/{name}", data)          # run.py's whole-or-nothing write
    except (OSError, run_module.WriteFailed) as error:
        said = str(error).replace(str(Path(root).resolve()), "<project>")
        raise Refused(f"the evidence could not be written to {out_rel}: {said}") from None
    print(summary, end="")
    return 0


def _parser():
    parser = argparse.ArgumentParser(prog="python3 -B -m fineprint",
                                     description="Fine Print: capture, sampling, labelling, the agent's runs and the gate.")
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

    mark = commands.add_parser("score", help="score a run against the committed labels by the student's rule 10")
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

    alive = commands.add_parser("liveness", help="check that the postings needing a verdict are still open "
                                                 "(the network), before a gate session")
    alive.add_argument("--run-id", required=True, help="a new name for this check's folder under runs/")
    alive.add_argument("--approve", type=_approval, metavar="RUN_ID:MAX",
                       help="the student's approval: this check's ID and the most requests it may send")
    alive.add_argument("--results", required=True, metavar="runs/HELD-OUT", help="the run whose results need verdicts")
    alive.set_defaults(handler=_liveness)

    offer = commands.add_parser("propose", help="make the gate's proposals: at most 8 postings each, in label order")
    offer.add_argument("--results", required=True, metavar="runs/HELD-OUT", help="the run whose results are proposed")
    offer.add_argument("--open-status", required=True, metavar="runs/ID", help="the liveness check to attach")
    offer.add_argument("--issued-at", type=_issued_at, default="now", metavar="now|TIME",
                       help="when the proposals are issued: now (the default) or YYYY-MM-DDTHH:MM:SSZ (UTC)")
    offer.set_defaults(handler=_propose)

    show = commands.add_parser("review", help="print a proposal's review page and the SHA-256 a decision must give")
    show.add_argument("--proposal", required=True, metavar="proposals/P.json")
    show.set_defaults(handler=_review)

    verdict = commands.add_parser("gate-decide", help="the approver's decision on a proposal, bound to its page")
    verdict.add_argument("--proposal", required=True, metavar="proposals/P.json")
    verdict.add_argument("--fingerprint", required=True, metavar="SHA",
                         help="the SHA-256 of the page that was read, as review printed it")
    verdict.add_argument("--verdict", type=_verdict, action="append", default=[], metavar='"BOARD KEY=VERDICT"',
                         help="approve, refuse or defer one posting; repeat for each")
    verdict.add_argument("--acknowledge", action="append", default=[], metavar='"BOARD KEY"',
                         help="acknowledge a posting's sponsorship unknown; repeat for each")
    verdict.add_argument("--approver", required=True, help="who decides (the sole approver, rule 11)")
    verdict.set_defaults(handler=_gate_decide)

    plant = commands.add_parser("deliberate", help="the six deliberate failure cases: PLANTED faults through the "
                                                   "real checks (no model call)")
    plant.add_argument("--cases", default="eval/deliberate/cases.json", help="the cases, with their PLANTED faults")
    plant.add_argument("--run-id", required=True, help="a new name for this run's folder under runs/")
    plant.add_argument("--labels", action="append", metavar="FILE",
                       help="the student's committed labels (default labels/labels.tsv); repeat for "
                            "labels/deliberate-labels.tsv")
    plant.add_argument("--sample", default="eval/sample.json", help="the sample, which names the capture")
    plant.add_argument("--schema", default="labels/schema.json", help="the label columns")
    plant.add_argument("--conventions", default="labels/conventions.json", help="the student's label conventions")
    plant.set_defaults(handler=_deliberate)

    fail = commands.add_parser("controlled-failure", help="the student's premortem: one PLANTED reply on a SYNTHETIC "
                                                          "posting through the real checks (no model call)")
    fail.add_argument("--run-id", required=True, help="a new name for this run's folder under runs/")
    fail.add_argument("--posting", required=True, metavar="PATH", help='the posting, marked "SYNTHETIC": true')
    fail.add_argument("--reply", required=True, metavar="PATH",
                      help='the reply, {"PLANTED": true, "reply": {"actions": [...]}}')
    scoring = fail.add_mutually_exclusive_group(required=True)
    scoring.add_argument("--label", metavar="PATH", help="the committed label file, one row, to score against")
    scoring.add_argument("--unlabelled", action="store_true", help="report the decision without scoring it")
    fail.set_defaults(handler=_controlled_failure)
    return parser


def _utf8_output():
    """Write the commands' output as UTF-8: they print posting text ("→", "’"), which a Windows
    console or a redirected output in cp1252 cannot encode. A stream without reconfigure (a test's
    StringIO) is left as it is."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def main(argv=None, *, root=None, get=None, clock=None, sleep=None, wall=None, transport=None, cli_version=None):
    _utf8_output()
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
