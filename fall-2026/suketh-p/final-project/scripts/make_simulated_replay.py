"""The SIMULATED replay fixture, so that a replay runs from the public checkout.

  python3 -B -I scripts/make_simulated_replay.py            write the fixture into this folder
  python3 -B -I scripts/make_simulated_replay.py --check    compare the committed fixture with a new one

The real saved replies are in the evidence bundle (README.md, "Full replay needs the evidence
bundle"), so the public files alone cannot replay the real runs. The student asked on 2026-12-17
for a synthetic fixture that shows the replay from the public checkout. Everything this script
makes is SIMULATED, and no model is called and nothing is fetched:

- examples/simulated/capture/: a capture of two SIMULATED boards, made by the real capture code
  (fineprint/collect.py) with the fake board transport of tests/fakes.py.
- examples/simulated/sample.json and labels.tsv: three CONSTRUCTED postings, S1 to S3, all in the
  development split, and a SIMULATED label row for each (a run checks that every posting has one).
- runs/simulated-1/: one run of the real run code (fineprint/run.py, the path a live run takes)
  over those postings, with a stand-in for `claude -p` that returns the CONSTRUCTED replies below.
  S1's first reply quotes a line the posting does not have, so the record check refuses it and S1
  takes a second turn. S2's reply records a citizenship requirement. S3's records "strong
  experience" with no number of years.

The run code would record the model it is set up for, and each saved reply the `claude -p`
command it would run. This script overwrites both: each saved reply's model, and the run's, say
"SIMULATED: no model was called", each reply's command says that no command was run, and each
reply's envelope says so too. runs/simulated-1/README.md says what the run's "live", approval and "model calls" mean here.

gzip's bytes depend on the zlib build, so where a committed .gz file holds the same body as the new
one, the script keeps the committed bytes. --check builds the fixture in a temporary folder and
compares it with the committed files byte for byte (examples/simulated/README.md is written by
hand and not compared): a line for each MISSING, CHANGED or EXTRA file, then a count. Exit 0 when
every file matches, 1 otherwise. Written by Claude Code on 2026-12-17."""

import argparse
import datetime as dt
import gzip
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))                    # python3 -I leaves this folder off the import path

from fineprint import decide                                                    # noqa: E402
from fineprint.boards import Board                                              # noqa: E402
from fineprint.collect import collect                                           # noqa: E402
from fineprint.labelpage import columns                                         # noqa: E402
from fineprint.policy import NetworkApproval                                    # noqa: E402
from fineprint.run import run_split                                             # noqa: E402
from fineprint.tools import CATEGORIES                                          # noqa: E402
from fineprint.transport import Reply                                           # noqa: E402
from tests.fakes import FakeClock, FakeTransport, ashby, ashby_job, ashby_url_key, gh_job, greenhouse  # noqa: E402
from tests.fakes import Reply as BoardReply                                     # noqa: E402

FIXTURE = "examples/simulated"
CAPTURE = f"{FIXTURE}/capture"
CAPTURE_ID = "simulated-capture"
RUN_ID = "simulated-1"
RUN = f"runs/{RUN_ID}"
HAND_WRITTEN = (f"{FIXTURE}/README.md",)
NOT_A_MODEL = "SIMULATED: no model was called"
NO_COMMAND = ["SIMULATED: no command was run; a stand-in for claude -p answered"]
CLI_VERSION = "SIMULATED: a stand-in for claude -p (scripts/make_simulated_replay.py)"
INPUTS = ("persona/alex_background.json", "contract/field-rules.json", "labels/schema.json", "labels/conventions.json")
START = dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc)
GH, AB = Board("greenhouse", "simulated"), Board("ashby", "simulated")
UUID_S3 = "5e1a3c2b-0d4f-4e6a-9b8c-7d6e5f4a3b2c"
LEAD = "<p>SIMULATED posting, CONSTRUCTED for the replay fixture.</p>"
POSTINGS = {
    "S1": {"board": "greenhouse/simulated", "key": "201", "stratum": "keep",
           "title": "SIMULATED Machine Learning Engineer", "location": "Boston, MA",
           "html": LEAD + "<ul><li>2 years of experience in production machine learning.</li></ul>"},
    "S2": {"board": "greenhouse/simulated", "key": "202", "stratum": "reject",
           "title": "SIMULATED Data Engineer", "location": "Austin, TX",
           "html": LEAD + "<ul><li>Applicants must be US citizens.</li></ul>"},
    "S3": {"board": "ashby/simulated", "key": ashby_url_key(UUID_S3, "simulated"), "stratum": "fill",
           "title": "SIMULATED Platform Engineer", "location": "Remote",
           "html": LEAD + "<ul><li>Strong experience with distributed systems.</li></ul>"},
}
LABELS = {  # SIMULATED rows: the decision, then the cells that differ from the conventions' blanks
    "S1": ("worth a look", {"experience": ("required", "yes")}),
    "S2": ("ruled out", {"citizenship": ("required", "no")}),
    "S3": ("needs a person", {"experience": ("required", "can't tell")}),
}


