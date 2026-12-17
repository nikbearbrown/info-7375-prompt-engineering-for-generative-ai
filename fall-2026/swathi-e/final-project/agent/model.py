# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 2, 3, 5 and 8.15,
# packet/ACTION-SURFACE.md sections 1 and 3, and tests/test_model.py (commit 53609c5d). NetworkGuard follows the
# pattern of JS4 agent/run.py NetworkGuard (commit 07bf7f9a; see PROVENANCE.md). Replay mode only (milestone 1).
# Live mode added by Claude Code (Opus 5.5) on 2026-12-17 from packet/ACTION-SURFACE.md section 3, packet/PLAN.md
# sections 8.9 and 8.15, tools/preflight_isolation.py and tests/test_model_live.py (commit 320cb417).
"""The Decide step: bounded prompt, response schema, one retry, replay of saved responses and live claude -p.

Replay reads <input_id>-<attempt>.json files whose SHA-256 values are listed in MANIFEST.json, and makes no
network or subprocess call: decide() runs inside NetworkGuard.

Live (LiveSource) runs exactly the launcher verified by tools/preflight_isolation.py (T4: tools disabled, no MCP,
safe mode, no session persistence) from a new empty temporary directory with a minimal environment, and only
after the owner's --live flag, CLI version 2.1.308 and a matching PASS pre-flight record (PLAN.md 8.9).
"""

import contextlib
import datetime
import hashlib
import json
import os
import pathlib
import re
import socket
import subprocess
import tempfile

FIXTURE_PROVENANCE = "FIXTURE — not Claude output"
CLASSIFICATIONS = ("match", "no match", "ambiguous")
RESPONSE_KEYS = {"classification", "reasoning", "case_numbers"}  # as in tools/preflight_isolation.py T4
FILING_FIELDS = ("CASE_NUMBER", "CASE_STATUS", "DECISION_DATE", "JOB_TITLE", "SOC_CODE", "SOC_TITLE",
                 "WORKSITE_CITY", "WORKSITE_STATE")
FENCE = re.compile(r"^```(?:json)?\s*\n(.*)\n```$", re.DOTALL)
INSTRUCTIONS = (
    "Decide whether the employer in this job posting is the same legal employer as one of the candidate "
    "employers below, with Certified H-1B LCA filings for an occupation relevant to the posting title. "
    "The candidates and filings come from public U.S. Department of Labor LCA disclosure data (FY2026). "
    "Use only the evidence below. Answer \"ambiguous\" if the legal employer or the occupational relevance "
    "cannot be resolved from it. If a list is marked truncated, the absence of relevant filings in the "
    "sample alone does not establish \"no match\". Cite only case numbers listed below. Historical filings "
    "do not establish current sponsorship or visa eligibility.\n"
    "Reply with only a JSON object with keys \"classification\" (one of \"match\", \"no match\", "
    "\"ambiguous\"), \"reasoning\" (string) and \"case_numbers\" (list of the case numbers you relied on)."
)


# ---- live launcher: identical to tools/preflight_isolation.py (tests compare them) --------------------------
EXPECTED_CLI_VERSION = "2.1.308"
MODEL = "claude-opus-5-5"
LIVE_TIMEOUT_SECONDS = 300
VERSION_TIMEOUT_SECONDS = 60
ENV_KEYS = ("HOME", "USER", "LOGNAME", "PATH", "TMPDIR")
FIXED_ENV = {"LANG": "en_US.UTF-8", "DISABLE_TELEMETRY": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
             "CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS": "1"}
DISALLOWED = "Bash Read Write Edit Glob Grep WebFetch WebSearch NotebookEdit Agent"
SYSTEM_PROMPT = ("You are a classification component inside an offline test harness. "
                 "Answer the user's request directly in text.")
ALLOWED_BUILTIN_PLUGINS = ("cc-plugin-sec-default", "cc-plugin-agents-md", "cc-plugin-telemetry",
                           "cc-plugin-plugin-authoring")
