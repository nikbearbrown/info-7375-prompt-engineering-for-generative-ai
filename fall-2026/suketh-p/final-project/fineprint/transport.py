"""The model transport, saved replies and replay (DESIGN.md 5.4; plan Task 7).

Claude is called through the student's Claude Code login, the way JS3 did (jobwatch/claims.py at
41098bdf): one stateless `claude -p` call per turn, with no tools, no settings, no MCP servers and
no saved session, run from an empty temporary folder with nonessential traffic turned off.
Everything Claude needs is in that call's prompt.

Every raw reply is saved before it is parsed (ReplyStore), with the time, the model, the CLI
version and the SHA-256 of the exact prompt. A run can be replayed from its saved replies with no
login (Replay). Replay refuses a reply whose prompt hash differs from the prompt it would send now,
so an old answer is never passed off as the answer to a new question. A replay that cannot answer
raises ReplayError, never TransportError, so it is not mistaken for a model error.

Nothing here decides anything: result_text only unwraps the reply's text for the loop to parse."""

import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

MODEL = "claude-opus-5-5"
SYSTEM = "<system>"            # COMMAND's place for each call's system prompt
COMMAND = ("claude", "-p", "--model", MODEL, "--system-prompt", SYSTEM, "--tools", "", "--setting-sources", "",
           "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--output-format", "json")
TIMEOUT_SECONDS = 300
REPLY_SCHEMA = "fineprint-reply/1"
_ITEM_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_FENCED = re.compile(r"```[A-Za-z0-9_+-]*[ \t]*\n?(.*?)\s*```", re.S)


class TransportError(Exception):
    """A call that could not be made, or output that is not a usable reply envelope."""


class ReplayError(Exception):
    """A replay cannot answer this prompt; the replay stops."""


class ReplayMissing(ReplayError):
    """No reply was saved for this item and turn."""


class ReplayMismatch(ReplayError):
    """The saved reply answered a different prompt."""


@dataclass(frozen=True)
class Reply:
    returncode: "int | None"   # None: stopped at the timeout
    stdout: str
    stderr: str
    started_at: str
    finished_at: str


def utc_now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def command(system):
    """COMMAND with this call's system prompt in its place."""
    argv = list(COMMAND)
    argv[argv.index(SYSTEM)] = system
    return argv


def prompt_sha256(system, user):
    return hashlib.sha256(f"{system}\n\0\n{user}".encode("utf-8")).hexdigest()


def _text(output):
    if output is None:
        return ""
    return output.decode("utf-8", errors="replace") if isinstance(output, bytes) else output


class ClaudeCode:
    """`claude -p` through the student's login. `runner` stands for subprocess.run."""

    def __init__(self, runner=subprocess.run, timeout=TIMEOUT_SECONDS, wall=utc_now):
        self.runner, self.timeout, self.wall = runner, timeout, wall

    def send(self, system, user):
        argv = command(system)
        env = dict(os.environ, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
        started_at = self.wall()
        with tempfile.TemporaryDirectory(prefix="fineprint-claude-") as empty:
            try:
                done = self.runner(argv, input=user, capture_output=True, text=True, cwd=empty, env=env,
                                   timeout=self.timeout)
            except subprocess.TimeoutExpired as error:
                stderr = _text(error.stderr)
                note = f"[fineprint] no reply within {self.timeout:g} s; the call was stopped"
                return Reply(None, _text(error.output), f"{stderr}\n{note}" if stderr else note, started_at,
                             self.wall())
            except OSError as error:
                raise TransportError(f"claude could not be started: {error}") from None
        return Reply(done.returncode, _text(done.stdout), _text(done.stderr), started_at, self.wall())


def _reply_name(item_id, turn):
    if not isinstance(item_id, str) or not _ITEM_ID.fullmatch(item_id):
        raise ValueError(f"{item_id!r} is not an item ID: letters, digits, '.', '_' or '-'")
    if type(turn) is not int or turn < 1:
        raise ValueError(f"{turn!r} is not a turn number: a whole number from 1")
    return f"{item_id}-t{turn}.json"


class ReplyStore:
    """runs/<id>/replies/<item_id>-t<turn>.json, one file per call, written before anything reads
    the reply and never replaced."""

    def __init__(self, run_dir):
        self.folder = Path(run_dir) / "replies"

    def path(self, item_id, turn):
        return self.folder / _reply_name(item_id, turn)

    def save(self, item_id, turn, system, user, reply, cli_version):
        path = self.path(item_id, turn)
        record = {"schema": REPLY_SCHEMA, "item_id": item_id, "turn": turn, "model": MODEL,
                  "cli_version": cli_version, "command": list(COMMAND), "prompt_sha256": prompt_sha256(system, user),
                  "reply": asdict(reply), "system": system, "user": user}
        self.folder.mkdir(parents=True, exist_ok=True)
        with open(path, "x", encoding="utf-8") as handle:
            handle.write(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
        return path


class Replay:
    """Answers from a run's saved replies, with no login and no model call."""

    def __init__(self, run_dir):
        self.store = ReplyStore(run_dir)

    def send_for(self, item_id, turn, system, user):
        path = self.store.path(item_id, turn)
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise ReplayMissing(f"no saved reply for {item_id}, turn {turn} (replies/{path.name})") from None
        now = prompt_sha256(system, user)
        if record.get("prompt_sha256") != now:
            raise ReplayMismatch(f"replies/{path.name} answered a prompt with SHA-256 {record.get('prompt_sha256')}; "
                                 f"the prompt now has SHA-256 {now}")
        return Reply(**record["reply"])


def result_text(stdout):
    """The reply's text: the `result` of the JSON envelope `claude -p --output-format json` prints,
    without a code fence around the whole of it."""
    try:
        envelope = json.loads(stdout)
    except (TypeError, ValueError):
        raise TransportError("claude -p did not print JSON") from None
    if not isinstance(envelope, dict):
        raise TransportError("claude -p printed JSON that is not a reply envelope")
    if envelope.get("is_error"):
        raise TransportError(f"claude -p reported an error: {str(envelope.get('result'))[:200]}")
    result = envelope.get("result")
    if not isinstance(result, str):
        raise TransportError("the reply envelope has no result text")
    text = result.strip()
    fenced = _FENCED.fullmatch(text)
    return fenced.group(1) if fenced else text
