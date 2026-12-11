"""The read-only review of 2026-12-11: did it change anything, and did it see the predictions?

Claude Code wrote this on 2026-12-11. It has no tests. Run it from the JS5 folder:

    python3 -B -I evidence/packet/review_integrity.py BEFORE AFTER COMMIT TRANSCRIPT BRIEF REPORT

BEFORE and AFTER list every file in the JS5 folder with its SHA-256, as `shasum -a 256`
prints it. They were made just before the reviewer started and just after it finished.
COMMIT is the commit checked out both times. TRANSCRIPT is the reviewer's own record of its
run, one JSON object per line. It stays on the student's machine, outside the repository:
it holds the whole text of a course chapter the reviewer read, and local paths.

It prints:
1. whether BEFORE and AFTER are the same, byte for byte, and how many files they list;
2. whether every file in COMMIT has the same SHA-256 in AFTER, and what AFTER lists beyond
   COMMIT;
3. the reviewer's tool calls by tool, its first and last timestamps, its models, how many
   times its conversation was compacted, and what it opened with a tool other than the shell;
4. each shell command, or Python code given to one, that matches a pattern for writing a
   file, changing git, using the network or running something the review brief did not
   allow, with the pattern, for a person to read;
5. each tool call that names the audit note, the pasted predictions or commit c19b2361, for
   a person to read;
6. for each sentence of the student's predictions (packet/audit-note.md, under
   "## My predictions"), how many times it appears in TRANSCRIPT, in any text at any depth;
7. whether BRIEF is the first message the reviewer received and REPORT the message it
   handed back, as TRANSCRIPT holds them.

Exit 0 when 1, 2, 6 and 7 hold: the same lists, every file of COMMIT unchanged, no sentence
found, both saved texts equal to the transcript's. Exit 1 otherwise. Items 3 to 5 are for a person to judge. The home folder is printed
as ~. Only the standard library is used."""

import collections
import datetime
import hashlib
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

PREDICTIONS = Path("packet/audit-note.md")
NAMED = ("audit-note", "recovery-predictions", "c19b2361")
ALLOWED_SCRIPTS = {"checks/claim_graph.py", "checks/packet_links.py",
                   "checks/validate_packet.py", "checks/lookup_check.py"}
ALLOWED_MODULES = {"unittest"}
GIT_WRITES = {"add", "commit", "push", "pull", "fetch", "checkout", "switch", "reset",
              "restore", "stash", "rm", "mv", "merge", "rebase", "cherry-pick", "revert",
              "tag", "apply", "am", "clean", "gc", "prune", "init", "clone", "config",
              "update-index", "update-ref", "worktree", "notes", "branch", "write-tree",
              "commit-tree", "hash-object", "remote", "submodule"}
WRITERS = {"rm", "mv", "cp", "touch", "mkdir", "rmdir", "ln", "chmod", "chown", "truncate",
           "dd", "install", "tee", "unzip", "tar", "zip", "patch", "rsync"}
NETWORK = {"curl", "wget", "nc", "ncat", "ssh", "scp", "sftp", "ftp", "telnet", "pip",
           "pip3", "npm", "npx", "brew", "gh", "open", "sudo"}
OTHER_RUNNERS = {"bash", "sh", "zsh", "source", ".", "perl", "ruby", "node", "osascript",
                 "eval", "make"}
WRAPPERS = {"env", "nohup", "time", "command", "exec", "nice"}
GIT_READ_FORMS = {"branch": lambda a: all(x.startswith("-") for x in a) and not set(a) & {
                      "-d", "-D", "-m", "-M", "-c", "-C", "-f", "-u", "--delete", "--move",
                      "--copy", "--force", "--set-upstream-to", "--unset-upstream"},
                  "stash": lambda a: a[:1] in (["list"], ["show"]),
                  "tag": lambda a: not a or bool(set(a) & {"-l", "--list"}),
                  "config": lambda a: bool(set(a) & {"--get", "--get-all", "--list", "-l"}),
                  "remote": lambda a: not a or a[0] in ("-v", "show", "get-url"),
                  "worktree": lambda a: a[:1] == ["list"],
                  "notes": lambda a: a[:1] in (["list"], ["show"])}
