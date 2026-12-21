"""The human gate (rule 9 of the contract: B3, C10-C13, C19, D1-D2).

When the firewall's answer to a call is ASK, it renders the call as the view the person will see,
and the SHA-256 of that view is the request's fingerprint. The view holds the server, the tool, the
hash of the tool's approved definition, and every argument in full. Strings are shown as JSON, with
invisible, direction-changing and control characters written as visible escapes, so the bytes a
person reads decide the fingerprint, and two different calls can never show the same view. Since
v1.2 (finding 11) every other character outside plain ASCII is written as an escape too, so a
lookalike letter (a Cyrillic a, U+0430, for a Latin a) or a no-break space cannot pass for another,
and each such character in the arguments is also named on a line of its own. One in the server's or
tool's name is escaped but not named (known limit L3). A call written in plain ASCII renders exactly
as it did in v1.1.

Requests live in <state>/gate/<fingerprint>/:

  request.json   the call, the view, when it was made and when it expires (made once, by whichever
                 session asks first; a second session asking the same call waits on the same one)
  answer.json    approve, refuse or defer, who answered, how, when. Created exclusively, so there is
                 one answer. Refused if the request has expired (C19) or the view no longer hashes
                 to the fingerprint.
  used           written when an approval is spent, so one yes runs one call (C11, C12)

A request with no answer expires `lifetime` seconds after it was made; an approval expires
`lifetime` seconds after it was given. Expired or finished requests move to <state>/gate-archive/.
"""

import datetime
import hashlib
import json
import os
import time
import unicodedata

ANSWERS = ("approve", "refuse", "defer")
_VISIBLE_ESCAPE = {"Cc", "Cf", "Co", "Cs", "Cn", "Zl", "Zp"}


class GateError(Exception):
    pass


def _show(value):
    return _show_text(json.dumps(value, ensure_ascii=False, sort_keys=True))


def _unusual(ch):
    return ord(ch) > 0x7E or unicodedata.category(ch) in _VISIBLE_ESCAPE


def _escape(ch):
    code = ord(ch)
    return f"\\u{code:04x}" if code <= 0xFFFF else f"\\U{code:08x}"


def _show_text(text):
    """Write every character outside printable ASCII as a visible escape: control, invisible and
    direction-changing characters, and (v1.2, finding 11) lookalike letters, accents and unusual
    spaces too."""
    return "".join(_escape(ch) if _unusual(ch) else ch for ch in text)


def render_action(server, tool, definition_sha256, arguments):
    """The exact text a person approves. Every argument, in full, keys sorted. If any character
    outside plain ASCII appears in the arguments, a list at the end names each one (v1.2, finding
    11). One in the server's or tool's name is escaped but not listed (known limit L3)."""
    server_shown, tool_shown = _show_text(str(server)), _show_text(str(tool))
    lines = [f"server      {server_shown}",
             f"tool        {tool_shown}  (agent sees it as {server_shown}__{tool_shown})",
             f"definition  sha256 {definition_sha256}", "arguments"]
    if not arguments:
        lines.append("  (none)")
    named = {}   # character -> the first argument it appears in
    for key in sorted(arguments):
        lines.append(f"  {_show(key)}: {_show(arguments[key])}")
        raw = json.dumps(key, ensure_ascii=False) + json.dumps(arguments[key], ensure_ascii=False,
                                                               sort_keys=True)
        for ch in raw:
            if ord(ch) > 0x7E and ch not in named:
                named[ch] = key
    if named:
        lines.append("characters outside plain ASCII, shown above as escapes:")
        for ch, key in list(named.items())[:40]:
            lines.append(f"  {_escape(ch)}  {unicodedata.name(ch, 'no name')}, in {_show(key)}")
        if len(named) > 40:
            lines.append(f"  and {len(named) - 40} more")
    return "\n".join(lines) + "\n"


def fingerprint(view):
    return hashlib.sha256(view.encode("utf-8")).hexdigest()


