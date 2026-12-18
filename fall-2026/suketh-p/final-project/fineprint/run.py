"""Running one split of the sample, live within an approval or replayed (DESIGN.md 5.4, 5.5, 5.7
and 5.9; Phase 2 plan, Task 9).

  python3 -B -m fineprint run --split development|held-out --run-id ID --approve ID:MAX_CALLS [--lookups N]
  python3 -B -m fineprint run --split development|held-out --run-id ID --replay runs/OLD

Before any posting is read, a run is refused (exit error, nothing written) unless:
- a live run has an approval naming this run, with at most 150 model calls; a replay has none;
- the run's folder, runs/<ID>/, does not exist yet;
- the labels file has a complete, valid row for every posting of the split, checked as the scorer
  checks it (labelfile.checked_rows: labels/schema.json and the student's conventions,
  labels/conventions.json); its SHA-256 goes into results.json, so the labels are fixed before any
  result is seen, and the scorer passes the run only with that file;
- for held-out, eval/frozen-prompt.json names the prompt as it is now (version and SHA-256);
- every posting of the split is in the capture the sample was drawn from (trace.json's SHA-256);
- the state can be read, and each posting it says was read has its result file.

A live run reads the split's postings in label-ID order with loop.read_posting: one `claude -p`
call per turn (transport.ClaudeCode), each reply saved before it is parsed. A posting this split
has read already, in an earlier run, is not read again: its result is carried and stands (DESIGN
5.9). On the development split that holds only while the prompt is the one that read it: tuning
happens there (DESIGN 5.4), so a development posting read with another prompt (version or SHA-256)
is read again, and the state then points to the new result. The run stops on:
- the approval's call limit, the day cap (150 calls per UTC day, counted in the state before each
  call is made) or 60 postings read: budget-exhausted;
- 60 minutes: incomplete;
- two postings in a row ending with model-error: error;
- a call to Claude that failed (the posting's loop ended call-failed: no reply came back, the
  claude command exited with an error, or its output was not a reply envelope, as when it reports
  a usage limit): error, at once. A failed call is not the model's answer, so the posting is
  stopped, not read (review fix 8, 2026-12-13).
A posting stopped part-way has no result and is read again by a resumed run. A stopped posting
keeps how its loop ended and its trace in results.json, never a decision.

A replay reads the postings the original run had results for from the saved replies and lookups of
the runs that read them, with no model call and no request, and says whether every decision
equals the original's. A posting the original run stopped on a failed call is replayed too: its
saved reply (no return code) fails the same way, and the replay stops there. It never reads or writes the state, and a replay that cannot answer
(transport.ReplayError) stops it with error, never as a model error.

Files, written only inside runs/<ID>/ (NetworkPolicy.check_write) and the state file:
  replies/<label_id>-t<n>.json   each reply, saved before it is parsed (live)
  lookups/<label_id>.json        a lookup's answer; lookups/<label_id>.body.gz is its body,
                                 gzipped, saved and hashed before it is read (live)
  results/<label_id>.json        a posting's result, written as soon as its loop ends
  trace.jsonl                    one line per event: start, call, lookup, posting, stop, end
  results.json                   the run: exit, budgets, inputs and every posting's result
  RESULTS.md                     counts only, for a person

Claude Code's calls where the plan is silent: a posting's result also keeps the approval and the
budget it was read with, because both are in its prompts and a replay must send the same prompts;
a reply the transport could not get is saved as a reply with no return code, so a replay reads
the same failure; results have a status (read, carried, replayed, stopped, not read) and the
run they were read in (read_in); a live lookup's 200 is open whatever its body, as the plan says,
and its text is compared when the body is a Greenhouse job; and a fault in the code ends the run
with error and its traceback in trace.jsonl, so the evidence so far is still written."""

import gzip
import hashlib
import json
import os
import traceback
from pathlib import Path

from fineprint import labelfile, prompt
from fineprint.decide import OUTCOMES
from fineprint.labelfile import label_order
from fineprint.loop import DEFAULT_BUDGET, read_posting, text_sha256
from fineprint.policy import RUN_ID, NetworkApproval, NetworkPolicy, own_address
from fineprint.sample import SPLITS
from fineprint.state import State, StateConflict
from fineprint.transport import (MODEL, Replay, ReplayError, ReplayMismatch, ReplayMissing, Reply, ReplyStore,
                                 TransportError, result_text, utc_now)
from jobwatch import corpus, net
from jobwatch.errors import InputError, PolicyDenied, StateError
from jobwatch.evidence import plain

RUN_SCHEMA = "fineprint-run/1"
RESULT_SCHEMA = "fineprint-posting-result/1"
LOOKUP_SCHEMA = "fineprint-lookup/1"
TRACE_SCHEMA = "fineprint-run-trace/1"
MAX_CALLS = 150                  # the most model calls one approval may allow
DAY_CAP = 150                    # model calls per UTC day, on the student's login
MAX_POSTINGS = 60                # postings read in one run
RUN_SECONDS = 3600.0             # 60 minutes
MODEL_ERRORS_IN_A_ROW = 2
LOOKUP_SECONDS = 10.0
STATE_PATH = "state/fineprint.json"
FROZEN_PROMPT = "eval/frozen-prompt.json"
SCHEMA_PATH = "labels/schema.json"
CONVENTIONS_PATH = "labels/conventions.json"
EXITS = ("finished", "incomplete", "budget-exhausted", "error")
STATUSES = ("read", "carried", "replayed", "stopped", "not read")
OUTCOME_KEYS = ("exit", "decision", "resolved", "unresolved", "refusals", "turns", "trace", "reason")
ENTRY_KEYS = ("label_id", "board", "key", "split", "stratum", "status", "read_in", "posting", "approval",
              "budget", "calls") + OUTCOME_KEYS


