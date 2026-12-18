"""The saved model replies, with their prompts replaced by SHA-256, for the public commit.

  python3 -B -I scripts/redact_replies.py [FOLDER]                     write the copies from the bundle
  python3 -B -I scripts/redact_replies.py --check [FOLDER]             check the copies
  python3 -B -I scripts/redact_replies.py --scan [--names FILE] [FOLDER]   what is left in them

Each saved reply, runs/<run>/replies/<item>-t<turn>.json, holds the system prompt and the user
prompt that were sent, and the user prompt holds the posting's text. The saved replies stay in the
evidence bundle (evidence/bundle/SHA256SUMS; the student's release decision of 2026-12-17,
SOURCES.md, section 4). Next to each, this writes runs/<run>/replies-redacted/<item>-t<turn>.json:
the same record with the two prompts replaced by their SHA-256, and the saved file's path and
SHA-256 (the manifest's line for it). The prompt_sha256 the run saved, the model, the command,
the times, the exit code and the whole of what `claude -p` printed are kept as they were.

Writing needs every saved reply the manifest lists, byte for byte, and writes nothing otherwise.
--check needs no bundle: every listed reply has its copy, each copy names its saved file with the
manifest's SHA-256, and no copy holds a prompt; where a saved reply is in place, its copy must
also be exactly what this script writes from it. --scan needs the bundle: for each copy, the
longest run of characters it shares with its posting (the text between the POSTING markers of
the saved user prompt), checked against the README's statement that no quote in the public files
is longer than 209 characters, and the emails, phone numbers and home folders in it. --names FILE
adds names, one a line, from a private list; a name found is counted and never printed.
Exit 0 when nothing is reported, 1 otherwise. Written by Claude Code on 2026-12-17."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = Path("evidence") / "bundle" / "SHA256SUMS"
LINE = re.compile(r"([0-9a-f]{64})  (\S.*)")
REPLY = re.compile(r"runs/([^/]+)/replies/([A-Za-z0-9._-]+\.json)")
SAVED_SCHEMA, COPY_SCHEMA = "fineprint-reply/1", "fineprint-reply-redacted/1"
SAVED_KEYS = ("schema", "item_id", "turn", "model", "cli_version", "command", "prompt_sha256", "reply", "system", "user")
COPY_KEYS = ("schema", "source", "source_sha256", "item_id", "turn", "model", "cli_version", "command",
             "prompt_sha256", "system_sha256", "user_sha256", "reply")
START, END = "<<<POSTING", "POSTING>>>"
LIMIT = 209
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")
HOME = re.compile(r"/Users/|/home/|\\Users\\", re.IGNORECASE)
HINT = ('The evidence bundle is not in this folder. README.md, "Full replay needs the evidence bundle", '
        'says how to get it.')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def prompt_sha256(system, user):
    """The hash fineprint/transport.py saves with each reply, over both prompts."""
    return sha256(f"{system}\n\0\n{user}".encode("utf-8"))


def redact(record, source, data):
    """The copy of one saved reply: `record` is the saved file's JSON, `data` its bytes, `source`
    its path in the folder. ValueError when the record is not a saved reply as fineprint writes it."""
    if not isinstance(record, dict) or record.get("schema") != SAVED_SCHEMA:
        raise ValueError(f"{source} is not a saved reply ({SAVED_SCHEMA})")
    unknown = sorted(set(record) - set(SAVED_KEYS))
    if unknown or set(record) != set(SAVED_KEYS):
        raise ValueError(f"{source} has keys this script does not know or lacks some: {', '.join(unknown) or 'missing'}")
    system, user = record["system"], record["user"]
    if not isinstance(system, str) or not isinstance(user, str) or \
            prompt_sha256(system, user) != record["prompt_sha256"]:
        raise ValueError(f"{source}: its prompts do not give its prompt_sha256")
    copy = {"schema": COPY_SCHEMA, "source": source, "source_sha256": sha256(data)}
    for key in COPY_KEYS[3:]:
        if key == "system_sha256":
            copy[key] = sha256(system.encode("utf-8"))
        elif key == "user_sha256":
            copy[key] = sha256(user.encode("utf-8"))
        else:
            copy[key] = record[key]
    return copy


def render(copy):
    return (json.dumps(copy, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def copy_path(source):
    run, name = REPLY.fullmatch(source).groups()
    return f"runs/{run}/replies-redacted/{name}"


def read_manifest(root):
    """-> [(sha256, path)] of the saved replies the manifest lists, sorted by path."""
    entries = []
    for number, line in enumerate((root / MANIFEST).read_text(encoding="utf-8").splitlines(), start=1):
        match = LINE.fullmatch(line)
        path = PurePosixPath(match.group(2)) if match else None
        if path is None or path.is_absolute() or ".." in path.parts or "\\" in str(path):
            raise ValueError(f"SHA256SUMS line {number} is not '<SHA-256>  <path inside this folder>'")
        if REPLY.fullmatch(str(path)):
            entries.append((match.group(1), str(path)))
    return sorted(entries, key=lambda entry: entry[1])


def saved(root, entries):
    """The listed saved replies in place: {path: bytes} of those matching, and problem lines."""
    found, problems = {}, []
    for digest, path in entries:
        file = root / path
        if not file.is_file():
            problems.append(f"MISSING  {path}")
            continue
        data = file.read_bytes()
        if sha256(data) != digest:
            problems.append(f"CHANGED  {path}")
            continue
        found[path] = data
    return found, problems


def none_on_disk(root, entries):
    return not any((root / path).exists() for _, path in entries)


def write(root, entries):
    found, problems = saved(root, entries)
    if problems:
        print("\n".join(problems))
        print(f"redacted replies: none written; {len(found)} of {len(entries)} saved replies in place and matching")
        if none_on_disk(root, entries):
            print(HINT)
        return 1
    copies = {}
    for path, data in found.items():
        try:
            copies[copy_path(path)] = render(redact(json.loads(data.decode("utf-8")), path, data))
        except (ValueError, UnicodeDecodeError) as error:
            print(f"redacted replies: none written; {error}")
            return 1
    for path, data in copies.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(f"redacted replies: {len(copies)} written to runs/*/replies-redacted/")
    return 0


def read_copy(root, path):
    """The copy at `path` as JSON, or None when it is not a JSON object."""
    try:
        copy = json.loads((root / path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return copy if isinstance(copy, dict) else None


def check(root, entries):
    found, _ = saved(root, entries)
    listed, problems, matching, compared = set(), [], 0, 0
    for digest, source in entries:
        path = copy_path(source)
        listed.add(path)
        if not (root / path).is_file():
            problems.append(f"MISSING  {path}")
            continue
        copy = read_copy(root, path)
        if copy is not None and ("system" in copy or "user" in copy):
            problems.append(f"PROMPT   {path}")
            continue
        if copy is None or list(copy) != list(COPY_KEYS) or copy["schema"] != COPY_SCHEMA or \
                copy["source"] != source or copy["source_sha256"] != digest:
            problems.append(f"CHANGED  {path}")
            continue
        if source in found:
            compared += 1
            data = found[source]
            if (root / path).read_bytes() != render(redact(json.loads(data.decode("utf-8")), source, data)):
                problems.append(f"CHANGED  {path}")
                continue
        matching += 1
    for folder in sorted((root / "runs").glob("*/replies-redacted")):
        for file in sorted(folder.iterdir()):
            path = file.relative_to(root).as_posix()
            if path not in listed:
                problems.append(f"UNLISTED {path}")
    for line in problems:
        print(line)
    where = "" if compared else ", which are in the evidence bundle"
    print(f"redacted replies: {matching} of {len(entries)} in place and matching; "
          f"{compared} compared with the saved replies{where}")
    return 0 if not problems and matching == len(entries) else 1


def strings(value):
    """Every string in a copy, with what `claude -p` printed, and the reply text in it, read as JSON
    where they are JSON, so that a quote is compared as the model wrote it."""
    if isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        try:
            inner = json.loads(value)
        except ValueError:
            inner = None
        if isinstance(inner, (dict, list)):
            yield from strings(inner)
        else:
            yield value


def longest_shared_run(text, posting):
    """The length of the longest run of characters `text` and `posting` share."""
    best = 0
    for start in range(len(text)):
        if len(text) - start <= best:
            break
        if text[start:start + best + 1] in posting:
            length = best + 1
            while start + length < len(text) and text[start:start + length + 1] in posting:
                length += 1
            best = length
    return best


def posting_text(user):
    begin, end = user.find(START), user.find(END)
    return user[begin + len(START):end] if 0 <= begin < end else user


def scan(root, entries, names):
    found, problems = saved(root, entries)
    if problems:
        print("\n".join(problems))
        print(f"scan: {len(found)} of {len(entries)} saved replies in place and matching; "
              "the scan reads each posting from them")
        if none_on_disk(root, entries):
            print(HINT)
        return 1
    counts = {"emails": 0, "phone numbers": 0, "home folders": 0, "names": 0}
    longest, longest_in, lines = 0, None, []
    for _, source in entries:
        path = copy_path(source)
        copy = read_copy(root, path)
        if copy is None:
            lines.append(f"MISSING  {path}")
            continue
        posting = posting_text(json.loads(found[source].decode("utf-8"))["user"])
        texts = list(strings(copy))
        run = max((longest_shared_run(text, posting) for text in texts), default=0)
        if run > longest:
            longest, longest_in = run, path
        if run > LIMIT:
            lines.append(f"LONG     {path} ({run} characters)")
        joined = "\n".join(texts)
        for label, key, pattern in (("EMAIL", "emails", EMAIL), ("PHONE", "phone numbers", PHONE),
                                    ("HOME", "home folders", HOME)):
            hits = len(pattern.findall(joined))
            counts[key] += hits
            if hits:
                lines.append(f"{label:<8} {path}")
        hits = sum(joined.lower().count(name.lower()) for name in names)
        counts["names"] += hits
        if hits:
            lines.append(f"NAME     {path}")
    for line in lines:
        print(line)
    where = f", in {longest_in}" if longest_in else ""
    summary = (f"scan: {len(entries)} redacted replies read against their postings; longest run of posting text "
               f"{longest} characters{where} (limit {LIMIT}); emails {counts['emails']}, "
               f"phone numbers {counts['phone numbers']}, home folders {counts['home folders']}")
    if names:
        summary += f"; names from a private list of {len(names)}: {counts['names']} found"
    print(summary)
    return 1 if lines else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="The saved model replies, with their prompts replaced by SHA-256.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="check the copies; needs no bundle")
    mode.add_argument("--scan", action="store_true", help="what is left in the copies; needs the bundle")
    parser.add_argument("--names", metavar="FILE", help="with --scan: names, one a line, from a private list")
    parser.add_argument("folder", nargs="?", default=str(ROOT))
    options = parser.parse_args(argv)
    if options.names and not options.scan:
        parser.error("--names goes with --scan")
    root = Path(options.folder).resolve()
    try:
        entries = read_manifest(root)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        print(f"redacted replies: the manifest could not be read: {error}", file=sys.stderr)
        return 2
    if options.check:
        return check(root, entries)
    if options.scan:
        try:
            names = [line.strip() for line in Path(options.names).read_text(encoding="utf-8").splitlines()
                     if line.strip()] if options.names else []
        except (OSError, UnicodeDecodeError) as error:
            print(f"scan: the list of names could not be read: {error}", file=sys.stderr)
            return 2
        return scan(root, entries, names)
    return write(root, entries)


if __name__ == "__main__":
    sys.exit(main())