def _stamp(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat(timespec="seconds") \
        .replace("+00:00", "Z")


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _write_exclusive(path, data):
    """Create `path` with this content, or raise FileExistsError if anyone created it first."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False, sort_keys=True)


def _test_pause():
    """Test-only: hold the window between seeing an approval and spending it open, so the race in
    D1/D2 can be triggered on purpose. Does nothing unless MCPFW_TEST_CONSUME_DELAY is set."""
    delay = os.environ.get("MCPFW_TEST_CONSUME_DELAY")
    if delay:
        time.sleep(float(delay))


class Gate:
    def __init__(self, state_dir, lifetime, clock=time.time):
        self.root = os.path.join(state_dir, "gate")
        self.archive_root = os.path.join(state_dir, "gate-archive")
        os.makedirs(self.root, exist_ok=True)
        os.makedirs(self.archive_root, exist_ok=True)
        self.lifetime = lifetime
        self.clock = clock

    def _dir(self, fp):
        if len(fp) != 64 or any(c not in "0123456789abcdef" for c in fp):
            raise GateError("not a fingerprint")
        return os.path.join(self.root, fp)

    def open_request(self, fp, view, info):
        """Make the request for this fingerprint, or join the one another session already made.
        Returns the request record."""
        folder = self._dir(fp)
        now = self.clock()
        try:
            os.mkdir(folder)
        except FileExistsError:
            for _ in range(50):  # the other session may still be writing request.json
                record = _read_json(os.path.join(folder, "request.json"))
                if record:
                    return record
                time.sleep(0.01)
            raise GateError(f"request {fp[:12]} exists but has no request.json")
        record = dict(info, fingerprint=fp, view=view, created=now, created_at=_stamp(now),
                      expires=now + self.lifetime, expires_at=_stamp(now + self.lifetime))
        tmp = os.path.join(folder, ".request.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(record, f, indent=1, ensure_ascii=False, sort_keys=True)
        os.replace(tmp, os.path.join(folder, "request.json"))
        return record

    def lookup(self, fp):
        """(state, request, answer) for a fingerprint at this moment. state is one of:
        none, pending, expired, approved, used, refused, deferred, stale."""
        folder = self._dir(fp)
        request = _read_json(os.path.join(folder, "request.json"))
        for _ in range(50):   # another session made the folder and is still writing request.json
            if request is not None or not os.path.isdir(folder):
                break
            time.sleep(0.01)
            request = _read_json(os.path.join(folder, "request.json"))
        if request is None:
            return ("pending" if os.path.isdir(folder) else "none"), None, None
        answer = _read_json(os.path.join(folder, "answer.json"))
        now = self.clock()
        if answer is None:
            return ("pending" if now < request["expires"] else "expired"), request, None
        answered = answer["answered"]
        if answer["answer"] == "defer":
            return "deferred", request, answer
        if now >= answered + self.lifetime:
            return "stale", request, answer   # an approval or refusal that has run its course
        if answer["answer"] == "refuse":
            return "refused", request, answer
        if os.path.exists(os.path.join(folder, "used")):
            return "used", request, answer
        return "approved", request, answer

    def consume(self, fp, session):
        """Spend an approval. True if this caller spent it, False if it was already spent.

        The "used" file is created with O_CREAT | O_EXCL: the operating system lets exactly one
        process create it, so when two sessions spend one approval at the same moment, one gets
        True and the other False. (v0 checked whether the file existed and then wrote it; two
        sessions could both pass the check, which the controlled failure showed:
        evidence/controlled-failure/1-triggered-on-v0.)
        """
        marker = os.path.join(self._dir(fp), "used")
        _test_pause()
        try:
            _write_exclusive(marker, {"session": session, "spent": self.clock(),
                                      "spent_at": _stamp(self.clock())})
        except FileExistsError:
            return False
        return True

    def archive(self, fp, why):
        """Move a finished or expired request out of the way, so the same call can ask again."""
        folder = self._dir(fp)
        target = os.path.join(self.archive_root, f"{fp}-{int(self.clock() * 1000)}-{why}")
        try:
            os.rename(folder, target)
            return True
        except FileNotFoundError:
            return False   # another session archived it first
        except OSError:
            return False

    def pending(self):
        """Requests that wait for an answer and have not expired, oldest first."""
        out = []
        now = self.clock()
        for name in sorted(os.listdir(self.root)):
            folder = os.path.join(self.root, name)
            request = _read_json(os.path.join(folder, "request.json"))
            if request and not os.path.exists(os.path.join(folder, "answer.json")) \
                    and now < request["expires"]:
                out.append(request)
        return sorted(out, key=lambda r: r["created"])


def answer(state_dir, fp, what, *, by, method, now=None, lifetime=None):
    """Record a person's answer to one request (the review command calls this; tests do too).

    Raises GateError if there is no such request, it was already answered, it has expired, or its
    view no longer hashes to its fingerprint (so what was shown is what gets approved)."""
    if what not in ANSWERS:
        raise GateError(f"answer must be one of {ANSWERS}")
    folder = os.path.join(state_dir, "gate", fp)
    request = _read_json(os.path.join(folder, "request.json"))
    if request is None:
        raise GateError(f"no open request {fp[:12]}")
    now = time.time() if now is None else now
    if now >= request["expires"]:
        raise GateError(f"request {fp[:12]} expired at {request['expires_at']}: "
                        "no answer means no (C19)")
    if fingerprint(request["view"]) != fp:
        raise GateError(f"request {fp[:12]}: the stored view does not match its fingerprint")
    record = {"answer": what, "by": by, "method": method, "answered": now,
              "answered_at": _stamp(now), "view_sha256": fp}
    try:
        _write_exclusive(os.path.join(folder, "answer.json"), record)
    except FileExistsError:
        raise GateError(f"request {fp[:12]} was already answered") from None
    return record