class RunStop(Exception):
    """A run budget ran out before the next model call; the run ends with `exit`."""

    def __init__(self, exit_, reason):
        super().__init__(reason)
        self.exit, self.reason = exit_, reason


class WriteFailed(Exception):
    """A file the run needs could not be written; the run ends with error."""


class _Refused(Exception):
    """A check before reading failed; nothing was read or written."""


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _json(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _last_line(text):
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
    return lines[-1][:200] if lines else ""


def reply_text(reply):
    """A saved reply's text, or TransportError: no reply (stopped at the time limit, or the call
    could not be made), a non-zero exit, or output that is not a reply envelope. A live run and a
    replay both read a reply through this, so a replayed failure is worded as the original was."""
    if reply.returncode is None:
        raise TransportError(f"claude -p gave no reply: {_last_line(reply.stderr) or 'no output'}")
    if reply.returncode != 0:
        detail = _last_line(reply.stderr) or _last_line(reply.stdout)
        raise TransportError(f"claude -p exited with code {reply.returncode}" + (f": {detail}" if detail else ""))
    return result_text(reply.stdout)


def _write_file(policy, path, data, *, replace=True):
    """Write a file inside the run's folder through the policy, whole or not at all."""
    try:
        target = policy.check_write(path)
        temp = policy.check_write(f"{target}.partial")
        if target.exists() and not replace:
            return target
        target.parent.mkdir(parents=True, exist_ok=True)
        temp.write_bytes(data)
        os.replace(temp, target)
        return target
    except (OSError, PolicyDenied) as error:
        raise WriteFailed(f"a required write failed: {error}") from None


# Model calls and lookups for one posting -------------------------------------------------------

def live_send(transport, store, label_id, cli_version, *, before_call=None, check_path=None, wall=utc_now):
    """send(system, user) for one posting in a live run; turns are numbered from 1. Each call: the
    reply's path checked, before_call() (it may stop the run), the call, the reply saved, and only
    then its text read. A call the transport could not make is saved as a reply with no return
    code and its error, so the loop and a replay both see the same failure."""
    turn = 0

    def send(system, user):
        nonlocal turn
        turn += 1
        if check_path is not None:
            check_path(store.path(label_id, turn))
        if before_call is not None:
            before_call()
        started_at = wall()
        try:
            reply = transport.send(system, user)
        except TransportError as error:
            reply = Reply(None, "", f"[fineprint] {error}", started_at, wall())
        store.save(label_id, turn, system, user, reply, cli_version)
        return reply_text(reply)

    return send


def replay_send(replay, label_id, *, on_reply=None):
    """send(system, user) from a run's saved replies; turns are numbered from 1. A missing reply
    or a changed prompt raises transport.ReplayError, which the loop never treats as a model error."""
    turn = 0

    def send(system, user):
        nonlocal turn
        turn += 1
        reply = replay.send_for(label_id, turn, system, user)
        if on_reply is not None:
            on_reply()
        return reply_text(reply)

    return send


def _answer(record):
    return {"http": record.get("http"), "state": record.get("state"), "text_sha256": record.get("text_sha256"),
            "checked_at": record.get("checked_at")}


def _job_text_sha256(body):
    """The SHA-256 of a Greenhouse job's content as plain text (as loop.text_sha256 reads a posting),
    or None when the body is not a job with content."""
    try:
        job = json.loads(body)
    except ValueError:
        return None
    content = job.get("content") if isinstance(job, dict) else None
    return _sha256(plain(content).encode("utf-8")) if isinstance(content, str) else None


def lookup_state(status):
    """A lookup's state from the HTTP status at a posting's own address (INTERFACE.md): a 404 or 403
    is gone, a 200 is open, anything else is unverified."""
    if status in (403, 404):
        return "gone"
    return "open" if status == 200 else "unverified"


def live_lookup(policy, get, run_dir, label_id, *, clock, wall, on_lookup=None):
    """lookup(url) for one posting in a live run: one GET of the posting's own address, inside the
    run's network policy (its approval allows the run's --lookups requests). What came back is
    saved before it is read: lookups/<label_id>.body.gz (the body, gzipped) and
    lookups/<label_id>.json (status, state, the body's SHA-256, the time). A 404 or 403 is gone,
    a 200 is open, anything else (another status, a timeout, a dropped connection) is unverified."""
    folder = Path(run_dir) / "lookups"

    def lookup(url):
        meta = folder / f"{label_id}.json"
        record = {"schema": LOOKUP_SCHEMA, "label_id": label_id, "url": url}
        try:
            policy.check_request("GET", url)
        except PolicyDenied as denied:
            record["refused"] = {"rule": denied.rule, "detail": denied.detail}
            _write_file(policy, meta, _json(record), replace=False)
            raise
        policy.count_request()
        record.update(http=None, state="unverified", sha256=None, bytes=None, raw=None, text_sha256=None,
                      reason=None)
        try:
            response = get(url, clock() + LOOKUP_SECONDS)
        except net.Timeout:
            record["reason"] = "timeout"
        except net.ConnectionFailed as error:
            record["reason"] = f"connection failed: {error}"
        else:
            raw = f"lookups/{label_id}.body.gz"
            _write_file(policy, Path(run_dir) / raw, gzip.compress(response.body, mtime=0))
            record.update(http=response.status, sha256=_sha256(response.body), bytes=len(response.body), raw=raw)
            record["state"] = lookup_state(response.status)
            if record["state"] == "open":
                record["text_sha256"] = _job_text_sha256(response.body)
            elif record["state"] == "unverified":
                record["reason"] = f"HTTP {response.status}"
        record["checked_at"] = wall()
        _write_file(policy, meta, _json(record))
        if on_lookup is not None:
            on_lookup(record)
        return _answer(record)

    return lookup


def replay_lookup(run_dir, label_id, *, on_lookup=None):
    """lookup(url) from the answer a live run saved for this posting, with no request. The saved
    body is checked against its SHA-256 first."""
    folder = Path(run_dir) / "lookups"

    def lookup(url):
        meta = folder / f"{label_id}.json"
        try:
            record = json.loads(meta.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise ReplayMissing(f"no saved lookup for {label_id} (lookups/{meta.name})") from None
        except ValueError as error:
            raise ReplayMismatch(f"lookups/{meta.name} is not JSON ({error})") from None
        if record.get("url") != url:
            raise ReplayMismatch(f"lookups/{meta.name} answered {record.get('url')!r}, not {url!r}")
        refused = record.get("refused")
        if isinstance(refused, dict):
            raise PolicyDenied(str(refused.get("rule")), str(refused.get("detail")))
        if record.get("raw") is not None:
            body_path = folder / f"{label_id}.body.gz"
            try:
                body = gzip.decompress(body_path.read_bytes())
            except (OSError, EOFError) as error:
                raise ReplayMissing(f"lookups/{body_path.name} could not be read ({error})") from None
            if _sha256(body) != record.get("sha256"):
                raise ReplayMismatch(f"lookups/{body_path.name} does not match the SHA-256 in lookups/{meta.name}")
        if on_lookup is not None:
            on_lookup(record)
        return _answer(record)

    return lookup


# One run --------------------------------------------------------------------------------------

class _Run:
    """What one run has done so far."""

    def __init__(self, run_id, split, root, mode, approval, lookups, clock, wall, cli_version):
        self.run_id, self.split, self.root, self.mode = run_id, split, root, mode
        self.approval, self.lookups, self.clock, self.wall = approval, lookups, clock, wall
        self.started, self.started_at = clock(), wall()
        self.rel = f"runs/{run_id}"
        self.folder = None                        # the run folder's Path, once this run has created it
        self.policy = None
        self.calls = self.posting_calls = self.lookups_used = 0
        self.seq = 0
        live = mode == "live"
        self.result = {
            "schema": RUN_SCHEMA, "run_id": run_id, "split": split, "mode": mode, "exit": None, "reason": None,
            "approval": str(approval) if live and isinstance(approval, NetworkApproval) else None,
            "lookups_approved": lookups if live else 0,
            "started_at": self.started_at, "ended_at": None,
            "budget": {"calls": approval.max_requests if live and isinstance(approval, NetworkApproval) else None,
                       "calls_per_run": MAX_CALLS, "calls_per_day": DAY_CAP, "postings": MAX_POSTINGS,
                       "run_seconds": RUN_SECONDS, "model_errors_in_a_row": MODEL_ERRORS_IN_A_ROW,
                       "per_posting": dict(DEFAULT_BUDGET)},
            "used": {"calls": 0, "lookups": 0, "seconds": 0.0},
            "folder": None, "model": MODEL, "cli_version": cli_version if live else None,
            "prompt": {"version": prompt.PROMPT_VERSION, "sha256": prompt.version_sha256()},
            "labels": None, "capture": None, "replay": None, "counts": None, "results": []}

    def said(self, error):
        """An error's words without the project's absolute path (it would carry a user name)."""
        return str(error).replace(str(self.root), "<project>")

    def event(self, event):
        """Append one line to trace.jsonl (once the folder exists)."""
        if self.folder is None:
            return
        self.seq += 1
        line = json.dumps({"seq": self.seq, "at": self.wall(), **event}, ensure_ascii=False) + "\n"
        try:
            path = self.policy.check_write(f"{self.rel}/trace.jsonl")
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(line)
        except (OSError, PolicyDenied) as error:
            raise WriteFailed(f"a required write failed: {self.said(error)}") from None

    def refused(self, reason):
        self.result.update(exit="error", reason=f"{reason}; nothing was read", ended_at=self.wall())
        self.result["used"]["seconds"] = round(self.clock() - self.started, 3)
        return self.result


def _failed_call(outcome):
    """What a stopped posting keeps of a loop that ended call-failed: how it ended, its refusals and
    its trace, never a decision or a record (the failure is not the model's answer)."""
    return {**outcome, "decision": None, "resolved": None, "unresolved": None}


def _entry(item, posting, *, status, read_in=None, approval=None, budget=None, calls=0, outcome=None):
    entry = {"label_id": item["label_id"], "board": item["board"], "key": item["key"], "split": item["split"],
             "stratum": item.get("stratum"), "status": status, "read_in": read_in,
             "posting": {"board": posting.get("board"), "key": posting.get("key"), "title": posting.get("title"),
                         "location": posting.get("location"), "captured_at": posting.get("captured_at"),
                         "text_sha256": text_sha256(posting)},
             "approval": approval, "budget": budget, "calls": calls}
    entry.update({key: (outcome or {}).get(key) for key in OUTCOME_KEYS})
    return entry


def _relative(root, path, what):
    try:
        return Path(path).resolve().relative_to(root).as_posix()
    except ValueError:
        raise _Refused(f"the {what} must be inside the project folder") from None


def _check_mode(run, approval, replay_from, lookups):
    if run.mode == "replay":
        if approval is not None:
            raise _Refused("a run is live (an approval) or a replay (--replay), not both")
        if lookups:
            raise _Refused("a replay makes no request, so it takes no lookups")
        return
    if approval is None:
        raise _Refused("no approval names this run; a live run needs --approve RUN_ID:MAX_CALLS")
    if not isinstance(approval, NetworkApproval):
        raise _Refused(f"{approval!r} is not an approval of the form RUN_ID:MAX_CALLS")
    if approval.run_id != run.run_id:
        raise _Refused(f"the approval names run {approval.run_id!r}, not this run ({run.run_id!r})")
    if not 1 <= approval.max_requests <= MAX_CALLS:
        raise _Refused(f"the approval allows {approval.max_requests} model calls; a run may make at most {MAX_CALLS}")
    if type(lookups) is not int or lookups < 0:
        raise _Refused(f"lookups must be a whole number from 0, not {lookups!r}")


def _check_labels(run, labels_path, items):
    """{"path", "sha256"} of the labels file, once every posting of the split has a complete, valid
    row in it, checked as the scorer checks it (labelfile.checked_rows); rows outside the split are
    not the run's to check."""
    rel = _relative(run.root, labels_path, "labels file")
    if not Path(labels_path).is_file():
        raise _Refused(f"the labels file {rel}: no such file; the labels are committed before a run")
    try:
        schema = json.loads((run.root / SCHEMA_PATH).read_bytes())
        conventions = labelfile.load_conventions(run.root / CONVENTIONS_PATH)
    except (OSError, ValueError) as error:
        raise _Refused(f"the labels are checked with {SCHEMA_PATH} and {CONVENTIONS_PATH}, and they could not "
                       f"be read: {run.said(error)}") from None
    try:
        labelfile.checked_rows(labels_path, schema, conventions, label_ids=[item["label_id"] for item in items])
    except labelfile.LabelFileError as error:
        raise _Refused(f"the labels file {rel} must have a complete, valid row for every posting of the "
                       f"{run.split} split: {run.said(error)}") from None
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise _Refused(f"the labels file {rel} could not be checked: {run.said(error)}") from None
    return {"path": rel, "sha256": _sha256(Path(labels_path).read_bytes())}


def _check_frozen_prompt(run):
    if run.split != "held-out":
        return
    path = run.root / FROZEN_PROMPT
    now = {"version": prompt.PROMPT_VERSION, "sha256": prompt.version_sha256()}
    try:
        frozen = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise _Refused(f"held-out needs {FROZEN_PROMPT}, the frozen prompt (python3 -B -m fineprint freeze-prompt "
                       f"--out {FROZEN_PROMPT}, committed before the held-out run)") from None
    except (OSError, ValueError) as error:
        raise _Refused(f"{FROZEN_PROMPT} could not be read: {run.said(error)}") from None
    if frozen != now:
        raise _Refused(f"{FROZEN_PROMPT} does not match the prompt now (version {now['version']}, SHA-256 "
                       f"{now['sha256']}); the held-out set is read only with the frozen prompt")


def _split_items(run, sample):
    try:
        items = [item for item in sample["items"] if item["split"] == run.split]
        for item in items:
            for key in ("label_id", "board", "key"):
                if not isinstance(item[key], str) or not item[key]:
                    raise ValueError(f"an item's {key} is not text")
    except (KeyError, TypeError, ValueError) as error:
        raise _Refused(f"the sample could not be read: {error}") from None
    if not items:
        raise _Refused(f"the sample has no posting in the {run.split} split")
    ids = [item["label_id"] for item in items]
    twice = sorted({label_id for label_id in ids if ids.count(label_id) > 1})
    if twice:
        raise _Refused(f"the sample lists {', '.join(twice)} twice")
    return sorted(items, key=lambda item: label_order(item["label_id"]))


def _postings(run, sample, capture_dir, items):
    trace = Path(capture_dir) / "trace.json"
    capture_rel = _relative(run.root, capture_dir, "capture folder")
    try:
        trace_sha256 = _sha256(trace.read_bytes())
    except OSError as error:
        raise _Refused(f"the capture {capture_rel} could not be read: {run.said(error)}") from None
    expected = (((sample.get("inputs") or {}).get("capture") or {}).get("trace") or {}).get("sha256")
    if expected is not None and expected != trace_sha256:
        raise _Refused(f"{capture_rel}/trace.json is not the capture the sample was drawn from (its SHA-256 differs)")
    try:
        found, _boards = corpus.load(capture_dir)
    except (OSError, ValueError, KeyError, TypeError, InputError, corpus.CorpusError) as error:
        raise _Refused(f"the capture {capture_rel} could not be read: {run.said(error)}") from None
    by_pair = {}
    for posting in found:
        by_pair.setdefault((posting.board, posting.key), posting)
    missing = [item["label_id"] for item in items if (item["board"], item["key"]) not in by_pair]
    if missing:
        raise _Refused(f"not in the capture {capture_rel}: {', '.join(missing)}")
    run.result["capture"] = {"folder": capture_rel, "trace_sha256": trace_sha256}
    postings = {}
    for item in items:
        posting = by_pair[(item["board"], item["key"])]
        postings[item["label_id"]] = {"board": posting.board, "key": posting.key, "title": posting.title,
                                      "location": posting.location, "description": posting.description,
                                      "captured_at": posting.captured_at}
    return postings


def _carried(run, state, items, postings):
    """({label_id: the earlier entry} for the postings whose result stands, {label_id: the run that read
    it} for development postings read with another prompt, which are read again)."""
    carried, again = {}, {}
    for item in items:
        earlier = state.result_for(item["board"], item["key"], run.split)
        if earlier is None:
            continue
        label_id, where = item["label_id"], earlier.get("result_path")
        try:
            document = json.loads((run.root / str(where)).read_text(encoding="utf-8"))
            if not isinstance(document, dict) or document.get("schema") != RESULT_SCHEMA or \
                    not isinstance(document.get("decision"), dict) or not isinstance(document.get("posting"), dict):
                raise ValueError("not a posting result")
        except (OSError, ValueError) as error:
            raise _Refused(f"{STATE_PATH} says {label_id} was read in {earlier.get('run_id')}, but its result "
                           f"{where} could not be read ({run.said(error)}); fix the state or the file") from None
        if document["posting"].get("text_sha256") != text_sha256(postings[label_id]):
            raise _Refused(f"{label_id} was read in {earlier.get('run_id')} from a different text (its SHA-256 "
                           f"differs); a posting is read once")
        if run.split == "development" and document.get("prompt") != run.result["prompt"]:
            again[label_id] = earlier.get("run_id")          # tuning: read again with the prompt as it is now
            continue
        entry = {key: document.get(key) for key in ENTRY_KEYS}
        entry.update(label_id=label_id, stratum=item.get("stratum"), status="carried")
        carried[label_id] = entry
    return carried, again


def _original(run, replay_from, items):
    """The original run's entries to replay, by label ID, and the folder each was read in."""
    replay_rel = _relative(run.root, replay_from, "run to replay")
    try:
        original = json.loads((Path(replay_from) / "results.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise _Refused(f"{replay_rel}/results.json: no such file; a replay needs an earlier run's results") from None
    except (OSError, ValueError) as error:
        raise _Refused(f"{replay_rel}/results.json could not be read: {run.said(error)}") from None
    if not isinstance(original, dict) or original.get("schema") != RUN_SCHEMA:
        raise _Refused(f"{replay_rel}/results.json is not a run's results ({RUN_SCHEMA})")
    if original.get("split") != run.split:
        raise _Refused(f"{replay_rel} read the {original.get('split')} split, not {run.split}")
    entries = {}
    for entry in original.get("results") or []:
        if isinstance(entry, dict) and (isinstance(entry.get("decision"), dict) or entry.get("exit") == "call-failed"):
            entries[entry.get("label_id")] = entry
    for item in items:
        entry = entries.get(item["label_id"])
        if entry is None:
            continue
        if (entry.get("board"), entry.get("key")) != (item["board"], item["key"]):
            raise _Refused(f"{item['label_id']} in {replay_rel} is another posting than in the sample")
        read_in = entry.get("read_in")
        if not isinstance(read_in, str) or not RUN_ID.fullmatch(read_in) or \
                not (run.root / "runs" / read_in).is_dir():
            raise _Refused(f"{item['label_id']} was read in {read_in!r}, and that run's folder is not here")
    return replay_rel, original, entries


def run_split(run_id, split, root, *, sample, capture_dir, labels_path, background, field_rules, approval=None,
              replay_from=None, lookups=0, transport, get, clock, wall, cli_version):
    """One run over one split of the sample: live within `approval` (a policy.NetworkApproval whose
    limit counts model calls), or a replay of the run folder `replay_from`. `transport.send(system,
    user)` returns a transport.Reply; `get(url, deadline)` stands for jobwatch.net.https_get, for
    lookups. Returns the run's result, also written to runs/<run_id>/results.json; an expected
    failure is an exit, never an exception."""
    root = Path(root).resolve()
    mode = "replay" if replay_from is not None else "live"
    run = _Run(run_id, split, root, mode, approval, lookups, clock, wall, cli_version)
    try:
        if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
            raise _Refused(f"invalid run ID {run_id!r}: use letters, digits, '.', '_' or '-'")
        if split not in SPLITS:
            raise _Refused(f"the split is {' or '.join(SPLITS)}, not {split!r}")
        _check_mode(run, approval, replay_from, lookups)
        policy = NetworkPolicy(root, run_id, [], None)
        if policy.check_write(run.rel).exists():
            raise _Refused(f"{run.rel} already exists; a run never replaces another run's evidence")
        items = _split_items(run, sample)
        run.result["labels"] = _check_labels(run, labels_path, items)
        _check_frozen_prompt(run)
        postings = _postings(run, sample, capture_dir, items)
        state = carried = again = original = None
        if mode == "live":
            try:
                state = State.load(root / STATE_PATH)
            except StateError as error:
                raise _Refused(run.said(error)) from None
            carried, again = _carried(run, state, items, postings)
        else:
            original = _original(run, replay_from, items)
    except PolicyDenied as denied:
        return run.refused(f"{run.rel} cannot be written: {run.said(denied)}")
    except _Refused as refusal:
        return run.refused(str(refusal))

    own = [address for address in (own_address(postings[item["label_id"]]) for item in items) if address]
    run.policy = NetworkPolicy(root, run_id, own, NetworkApproval(run_id, lookups) if mode == "live" and lookups
                               else None)
    try:
        run.folder = run.policy.check_write(run.rel)
        run.folder.mkdir(parents=True)
    except (OSError, PolicyDenied) as error:
        return run.refused(f"could not create {run.rel}: {run.said(error)}")
    run.result["folder"] = run.rel

    entries, stop = {}, None
    try:
        run.event({"event": "start", "schema": TRACE_SCHEMA, "run_id": run_id, "split": split, "mode": mode,
                   "approval": run.result["approval"], "lookups": run.result["lookups_approved"],
                   "budget": run.result["budget"], "prompt": run.result["prompt"], "labels": run.result["labels"],
                   "capture": run.result["capture"], "postings": [item["label_id"] for item in items],
                   "carried": {label_id: entry["read_in"] for label_id, entry in (carried or {}).items()},
                   "read_again": again or {},
                   "replay_from": original[0] if original else None})
        if mode == "live":
            stop = _read_live(run, items, postings, carried, state, entries, background, field_rules, transport,
                              get, cli_version)
        else:
            stop = _replay(run, items, postings, original, entries, background, field_rules)
    except WriteFailed as error:
        stop = ("error", run.said(error))
    except (StateConflict, StateError) as error:
        stop = ("error", f"the state could not be saved: {run.said(error)}")
    except KeyboardInterrupt:
        stop = ("error", "stopped by the person running it (Ctrl-C)")
    except Exception as error:                  # a fault in the code: the evidence so far is still written
        stop = ("error", f"unexpected {type(error).__name__}: {run.said(error)}")
        try:
            run.event({"event": "fault", "traceback": run.said(traceback.format_exc())})
        except WriteFailed:
            pass
    return _finish(run, items, postings, entries, stop)


def _read_live(run, items, postings, carried, state, entries, background, field_rules, transport, get,
               cli_version):
    """Read the split's postings in label order. Returns None, or (exit, reason) when the run stopped."""
    store = ReplyStore(run.folder)
    approval = run.approval
    model_errors = []
    read = 0

    def before_call(label_id):
        def check():
            if run.calls >= approval.max_requests:
                raise RunStop("budget-exhausted", f"the approval's limit of {approval.max_requests} model calls "
                                                  f"was reached")
            day = run.wall()[:10]
            if state.calls_on(day) >= DAY_CAP:
                raise RunStop("budget-exhausted", f"the day cap of {DAY_CAP} model calls on {day} (UTC) was reached")
            if run.clock() - run.started >= RUN_SECONDS:
                raise RunStop("incomplete", f"the run's time limit ({RUN_SECONDS / 60:g} minutes) was reached")
            state.add_calls(day, 1)
            state.save()                                   # counted before the call is made
            run.calls += 1
            run.posting_calls += 1
            run.event({"event": "call", "label_id": label_id, "call": run.calls, "day": day,
                       "calls_that_day": state.calls_on(day)})
        return check

    def counted(record):
        run.lookups_used += 1
        run.event({"event": "lookup", "label_id": record["label_id"], "url": record["url"], "http": record["http"],
                   "state": record["state"], "sha256": record["sha256"]})

    for item in items:
        label_id = item["label_id"]
        posting = postings[label_id]
        if label_id in carried:
            entries[label_id] = carried[label_id]
            run.event({"event": "posting", "label_id": label_id, "status": "carried",
                       "read_in": carried[label_id]["read_in"], "exit": carried[label_id]["exit"]})
            continue
        if read >= MAX_POSTINGS:
            return ("budget-exhausted", f"the run's limit of {MAX_POSTINGS} postings was reached")
        run.posting_calls = 0
        left = {"run_id": run.run_id, "lookups": run.lookups - run.policy.requests_used}
        budget = dict(DEFAULT_BUDGET)
        send = live_send(transport, store, label_id, cli_version, before_call=before_call(label_id),
                         check_path=run.policy.check_write, wall=run.wall)
        lookup = None
        if run.lookups:
            lookup = live_lookup(run.policy, get, run.folder, label_id, clock=run.clock, wall=run.wall,
                                 on_lookup=counted)
        try:
            outcome = read_posting(posting, background, send, approval=left, budget=budget, lookup=lookup,
                                   field_rules=field_rules)
        except RunStop as stop:
            if run.posting_calls:
                entries[label_id] = _entry(item, posting, status="stopped", read_in=run.run_id, approval=left,
                                           budget=budget, calls=run.posting_calls)
            return (stop.exit, stop.reason)
        except (OSError, PolicyDenied) as error:
            raise WriteFailed(f"a required write failed while reading {label_id}: {error}") from None
        if outcome["exit"] == "call-failed":
            entries[label_id] = _entry(item, posting, status="stopped", read_in=run.run_id, approval=left,
                                       budget=budget, calls=run.posting_calls, outcome=_failed_call(outcome))
            run.event({"event": "posting", "label_id": label_id, "status": "stopped", "exit": outcome["exit"],
                       "turns": outcome["turns"], "calls": run.posting_calls, "reason": run.said(outcome["reason"])})
            return ("error", f"{label_id}: {run.said(outcome['reason'])}; a failed call is not the model's answer, so "
                             f"the run stops, and a resumed run reads {label_id} again")
        entry = _entry(item, posting, status="read", read_in=run.run_id, approval=left, budget=budget,
                       calls=run.posting_calls, outcome=outcome)
        result_path = f"{run.rel}/results/{label_id}.json"
        _write_file(run.policy, result_path, _json({"schema": RESULT_SCHEMA, "run_id": run.run_id,
                                                    "prompt": run.result["prompt"], **entry}))
        entries[label_id] = entry
        state.mark_read(item["board"], item["key"], split=run.split, run_id=run.run_id,
                        text_sha256=entry["posting"]["text_sha256"], result_path=result_path)
        state.save()
        read += 1
        run.event({"event": "posting", "label_id": label_id, "status": "read", "exit": outcome["exit"],
                   "turns": outcome["turns"], "calls": run.posting_calls, "reason": outcome["reason"]})
        model_errors = model_errors + [label_id] if outcome["exit"] == "model-error" else []
        if len(model_errors) >= MODEL_ERRORS_IN_A_ROW:
            return ("error", f"{len(model_errors)} postings in a row ended with model-error "
                             f"({', '.join(model_errors)}); the run stops")
    return None


def _replay(run, items, postings, original, entries, background, field_rules):
    """Replay every posting the original run had a result for. Returns None, or (exit, reason)."""
    replay_rel, _document, originals = original
    differences = []
    replayed = 0

    def counted_reply():
        run.calls += 1
        run.posting_calls += 1

    def counted_lookup(record):
        run.lookups_used += 1

    for item in items:
        label_id = item["label_id"]
        earlier = originals.get(label_id)
        if earlier is None:
            continue
        posting = postings[label_id]
        folder = run.root / "runs" / earlier["read_in"]
        approval, budget = earlier.get("approval"), earlier.get("budget")
        lookups = approval.get("lookups") if isinstance(approval, dict) else 0
        send = replay_send(Replay(folder), label_id, on_reply=counted_reply)
        lookup = replay_lookup(folder, label_id, on_lookup=counted_lookup) if lookups else None
        run.posting_calls = 0
        try:
            outcome = read_posting(posting, background, send, approval=approval, budget=budget, lookup=lookup,
                                   field_rules=field_rules)
        except ReplayError as error:
            entries[label_id] = _entry(item, posting, status="stopped", read_in=earlier["read_in"],
                                       approval=approval, budget=budget, calls=run.posting_calls)
            run.result["replay"] = {"from": replay_rel, "same_decisions": None, "differences": differences}
            return ("error", f"{label_id}: the replay could not answer: {type(error).__name__}: {run.said(error)}")
        if outcome["exit"] == "call-failed":
            entries[label_id] = _entry(item, posting, status="stopped", read_in=earlier["read_in"], approval=approval,
                                       budget=budget, calls=run.posting_calls, outcome=_failed_call(outcome))
            same = earlier.get("exit") == "call-failed"
            if not same:
                differences.append({"label_id": label_id, "original": (earlier.get("decision") or {}).get("outcome"),
                                    "replay": None})
            run.result["replay"] = {"from": replay_rel, "same_decisions": not differences, "replayed": replayed,
                                    "differences": differences}
            run.event({"event": "posting", "label_id": label_id, "status": "stopped", "exit": outcome["exit"],
                       "turns": outcome["turns"], "same_decision": same})
            return ("error", f"{label_id}: {run.said(outcome['reason'])}; the replay stops here"
                             + (", as the original run did" if same else ", where the original run read it"))
        entry = _entry(item, posting, status="replayed", read_in=earlier["read_in"], approval=approval,
                       budget=budget, calls=run.posting_calls, outcome=outcome)
        _write_file(run.policy, f"{run.rel}/results/{label_id}.json",
                    _json({"schema": RESULT_SCHEMA, "run_id": run.run_id, "prompt": run.result["prompt"], **entry}))
        entries[label_id] = entry
        replayed += 1
        same = outcome["decision"] == earlier.get("decision")
        if not same:
            differences.append({"label_id": label_id, "original": (earlier.get("decision") or {}).get("outcome"),
                                "replay": outcome["decision"].get("outcome")})
        run.event({"event": "posting", "label_id": label_id, "status": "replayed", "exit": outcome["exit"],
                   "turns": outcome["turns"], "same_decision": same})
    run.result["replay"] = {"from": replay_rel, "same_decisions": not differences, "replayed": replayed,
                            "differences": differences}
    not_in_original = [item["label_id"] for item in items if item["label_id"] not in originals]
    if not_in_original:
        return ("incomplete", f"{replay_rel} has no result for {', '.join(not_in_original)}, so the replay "
                              f"could not read them")
    return None


def _finish(run, items, postings, entries, stop):
    results = [entries.get(item["label_id"]) or _entry(item, postings[item["label_id"]], status="not read")
               for item in items]
    if stop is not None:
        exit_, reason = stop
    else:
        exit_, reason = "finished", "every posting of the split has a result"
    run.result.update(exit=exit_, reason=reason, ended_at=run.wall(), results=results)
    run.result["used"] = {"calls": run.calls, "lookups": run.lookups_used,
                          "seconds": round(run.clock() - run.started, 3)}
    run.result["counts"] = _counts(results)
    try:
        if stop is not None:
            run.event({"event": "stop", "exit": exit_, "reason": reason})
        _write_file(run.policy, f"{run.rel}/results.json", _json(run.result))
        _write_file(run.policy, f"{run.rel}/RESULTS.md", results_md(run.result).encode("utf-8"))
        run.event({"event": "end", "exit": exit_, "reason": reason, "used": run.result["used"]})
    except WriteFailed as error:
        run.result.update(exit="error", reason=run.said(error))
    return run.result


def _counts(results):
    status = {name: 0 for name in STATUSES}
    exits, decisions = {}, {name: 0 for name in OUTCOMES}
    for entry in results:
        status[entry["status"]] = status.get(entry["status"], 0) + 1
        if entry.get("exit"):
            exits[entry["exit"]] = exits.get(entry["exit"], 0) + 1
        outcome = (entry.get("decision") or {}).get("outcome")
        if outcome:
            decisions[outcome] = decisions.get(outcome, 0) + 1
    return {"postings": len(results), "status": status, "exit": exits, "decision": decisions}


def results_md(result):
    """The run for a person: counts only, never a posting's words."""
    used, counts, budget = result["used"], result["counts"], result["budget"]
    labels, capture = result["labels"] or {}, result["capture"] or {}
    if result["mode"] == "live":
        approval = (f"- Approval: `{result['approval']}` (run ID and model-call limit); lookups approved: "
                    f"{result['lookups_approved']}. Day cap {budget['calls_per_day']} calls (UTC), "
                    f"{budget['postings']} postings, {budget['run_seconds'] / 60:g} minutes.")
    else:
        approval = "- A replay: no approval, no model call and no request; the state was not read or written."
    lines = [f"# Run {result['run_id']} ({result['split']}, {result['mode']})", "",
             "Written by `python3 -B -m fineprint run` (`fineprint/run.py`); nothing here is typed by hand. Counts "
             "only: each posting's result is in `results.json` and `results/`.", "",
             f"- Exit: **{result['exit']}**: {result['reason']}.",
             approval,
             f"- Started {result['started_at']}, ended {result['ended_at']}: {used['calls']} model calls"
             f"{' replayed' if result['mode'] == 'replay' else ''}, {used['lookups']} lookups, {used['seconds']:g} s.",
             f"- Prompt {result['prompt']['version']}, SHA-256 `{result['prompt']['sha256']}`.",
             f"- Labels `{labels.get('path')}`, SHA-256 `{labels.get('sha256')}`; capture `{capture.get('folder')}`, "
             f"trace SHA-256 `{capture.get('trace_sha256')}`."]
    replay = result.get("replay")
    if replay:
        same = {True: "yes", False: "no", None: "not known (the replay stopped)"}[replay["same_decisions"]]
        differ = ", ".join(d["label_id"] for d in replay["differences"])
        lines.append(f"- Replay of `{replay['from']}`: same decisions: {same}"
                     + (f" ({len(replay['differences'])} differ: {differ})" if differ else "") + ".")
    lines += ["", "| Postings in the split | " + " | ".join(STATUSES) + " |",
              "|---|" + "---|" * len(STATUSES),
              f"| {counts['postings']} | " + " | ".join(str(counts["status"].get(s, 0)) for s in STATUSES) + " |",
              "", "| Decision | Postings |", "|---|---|"]
    lines += [f"| {name} | {counts['decision'].get(name, 0)} |" for name in OUTCOMES]
    if counts["exit"]:
        lines += ["", "| How a posting's loop ended | Postings |", "|---|---|"]
        lines += [f"| {name} | {n} |" for name, n in sorted(counts["exit"].items())]
    return "\n".join(lines) + "\n"