PY_RISK = re.compile(r"""\bopen\((?:[^)]*,\s*)?(?:mode\s*=\s*)?['"][rbt]*[wax+]['"]|\.write\(|write_text|write_bytes|"""
                     r"""os\.(remove|unlink|rename|replace|makedirs|mkdir|system|rmdir)|"""
                     r"""shutil|subprocess|urllib|http\.client|socket|requests""")
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)", re.S)
MARK = re.compile(r"^__HEREDOC(\d+)__$")
HOME = str(Path.home())
EST = datetime.timezone(datetime.timedelta(hours=-5), "EST")


def redact(text):
    return text.replace(HOME, "~").replace(HOME.replace("/", "-"), "-~")


def short(text, limit=400):
    text = redact(text).replace("\n", " ⏎ ")
    return text if len(text) <= limit else text[:limit] + " [...]"


def est(stamp):
    moment = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return f"{stamp} = {moment.astimezone(EST):%Y-%m-%d %H:%M:%S} EST"


def manifest(path):
    entries = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        digest, name = line[:64], line[66:]
        entries[name[2:] if name.startswith("./") else name] = digest
    return entries


def commit_files(commit):
    listing = subprocess.run(["git", "ls-tree", "-r", "-z", commit], capture_output=True,
                             check=True).stdout.decode("utf-8")
    entries = []
    for item in filter(None, listing.split("\0")):
        meta, name = item.split("\t", 1)
        entries.append((name, meta.split()[2]))
    batch = subprocess.run(["git", "cat-file", "--batch"], capture_output=True, check=True,
                           input="".join(blob + "\n" for _, blob in entries).encode()).stdout
    files, at = {}, 0
    for name, blob in entries:
        end = batch.index(b"\n", at)
        size = int(batch[at:end].split()[2])
        files[name] = hashlib.sha256(batch[end + 1:end + 1 + size]).hexdigest()
        at = end + 1 + size + 1
    return files


def strings(node):
    if isinstance(node, str):
        yield node
        if node[:1] in "{[":
            try:
                yield from strings(json.loads(node))
            except ValueError:
                pass
    elif isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)


def prediction_sentences():
    text = PREDICTIONS.read_text(encoding="utf-8")
    section = text.split("## My predictions", 1)[1].split("\n## ", 1)[0]
    sentences = []
    for line in section.splitlines():
        line = re.sub(r"^\d+\.\s+", "", line.strip())
        for sentence in re.split(r"(?<!a\.m\.)(?<!p\.m\.)(?<=[.?!”])\s+(?=[A-Z`“])", line):
            sentence = " ".join(sentence.split())
            if sentence:
                sentences.append(sentence)
    return sentences


def segments(command):
    """-> (list of token lists, list of heredoc bodies). Raises ValueError if unparsable."""
    bodies = []

    def keep(match):
        bodies.append(match.group(4))
        return f"__HEREDOC{len(bodies) - 1}__{match.group(3)}"

    command = HEREDOC.sub(keep, command.replace("\\\n", " "))
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()<>\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    parts, current = [], []
    for token in lexer:
        if token and set(token) <= set(";&|()\n"):
            if current:
                parts.append(current)
            current = []
        else:
            current.append(token)
    if current:
        parts.append(current)
    return parts, bodies