def abstain(category):
    return {"kind": "abstain", "category": category, "reason": "not stated"}


def record(category, claim, quote, value):
    return {"kind": "record", "category": category, "claim": f"SIMULATED: {claim}", "quote": quote,
            "source_field": "description", "strength": "required", "alternatives": [], "value": value}


def reply(*records, rest=True):
    """A CONSTRUCTED reply: the records, then (with rest) an abstention for every other category."""
    named = {action["category"] for action in records}
    others = [abstain(category) for category in CATEGORIES if rest and category not in named]
    return json.dumps({"actions": list(records) + others})


REPLIES = {  # CONSTRUCTED reply texts, in the order the stand-in returns them for each posting
    "S1": [reply(record("experience", "three years asked for, as this reply misreads it",
                        "3 years of experience in production machine learning.",
                        {"years": 3, "basis": "any", "field": "production machine learning"})),
           reply(record("experience", "two years of production machine learning",
                        "2 years of experience in production machine learning.",
                        {"years": 2, "basis": "any", "field": "production machine learning"}), rest=False)],
    "S2": [reply(record("citizenship", "US citizens only", "Applicants must be US citizens.",
                        {"requires": "us_citizen"}))],
    "S3": [reply(record("experience", "strong experience with distributed systems, no number of years",
                        "Strong experience with distributed systems.",
                        {"basis": "any", "field": "distributed systems"}))],
}


class StandIn:
    """SIMULATED: stands in for fineprint.transport.ClaudeCode. Returns each posting's CONSTRUCTED
    replies in order, found by the title in the user prompt; no model is called."""

    def __init__(self, wall):
        self.wall = wall
        self.queue = {POSTINGS[label_id]["title"]: list(texts) for label_id, texts in REPLIES.items()}

    def send(self, system, user):
        title = re.search(r"^Title: (.*)$", user, re.M).group(1)
        envelope = {"type": "result", "subtype": "success", "is_error": False, "result": self.queue[title].pop(0),
                    "simulated": f"{NOT_A_MODEL}; scripts/make_simulated_replay.py wrote this reply"}
        at = self.wall()
        return Reply(0, json.dumps(envelope), "", at, at)


def no_request(url, deadline):
    raise AssertionError(f"the fixture fetches nothing: {url}")


