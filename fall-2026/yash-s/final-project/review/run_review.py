#!/usr/bin/env python3
"""The independent audit (packet/audit-note.md): one fresh Claude session reviews an isolated, read-only copy of the work.

ADAPTED by Claude Code on 2026-12-19 from JS5 review/run_review.py (commit 3c7725f8, used once on 2026-12-13).
What changed: the folder and the brief are the final project's; the prediction commit is found from git (the last
commit that changed packet/audit-note.md) instead of being written into this file; the saved metadata has the home-folder
path replaced by "~". The isolation is JS5's, unchanged.

    python3 -B review/run_review.py --copy-dir DIR              DRY RUN: build and verify the copy, print the command.
                                                                Nothing is sent anywhere.
    python3 -B review/run_review.py --copy-dir DIR --launch     Run the review ONCE (only after my approval). This sends
                                                                the copy's files to Anthropic through my logged-in
                                                                Claude Code account, and it costs money.

The copy (DIR, outside the repository; use a neutral path such as /tmp/fp-review, so no user name appears in it):
  - holds only files committed in git (git ls-files), byte-checked against their git blobs, laid out as in the repository
    so relative links work: the final-project brief, my JS1-JS5 folders and the final-project folder;
  - leaves out the files listed in WITHHELD below, and lists their names in DIR/WITHHELD.md;
  - is scanned for the text of my predictions in packet/audit-note.md, read from the repository at run time, so that
    no prediction text needs to appear in this script; any hit stops the run;
  - has no CLAUDE.md, AGENTS.md, .claude or .git, in it or above it, and no Claude Code memory folder exists for it.

The session: the newest Claude Code CLI bundled with the VS Code extension, run with cwd = DIR and
  --safe-mode (no CLAUDE.md, skills, plugins, hooks or MCP), --strict-mcp-config (no MCP servers),
  --tools/--allowedTools Read,Grep,Glob (no Bash, no editing, no web), --disable-slash-commands,
  --no-session-persistence (nothing saved), --max-budget-usd, and an explicit --model. No --continue or --resume.

Saved (create-only):
  review/local-only/independent-review-<stamp>.jsonl   the raw session log (git-ignored: it has machine paths)
  review/independent-review-<date>.response.md          the final response, byte for byte, nothing added or removed
  review/independent-review-<date>.meta.json            date, model as reported by the session, cost, method,
                                                        the files it read, and the independence checks
Nothing is retried. Standard library only.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FP = HERE.parent
REPO = FP.parents[2]
REL = "fall-2026/yash-s/final-project"
INCLUDE = ["assignments/assignment-final-project.md",
           "fall-2026/yash-s/js1-contract-and-watch", "fall-2026/yash-s/js2-loop-tools-diff",
           "fall-2026/yash-s/js3-filter-tool-score", "fall-2026/yash-s/js4-plan-evidence-memory",
           "fall-2026/yash-s/js5-gate-register-run", REL]
WITHHELD = [f"{REL}/packet/audit-note.md", f"{REL}/FRICTIONAL.md", f"{REL}/review/run_review.py"]
PROMPT = HERE / "independent-review-prompt.md"
TOOLS = ["Read", "Grep", "Glob"]
MODEL = "claude-opus-5-5"
BUDGET_USD = "10"


def git(*args):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)


def blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def cli():
    found = sorted(Path.home().glob(".vscode/extensions/anthropic.claude-code-*-darwin-arm64/resources/native-binary/claude"),
                   key=lambda p: [int(x) for x in re.findall(r"\d+", p.parts[-4].split("claude-code-")[1])])
    if not found:
        sys.exit("no bundled Claude Code CLI found")
    return found[-1]


def project_slug(path):
    return re.sub(r"[^A-Za-z0-9-]", "-", str(path))


def predictions():
    """The text of my predictions, from the repository's committed audit note (never copied, never printed).
    Every "My prediction:" must be written (at least 20 characters): the questions alone do not count."""
    text = git("show", f"HEAD:{REL}/packet/audit-note.md").stdout
    m = re.search(r"### My audit predictions.*?(?=\n## )", text, re.S | re.I)
    if not m:
        sys.exit("my predictions are not in the committed audit note: the review cannot run before them")
    section = re.sub(r"\*\*", "", m.group(0))
    answers = [a.strip() for a in re.findall(r"My prediction:(.*?)(?=\n\s*P\d+\.|\Z)", section, re.S)]
    if len(answers) < 4 or not all(len(a) >= 20 for a in answers):
        sys.exit("my predictions are not all written in the committed audit note: the review cannot run before them")
    parts = re.split(r"(?<=[.:])\s+|\n+", "\n".join(answers))
    return [p.strip() for p in parts if len(p.strip()) >= 20]


def build(copy_dir):
    out, ok = [], True

    def check(cond, text):
        nonlocal ok
        ok = ok and bool(cond)
        out.append(("PASS  " if cond else "FAIL  ") + text)

    # order and cleanliness
    pred_commit = git("log", "-1", "--format=%h", "--", f"{REL}/packet/audit-note.md").stdout.strip()
    head = git("log", "-1", "--format=%h %cd", "--date=iso").stdout.strip()
    check(pred_commit, f"my predictions are committed (the last commit that changed packet/audit-note.md: "
                       f"{pred_commit or 'none'}; HEAD {head}); the review runs after it")
    check(git("status", "--porcelain", "--", *INCLUDE).stdout == "", "the included paths have no uncommitted changes")
    preds = predictions()
    check(len(preds) >= 4, f"read {len(preds)} prediction sentences from the committed audit note (used only for the scan)")

    # the copy
    if copy_dir.exists():
        sys.exit(f"{copy_dir} already exists; remove it or choose another --copy-dir (the copy is always built fresh)")
    listing = git("ls-files", "-s", "-z", "--", *INCLUDE).stdout.split("\0")
    files, nbytes = [], 0
    for line in filter(None, listing):
        meta, path = line.split("\t", 1)
        blob = meta.split()[1]
        if path in WITHHELD:
            continue
        data = (REPO / path).read_bytes()
        if blob_sha1(data) != blob:
            check(False, f"{path} differs from its git blob")
            continue
        dest = copy_dir / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        files.append((path, hashlib.sha256(data).hexdigest()))
        nbytes += len(data)
    (copy_dir / "WITHHELD.md").write_text("# Withheld from this copy\n\nThese files exist in the submission but were withheld "
                                          "from this review copy:\n\n" + "".join(f"- `{w}`\n" for w in WITHHELD),
                                          encoding="utf-8")
    manifest = hashlib.sha256("".join(f"{p}\t{h}\n" for p, h in files).encode()).hexdigest()
    check(files, f"copied {len(files)} committed files ({nbytes / 1e6:.1f} MB), each byte-checked against its git blob")
    check(not any((copy_dir / w).exists() for w in WITHHELD), f"the {len(WITHHELD)} withheld files are absent: {WITHHELD}")

    # no prediction text anywhere in the copy
    hits = []
    for p in copy_dir.rglob("*"):
        if p.is_file() and p.suffix in {".md", ".txt", ".py", ".json", ".jsonl", ".csv"} and p.stat().st_size < 5_000_000:
            t = re.sub(r"\*\*", "", p.read_text(encoding="utf-8", errors="replace"))
            hits += [str(p.relative_to(copy_dir)) for s in preds if s in t]
    check(not hits, f"none of the {len(preds)} prediction sentences appears in any copied file{': ' + str(sorted(set(hits))) if hits else ''}")

    # nothing that would load context into the session
    found = [str(p) for p in copy_dir.rglob("*") if p.name in {"CLAUDE.md", "AGENTS.md", ".claude", ".git"}]
    above = [str(d / n) for d in copy_dir.parents for n in ("CLAUDE.md", "AGENTS.md", ".claude") if (d / n).exists()]
    check(not found and not above, "no CLAUDE.md, AGENTS.md, .claude or .git in the copy or any folder above it")
    mem = Path.home() / ".claude" / "projects" / project_slug(copy_dir)
    check(not mem.exists(), "no Claude Code project or memory folder exists for the copy's path")
    return ok, out, {"files": len(files), "bytes": nbytes, "manifest_sha256": manifest, "withheld": WITHHELD,
                     "head": head, "prediction_commit": pred_commit}, mem


def command(prompt_text):
    return [str(cli()), "-p", prompt_text, "--model", MODEL, "--tools", ",".join(TOOLS), "--allowedTools", ",".join(TOOLS),
            "--strict-mcp-config", "--safe-mode", "--disable-slash-commands", "--no-session-persistence",
            "--max-budget-usd", BUDGET_USD, "--output-format", "stream-json", "--verbose"]


def inside(path, root):
    try:
        (root / path).resolve().relative_to(root.resolve()) if not os.path.isabs(path) else Path(path).resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def analyse(raw_lines, copy_dir, mem):
    msgs = [json.loads(x) for x in raw_lines if x.strip()]
    init = next((m for m in msgs if m.get("type") == "system" and m.get("subtype") == "init"), {})
    result = next((m for m in reversed(msgs) if m.get("type") == "result"), {})
    calls, errors = [], []
    for m in msgs:
        for b in (m.get("message") or {}).get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                calls.append({"name": b.get("name"), "input": b.get("input", {})})
            if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                c = b.get("content")
                errors.append((c if isinstance(c, str) else json.dumps(c))[:200])
    paths = [c["input"].get("file_path") or c["input"].get("path") for c in calls]
    outside = [p for p in paths if p and not inside(p, copy_dir)]
    mem_keys = {k: v for k, v in init.items() if "memory" in k.lower() or "claude_md" in k.lower()}
    checks = {
        "init_tools_only_read_grep_glob": sorted(init.get("tools") or []) == sorted(TOOLS),
        "init_tools": init.get("tools"),
        "init_mcp_servers": init.get("mcp_servers"),
        "no_mcp_servers": not init.get("mcp_servers"),
        "init_memory_fields": mem_keys,
        "no_memory_loaded": all(not v for v in mem_keys.values()),
        "cwd_is_the_copy": Path(init.get("cwd", "/nonexistent")).resolve() == copy_dir.resolve(),
        "every_tool_call_allowed": all(c["name"] in TOOLS for c in calls),
        "every_path_inside_the_copy": not outside,
        "paths_outside_the_copy": [p.replace(str(Path.home()), "~") for p in outside],
        "tool_errors": len(errors),
        "tool_error_samples": errors[:5],
        "memory_folder_after_run": [str(p.relative_to(mem)) for p in mem.rglob("*")] if mem.exists() else "none",
    }
    rel = sorted({str(Path(p).resolve().relative_to(copy_dir.resolve())) if os.path.isabs(p) else p
                  for p in paths if p and inside(p, copy_dir)})
    return init, result, calls, checks, rel


def main(argv=None):
    ap = argparse.ArgumentParser(description="The independent audit: dry run by default.")
    ap.add_argument("--copy-dir", required=True, help="where to build the review copy (outside the repository)")
    ap.add_argument("--launch", action="store_true", help="run the review once (only after my approval)")
    a = ap.parse_args(argv)
    copy_dir = Path(a.copy_dir).resolve()
    if REPO.resolve() in copy_dir.parents or copy_dir == REPO.resolve():
        sys.exit("the copy must be outside the repository")
    ok, lines, copy_info, mem = build(copy_dir)
    print("\n".join(lines))
    prompt_text = PROMPT.read_text(encoding="utf-8")
    cmd = command(prompt_text)
    shown = [c if c != prompt_text else '"$(cat review/independent-review-prompt.md)"' for c in cmd]
    print(f"\ncwd: {copy_dir}\ncommand: {' '.join(shown)}")
    print(f"prompt sha256: {hashlib.sha256(prompt_text.encode()).hexdigest()}  copy manifest sha256: {copy_info['manifest_sha256']}")
    if not ok:
        print("\nSTOPPED: a check failed; nothing was sent.")
        return 1
    if not a.launch:
        print("\nDRY RUN: nothing was sent. Run again with --launch only after approval.")
        return 0

    now = datetime.datetime.now(datetime.timezone.utc)
    date_et = (now - datetime.timedelta(hours=5)).strftime("%Y-%m-%d")
    stamp = now.strftime("%Y-%m-%dT%H%M%SZ")
    response_path = HERE / f"independent-review-{date_et}.response.md"
    meta_path = HERE / f"independent-review-{date_et}.meta.json"
    if response_path.exists() or meta_path.exists():
        sys.exit("a review response for today already exists: the review runs once")
    (HERE / "local-only").mkdir(exist_ok=True)
    raw_path = HERE / "local-only" / f"independent-review-{stamp}.jsonl"
    version = subprocess.run([cmd[0], "--version"], capture_output=True, text=True).stdout.strip()
    with open(raw_path, "x", encoding="utf-8") as raw, open(raw_path.with_suffix(".stderr.txt"), "x", encoding="utf-8") as err:
        proc = subprocess.run(cmd, cwd=copy_dir, stdout=raw, stderr=err, text=True, timeout=3600)
    ended = datetime.datetime.now(datetime.timezone.utc)
    init, result, calls, checks, read = analyse(raw_path.read_text(encoding="utf-8").splitlines(), copy_dir, mem)
    response = result.get("result")
    if isinstance(response, str):
        with open(response_path, "x", encoding="utf-8", newline="") as f:
            f.write(response)                                            # verbatim: nothing added or removed
    counts = {}
    for c in calls:
        counts[c["name"]] = counts.get(c["name"], 0) + 1
    meta = {
        "what": "The independent audit (packet/audit-note.md): one fresh Claude session over a read-only copy of the work",
        "started_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "ended_utc": ended.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cli": f"Claude Code {version} (bundled with the VS Code extension), my logged-in account",
        "model_requested": MODEL, "model_reported_by_session": init.get("model"),
        "models_billed": sorted((result.get("modelUsage") or {}).keys()),
        "cost_usd": result.get("total_cost_usd"), "duration_ms": result.get("duration_ms"), "num_turns": result.get("num_turns"),
        "result_subtype": result.get("subtype"), "is_error": result.get("is_error"), "cli_exit_code": proc.returncode,
        "flags": [c for c in cmd[1:] if c != prompt_text],
        "prompt_file": f"{REL}/review/{PROMPT.name}", "prompt_sha256": hashlib.sha256(prompt_text.encode()).hexdigest(),
        "response_file": response_path.name if isinstance(response, str) else None,
        "response_sha256": hashlib.sha256(response.encode()).hexdigest() if isinstance(response, str) else None,
        "copy": copy_info, "tool_calls": counts, "files_read_or_searched": read,
        "independence_checks": checks,
        "raw_log": f"review/local-only/{raw_path.name} (git-ignored; it contains machine paths)",
    }
    with open(meta_path, "x", encoding="utf-8") as f:
        f.write(json.dumps(meta, indent=1, ensure_ascii=False).replace(str(Path.home()), "~") + "\n")
    print(f"\nmodel reported: {init.get('model')}  cost: {result.get('total_cost_usd')}  turns: {result.get('num_turns')}  "
          f"subtype: {result.get('subtype')}  tool calls: {counts}")
    print("independence:", json.dumps({k: v for k, v in checks.items() if not k.endswith("samples")}, ensure_ascii=False))
    print(f"saved: {response_path.name if isinstance(response, str) else 'NO RESPONSE TEXT'}, {meta_path.name}, local-only/{raw_path.name}")
    return 0 if isinstance(response, str) and not result.get("is_error") else 1


if __name__ == "__main__":
    sys.exit(main())