def python_flags(argv, bodies):
    flags, code, module, script, rest = "", None, None, None, iter(argv[1:])
    for token in rest:
        if token in ("-W", "-X"):
            next(rest, None)
        elif token == "-c":
            code = next(rest, "")
            break
        elif token == "-m":
            module = next(rest, "")
            break
        elif token == "-":
            script = "-"
            break
        elif token.startswith("--"):
            if token in ("--version", "--help"):
                return []
        elif token.startswith("-"):
            flags += token[1:]
        else:
            script = token
            break
    problems = []
    if "B" not in flags:
        problems.append("Python without -B")
    if module is not None and module not in ALLOWED_MODULES:
        problems.append(f"python -m {module}")
    if script not in (None, "-") and script not in ALLOWED_SCRIPTS:
        problems.append(f"python script {script}")
    texts = [code] if code else []
    texts += [bodies[int(MARK.match(t).group(1))] for t in argv if MARK.match(t)]
    for text in texts:
        for line in text.splitlines():
            if PY_RISK.search(line):
                problems.append(f"Python code: {line.strip()[:160]}")
    return problems


def judge(command):
    """-> list of reasons this command needs a person's reading."""
    try:
        parts, bodies = segments(command)
    except ValueError as error:
        return [f"could not parse ({error})"]
    reasons = []
    for tokens in parts:
        for index, token in enumerate(tokens):
            if token in (">", ">>", "&>", "&>>", ">|") or (token == ">&" and index + 1 < len(tokens)
                                                          and not re.fullmatch(r"\d+|-", tokens[index + 1])):
                target = tokens[index + 1] if index + 1 < len(tokens) else ""
                if target != "/dev/null":
                    reasons.append(f"redirects output to {target!r}")
        argv = [t for t in tokens if t not in ("<", ">", ">>", "&>", ">&")]
        while argv and (re.match(r"^\w+=", argv[0]) or argv[0] in WRAPPERS):
            argv = argv[1:]
        if not argv:
            continue
        name = argv[0].rsplit("/", 1)[-1]
        if name == "xargs":
            rest = [t for t in argv[1:] if not t.startswith("-")]
            name = rest[0] if rest else ""
            argv = rest
        if name == "git":
            words = iter(argv[1:])
            for word in words:
                if word in ("-C", "-c"):
                    next(words, None)
                elif not word.startswith("-"):
                    args = list(words)
                    if word in GIT_WRITES and not GIT_READ_FORMS.get(word, lambda a: False)(args):
                        reasons.append(f"git {word}")
                    break
        elif name in WRITERS or name in NETWORK or name in OTHER_RUNNERS:
            reasons.append(f"runs {name}")
        elif name == "sed" and any(t.startswith("-i") or t == "--in-place" for t in argv[1:]):
            reasons.append("sed -i")
        elif name == "find" and ("-delete" in argv or any(t in ("-exec", "-execdir", "-ok") for t in argv)):
            reasons.append("find -delete or -exec")
        elif re.fullmatch(r"python(3(\.\d+)?)?", name):
            reasons += python_flags(argv, bodies)
        else:
            for token in argv:
                found = MARK.match(token)
                if found and name not in ("cat",):
                    reasons.append(f"a here-document given to {name}")
    return reasons


def same_text(path, text):
    saved = Path(path).read_text(encoding="utf-8")
    if saved == text:
        return "identical"
    if saved == text + "\n":
        return "identical, plus a final newline"
    return "DIFFERENT"