ALLOWED_BUILTIN_AGENTS = ("claude", "Explore", "general-purpose", "Plan", "web-fetch")
PREFLIGHT_CHECK1_VERSION = 2
REMOTE_SETTINGS = pathlib.Path.home() / ".claude" / "remote-settings.json"
MANAGED_SETTINGS = pathlib.Path("/Library/Application Support/ClaudeCode/managed-settings.json")


class ResponseInvalid(Exception):
    """The response is not JSON or does not follow the schema."""


class ReplayError(Exception):
    """A saved response is missing, changed, or not covered by the verified manifest."""


class LiveRefused(Exception):
    """Live execution refused: the isolation restrictions are not established and verified."""


class NetworkGuard:
    """Blocks every socket connection and subprocess call while active, and counts the attempts.

    Pattern from JS4 agent/run.py NetworkGuard; subprocess targets added because the live launcher will use
    claude -p through subprocess, which replay must never reach.
    """

    TARGETS = ((socket.socket, "connect"), (socket.socket, "connect_ex"), (socket.socket, "sendto"),
               (socket, "create_connection"), (socket, "getaddrinfo"),
               (subprocess, "run"), (subprocess, "Popen"), (subprocess, "call"), (subprocess, "check_output"))

    def __init__(self):
        self.attempts = 0
        self._saved = []

    def _blocked(self, *args, **kwargs):
        self.attempts += 1
        raise ReplayError("network and subprocess access are blocked in replay mode")

    def __enter__(self):
        for owner, name in self.TARGETS:
            self._saved.append((owner, name, getattr(owner, name)))
            setattr(owner, name, self._blocked)
        return self

    def __exit__(self, *exc):
        while self._saved:
            owner, name, original = self._saved.pop()
            setattr(owner, name, original)
        return False


def build_prompt(employer, posting_title, retrieval):
    """Prompt with only approved fields (ACTION-SURFACE section 3); deterministic for the same input."""
    candidates = [{"legal_employer_name": c["employer_name"],
                   "dba_names": list(c["dba_names"]),
                   "filing_counts_by_status": dict(sorted(c["filing_counts"].items())),
                   "certified_filings_total": c["certified_total"],
                   "certified_filings_truncated": c["certified_truncated"],
                   "newest_certified_filings": [{k: f[k] for k in FILING_FIELDS if k in f}
                                                for f in c["certified_filings"]]}
                  for c in retrieval["candidates"]]
    evidence = {"posting_employer": employer, "posting_title": posting_title,
                "candidate_employers_total": retrieval["candidates_total"],
                "candidate_employers_truncated": retrieval["candidates_truncated"],
                "candidates": candidates}
    return INSTRUCTIONS + "\n\nEvidence:\n" + json.dumps(evidence, indent=2, ensure_ascii=False)


def parse_response(text):
    """{"classification", "reasoning", "case_numbers"} or ResponseInvalid."""
    text = (text or "").strip() if isinstance(text, str) else ""
    if match := FENCE.match(text):
        text = match.group(1).strip()
    try:
        data = json.loads(text)
    except ValueError:
        raise ResponseInvalid("response is not JSON") from None
    if not isinstance(data, dict) or set(data) != RESPONSE_KEYS:
        raise ResponseInvalid(f"response keys must be exactly {sorted(RESPONSE_KEYS)}")
    if data["classification"] not in CLASSIFICATIONS:
        raise ResponseInvalid(f"classification {data['classification']!r} is not one of {CLASSIFICATIONS}")
    if not isinstance(data["reasoning"], str):
        raise ResponseInvalid("reasoning is not a string")
    cases = data["case_numbers"]
    if not isinstance(cases, list) or not all(isinstance(c, str) for c in cases):
        raise ResponseInvalid("case_numbers is not a list of strings")
    return {"classification": data["classification"], "reasoning": data["reasoning"], "case_numbers": cases}