def sha256_of(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_text(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def label_rows(schema):
    names = columns(schema)
    rows = ["\t".join(names)]
    for label_id, (decision, stated) in LABELS.items():
        cells = {"label_id": label_id, "decision": decision, "reason": "SIMULATED label for the replay fixture"}
        for category in CATEGORIES:
            strength, meets = stated.get(category, ("not_stated", "can't tell" if category == "sponsorship" else ""))
            cells[f"{category}_strength"], cells[f"{category}_alex_meets"] = strength, meets
        rows.append("\t".join(cells.get(name, "") for name in names))
    return "\n".join(rows) + "\n"


def note():
    return f"""# runs/{RUN_ID}: a SIMULATED run

SIMULATED: no model was called. `scripts/make_simulated_replay.py` wrote everything in this folder
by running the real run code (`fineprint/run.py`) over three CONSTRUCTED postings
(`{FIXTURE}/`), with a stand-in for `claude -p` that returned CONSTRUCTED replies. It is the
original run of the SIMULATED replay fixture: the replay in `{FIXTURE}/README.md` reads it from the
public files, without the evidence bundle.

Read the words of `RESULTS.md` and `results.json` this way:

- "live" names the path through the run code that the script drove. A stand-in answered, not Claude.
- The approval `{RUN_ID}:4` is a SIMULATED fixture that the script passes to the run code, as the
  tests do. It is not the student's approval, and none was needed: no model was called.
- "model calls" are calls to the stand-in. Each saved reply's `model`, and the run's, say
  "{NOT_A_MODEL}", and each reply's `command` says that no command was run; the script wrote
  these over the model name and the `claude -p` command the run code records.
- "Written by `python3 -B -m fineprint run`" is the run code's fixed wording. Here the script
  called the same code.
- The times start at 2000-01-01T00:00:00Z on a fake clock.
"""


def build(out, committed=None):
    """Make the fixture in the empty folder `out`. Where `committed` holds a .gz file with the same
    body, its bytes are kept (gzip's bytes depend on the zlib build)."""
    for rel in INPUTS:
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, out / rel)
    clock = FakeClock()

    def wall():
        return (START + dt.timedelta(seconds=clock() - 1000.0)).strftime("%Y-%m-%dT%H:%M:%SZ")

    jobs = {label_id: posting for label_id, posting in POSTINGS.items()}
    boards = FakeTransport(clock, {
        GH.url: BoardReply(body=greenhouse(*(gh_job(int(p["key"]), p["title"], p["location"], p["html"])
                                             for p in jobs.values() if p["board"] == "greenhouse/simulated"))),
        AB.url: BoardReply(body=ashby(ashby_job(UUID_S3, jobs["S3"]["title"], jobs["S3"]["location"],
                                                jobs["S3"]["html"], board="simulated")))})
    captured = collect(CAPTURE_ID, [GH, AB], out, NetworkApproval(CAPTURE_ID, 2), get=boards, clock=clock,
                       sleep=clock.advance, wall=wall)
    if captured["exit"] != "finished":
        raise RuntimeError(f"the SIMULATED capture did not finish: {captured['exit']}: {captured['reason']}")
    capture = out / CAPTURE
    capture.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(out / "runs" / CAPTURE_ID), str(capture))
    raws = sorted(path for path in (capture / "raw").glob("*.body.gz"))
    for path in raws:
        kept = committed / path.relative_to(out) if committed else None
        if kept is not None and kept.is_file() and gzip.decompress(kept.read_bytes()) == gzip.decompress(path.read_bytes()):
            shutil.copy(kept, path)
    sample = {"schema": "fineprint-sample/1",
              "written_by": "scripts/make_simulated_replay.py: SIMULATED, for the replay fixture; not the drawn sample",
              "inputs": {"capture": {"folder": CAPTURE,
                                     "trace": {"path": f"{CAPTURE}/trace.json", "sha256": sha256_of(capture / "trace.json")},
                                     "raw": [{"path": path.relative_to(out).as_posix(), "sha256": sha256_of(path)}
                                             for path in raws]}},
              "items": [{"label_id": label_id, "board": posting["board"], "key": posting["key"],
                         "stratum": posting["stratum"], "split": "development"} for label_id, posting in POSTINGS.items()]}
    (out / FIXTURE / "sample.json").write_text(json_text(sample), encoding="utf-8")
    schema = json.loads((out / "labels" / "schema.json").read_text(encoding="utf-8"))
    (out / FIXTURE / "labels.tsv").write_text(label_rows(schema), encoding="utf-8")
    background = json.loads((out / "persona" / "alex_background.json").read_text(encoding="utf-8"))["background"]
    result = run_split(RUN_ID, "development", out, sample=sample, capture_dir=capture,
                       labels_path=out / FIXTURE / "labels.tsv", background=background,
                       field_rules=decide.load_field_rules(out / "contract" / "field-rules.json"),
                       approval=NetworkApproval.parse(f"{RUN_ID}:4"), lookups=0, transport=StandIn(wall),
                       get=no_request, clock=clock, wall=wall, cli_version=CLI_VERSION)
    if result["exit"] != "finished":
        raise RuntimeError(f"the SIMULATED run did not finish: {result['exit']}: {result['reason']}")
    for path in [out / RUN / "results.json", *sorted((out / RUN / "replies").glob("*.json"))]:
        document = json.loads(path.read_text(encoding="utf-8"))
        document["model"] = NOT_A_MODEL
        if "command" in document:
            document["command"] = NO_COMMAND
        path.write_text(json_text(document), encoding="utf-8")
    (out / RUN / "README.md").write_text(note(), encoding="utf-8")
    return sorted(path.relative_to(out).as_posix() for folder in (FIXTURE, RUN)
                  for path in (out / folder).rglob("*") if path.is_file())


def committed_files():
    return sorted(path.relative_to(ROOT).as_posix() for folder in (FIXTURE, RUN)
                  for path in (ROOT / folder).rglob("*")
                  if path.is_file() and path.relative_to(ROOT).as_posix() not in HAND_WRITTEN)


def main(argv=None):
    parser = argparse.ArgumentParser(description="The SIMULATED replay fixture.")
    parser.add_argument("--check", action="store_true", help="compare the committed fixture with a new one")
    options = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="fineprint-simulated-") as tmp:
        out = Path(tmp).resolve() / "final-project"
        made = build(out, committed=ROOT)
        if options.check:
            have = committed_files()
            lines = [f"MISSING  {rel}" for rel in made if rel not in have]
            lines += [f"CHANGED  {rel}" for rel in made
                      if rel in have and (ROOT / rel).read_bytes() != (out / rel).read_bytes()]
            lines += [f"EXTRA    {rel}" for rel in have if rel not in made]
            for line in sorted(lines, key=lambda line: line[9:]):
                print(line)
            matching = len(made) - sum(1 for line in lines if not line.startswith("EXTRA"))
            print(f"simulated fixture: {matching} of {len(made)} files match what the script makes")
            return 0 if not lines else 1
        for rel in made:
            target = ROOT / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(out / rel, target)
        print(f"simulated fixture: {len(made)} files written to {FIXTURE}/ and {RUN}/")
        return 0


if __name__ == "__main__":
    sys.exit(main())