def main(before, after, commit, transcript, brief, report):
    ok = True
    print("1. The file lists before and after the review")
    same = Path(before).read_bytes() == Path(after).read_bytes()
    listed_before, listed_after = manifest(before), manifest(after)
    print(f"   before: {len(listed_before)} files; after: {len(listed_after)} files; "
          f"identical, byte for byte: {same}")
    ok &= same

    print(f"\n2. The files of commit {commit} against the list after the review")
    committed = commit_files(commit)
    differ = sorted(n for n, digest in committed.items() if listed_after.get(n) != digest)
    print(f"   files in the commit: {len(committed)}; same SHA-256 after the review: "
          f"{len(committed) - len(differ)}; different or missing: {len(differ)}")
    for name in differ:
        print(f"   DIFFERS: {name}")
    for name in sorted(set(listed_after) - set(committed)):
        print(f"   listed after the review but not in the commit: {name}")
    ok &= not differ

    rows = [json.loads(line) for line in Path(transcript).read_text(encoding="utf-8").splitlines() if line.strip()]
    calls, results = {}, []
    for row in rows:
        content = (row.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if row.get("type") == "assistant" and block.get("type") == "tool_use":
                calls[block["id"]] = (row.get("timestamp", ""), block["name"], block.get("input", {}))
    stamps = sorted(r["timestamp"] for r in rows if r.get("timestamp"))
    models = collections.Counter(r["message"].get("model") for r in rows
                                 if r.get("type") == "assistant" and isinstance(r.get("message"), dict))
    print("\n3. The reviewer's run")
    print(f"   transcript rows: {len(rows)}; first: {est(stamps[0])}; last: {est(stamps[-1])}")
    print(f"   models: {dict(models)}")
    compactions = sum(1 for r in rows if r.get("subtype") == "compact_boundary")
    print(f"   times its conversation was compacted: {compactions}")
    tools = collections.Counter(name for _, name, _ in calls.values())
    print(f"   tool calls: {sum(tools.values())}: {dict(tools.most_common())}")
    for stamp, name, data in sorted(calls.values(), key=lambda c: c[0]):
        if name not in ("Bash", "SubagentHandback"):
            print(f"   {name} at {est(stamp)}: {short(json.dumps(data, ensure_ascii=False), 300)}")

    print("\n4. Shell commands that match a pattern for writing, git changes, network or a run "
          "the brief did not allow")
    flagged = 0
    for stamp, name, data in sorted(calls.values(), key=lambda c: c[0]):
        if name != "Bash":
            continue
        reasons = judge(data.get("command", ""))
        if reasons:
            flagged += 1
            print(f"   - {est(stamp)}: {'; '.join(dict.fromkeys(reasons))}")
            print(f"     $ {short(data.get('command', ''))}")
    print(f"   commands matched: {flagged} of {tools.get('Bash', 0)}")

    print("\n5. Tool calls that name the audit note, the pasted predictions or c19b2361")
    named = 0
    for stamp, name, data in sorted(calls.values(), key=lambda c: c[0]):
        command = data.get("command", "") if name == "Bash" else json.dumps(data, ensure_ascii=False)
        if any(word in command for word in NAMED):
            named += 1
            print(f"   - {est(stamp)} ({name})")
            print(f"     $ {short(command, 700)}")
    print(f"   tool calls naming them: {named}")

    print("\n6. The student's prediction sentences, searched in every text of the transcript")
    texts = [" ".join(t.split()) for row in rows for t in strings(row)]
    found = 0
    for sentence in prediction_sentences():
        hits = sum(t.count(sentence) for t in texts)
        found += hits
        print(f"   {hits}  {sentence}")
    print(f"   sentences: {len(prediction_sentences())}; appearances in the transcript: {found}")
    ok &= found == 0

    print("\n7. The saved brief and report against the transcript")
    first = next(r["message"]["content"] for r in rows
                 if r.get("type") == "user" and isinstance((r.get("message") or {}).get("content"), str))
    handback = [data.get("message", "") for _, name, data in calls.values() if name == "SubagentHandback"]
    verdicts = [("brief", brief, same_text(brief, first))]
    verdicts += [("report", report, same_text(report, text)) for text in handback]
    for label, path, verdict in verdicts:
        print(f"   {label}: {path}: {verdict}")
    print(f"   messages handed back: {len(handback)}")
    ok &= len(handback) == 1 and all(v != "DIFFERENT" for *_, v in verdicts)

    print("\nRESULT:", "PASS" if ok else "FAIL",
          "(1, 2, 6 and 7 hold)" if ok else "(see 1, 2, 6 and 7)")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 7:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        sys.exit(2)
    sys.exit(main(*sys.argv[1:]))