class ReplaySource:
    """Saved responses in responses_dir, verified against MANIFEST.json (whose SHA-256 must match)."""

    execution_mode = "replay"

    def __init__(self, responses_dir, manifest_sha256):
        self.responses_dir = pathlib.Path(responses_dir)
        try:
            data = (self.responses_dir / "MANIFEST.json").read_bytes()
        except OSError as error:
            raise ReplayError(f"replay manifest unreadable: {error}") from None
        if hashlib.sha256(data).hexdigest() != manifest_sha256:
            raise ReplayError("replay manifest SHA-256 does not match the approved value")
        self.files = json.loads(data)["files"]

    def get(self, input_id, attempt, prompt=None):
        """{"text", "provenance"} for one saved attempt; ReplayError if missing or changed (prompt is ignored)."""
        name = f"{input_id}-{attempt}.json"
        if name not in self.files:
            raise ReplayError(f"no saved response {name} in the manifest")
        try:
            data = (self.responses_dir / name).read_bytes()
        except OSError as error:
            raise ReplayError(f"saved response {name} unreadable: {error}") from None
        if hashlib.sha256(data).hexdigest() != self.files[name]:
            raise ReplayError(f"saved response {name} does not match its manifest SHA-256")
        record = json.loads(data)
        if record.get("input_id") != input_id or record.get("attempt") != attempt:
            raise ReplayError(f"saved response {name} is labelled for another input or attempt")
        return {"text": record["text"], "provenance": record["provenance"]}


def live_command():
    """The pre-flight T4 launcher command (tools/preflight_isolation.py isolated_command)."""
    return (["claude", "-p", "--model", MODEL, "--tools", "", "--disallowedTools", DISALLOWED,
             "--permission-mode", "dontAsk", "--permission-prompts", "none",
             "--safe-mode", "--restricted", "--disable-slash-commands",
             "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
             "--no-session-persistence",
             "--system-prompt", SYSTEM_PROMPT,
             "--output-format", "stream-json", "--verbose"])


def live_env():
    """The pre-flight minimal environment: ENV_KEYS present in os.environ, plus FIXED_ENV; nothing else."""
    env = {key: os.environ[key] for key in ENV_KEYS if key in os.environ}
    env.update(FIXED_ENV)
    return env


def _subprocess_runner(cmd, *, input, env, cwd, timeout):
    return subprocess.run(cmd, input=input, env=env, cwd=cwd, timeout=timeout, capture_output=True, text=True)


def _file_sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "absent"


def current_settings_hashes():
    """The settings hashes the pre-flight recorded, computed now (tools/preflight_isolation.py sha256_file)."""
    return {"remote_settings_sha256": _file_sha256(REMOTE_SETTINGS),
            "managed_settings_sha256": _file_sha256(MANAGED_SETTINGS)}


def _version_word(text):
    words = (text or "").split()
    return words[0] if words else ""


def parse_stream(stdout):
    """(init event or None, assistant content blocks, result event or None) from stream-json output."""
    init, blocks, result = None, [], None
    for line in (stdout or "").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            init = event
        elif event.get("type") == "assistant":
            blocks.extend(b for b in (event.get("message") or {}).get("content") or [] if isinstance(b, dict))
        elif event.get("type") == "result":
            result = event
    return init, blocks, result


def _isolation_problems(init, blocks, work_dir):
    """The pre-flight check 1 (v2) and check 2 rules, applied to every live call."""
    if init is None:
        return ["no system/init event"]
    problems = []
    if init.get("tools") != []:
        problems.append(f"tools enabled: {init.get('tools')!r}")
    if init.get("mcp_servers") != []:
        problems.append("MCP servers present")
    for key in ("skills", "slash_commands"):
        if init.get(key):
            problems.append(f"{key} not empty")
    for plugin in init.get("plugins") or []:
        if not (isinstance(plugin, dict) and plugin.get("name") in ALLOWED_BUILTIN_PLUGINS
                and plugin.get("path") == "builtin"):
            problems.append(f"plugin not allowed: {plugin!r}")
    for agent in init.get("agents") or []:
        if agent not in ALLOWED_BUILTIN_AGENTS:
            problems.append(f"agent not allowed: {agent!r}")
    cwd = init.get("cwd")
    if not cwd or os.path.realpath(cwd) != os.path.realpath(work_dir):
        problems.append("cwd is not the empty working directory")
    if MODEL not in str(init.get("model", "")):
        problems.append("model differs")
    if any(b.get("type") == "tool_use" for b in blocks):
        problems.append("tool_use block in the response")
    return problems


class LiveSource:
    """Live claude -p calls, allowed only after every PLAN.md 8.9 condition is verified."""

    execution_mode = "live"

    def __init__(self, live, preflight_summary_path, preflight_summary_sha256, runner=None, settings_hashes=None):
        if live is not True:
            raise LiveRefused("live mode needs the owner's explicit --live flag (PLAN.md 8.9)")
        self.runner = runner or _subprocess_runner
        try:
            data = pathlib.Path(preflight_summary_path).read_bytes()
        except OSError as error:
            raise LiveRefused(f"pre-flight record unreadable: {error}") from None
        if hashlib.sha256(data).hexdigest() != preflight_summary_sha256:
            raise LiveRefused("pre-flight record SHA-256 does not match the approved value")
        try:
            record = json.loads(data)
        except ValueError:
            raise LiveRefused("pre-flight record is not JSON") from None
        t4 = (record.get("tests") or {}).get("T4") or {}
        expected = {"overall": "PASS", "check1_version": PREFLIGHT_CHECK1_VERSION, "model": MODEL,
                    "fixed_environment": FIXED_ENV}
        problems = [key for key, value in expected.items() if record.get(key) != value]
        if _version_word(record.get("claude_version")) != EXPECTED_CLI_VERSION:
            problems.append("claude_version")
        if t4.get("command") != live_command():
            problems.append("tests.T4.command")
        settings = (settings_hashes or current_settings_hashes)()
        problems += [key for key in ("remote_settings_sha256", "managed_settings_sha256")
                     if settings.get(key) != record.get(key)]
        if problems:
            raise LiveRefused(f"pre-flight record does not match the current launcher: {problems}")
        with tempfile.TemporaryDirectory(prefix="final-project-claude-") as work_dir:
            done = self.runner(["claude", "--version"], input=None, env=live_env(), cwd=work_dir,
                               timeout=VERSION_TIMEOUT_SECONDS)
        if done.returncode != 0 or _version_word(done.stdout) != EXPECTED_CLI_VERSION:
            raise LiveRefused(f"claude --version is {(done.stdout or '').strip()!r}, expected {EXPECTED_CLI_VERSION}")

    def get(self, input_id, attempt, prompt=None):
        """One isolated claude -p call; {"text", "provenance"}. LiveRefused if isolation is not verified."""
        if not isinstance(prompt, str) or not prompt:
            raise LiveRefused("a live call needs the prompt")
        with tempfile.TemporaryDirectory(prefix="final-project-claude-") as work_dir:
            try:
                done = self.runner(live_command(), input=prompt, env=live_env(), cwd=work_dir,
                                   timeout=LIVE_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                done = None
            if done is not None:
                init, blocks, result = parse_stream(done.stdout)
                problems = _isolation_problems(init, blocks, work_dir)
                if problems:
                    raise LiveRefused(f"live call {input_id} attempt {attempt} not isolated: {problems}")
        text = (result or {}).get("result") if done is not None and done.returncode == 0 else ""
        stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        return {"text": text if isinstance(text, str) else "",
                "provenance": f"actual model response ({MODEL}, {stamp})"}


def decide(source, input_id, employer, posting_title, retrieval, authorize_model_call):
    """One initial call and at most one retry after an invalid response (PLAN.md section 3)."""
    prompt = build_prompt(employer, posting_title, retrieval)
    result = {"execution_mode": source.execution_mode, "provenance": None,
              "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(), "attempts": 0,
              "retry_count": 0, "valid": False, "classification": None, "reasoning": None, "case_numbers": [],
              "errors": []}
    guard = NetworkGuard() if source.execution_mode == "replay" else contextlib.nullcontext()
    with guard:
        for attempt in (1, 2):
            authorize_model_call()
            response = source.get(input_id, attempt, prompt)
            result.update(attempts=attempt, retry_count=attempt - 1, provenance=response["provenance"])
            try:
                parsed = parse_response(response["text"])
            except ResponseInvalid as error:
                result["errors"].append(f"attempt {attempt}: {error}")
                continue
            result.update(parsed, valid=True)
            return result
    return result
