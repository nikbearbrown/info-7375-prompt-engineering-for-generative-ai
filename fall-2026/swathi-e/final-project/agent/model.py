# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 2, 3, 5 and 8.15,
# packet/ACTION-SURFACE.md sections 1 and 3, and tests/test_model.py (commit 53609c5d). NetworkGuard follows the
# pattern of JS4 agent/run.py NetworkGuard (commit 07bf7f9a; see PROVENANCE.md). Replay mode only (milestone 1).
"""The Decide step: bounded prompt, response schema, one retry, and replay of saved responses.

Replay reads <input_id>-<attempt>.json files whose SHA-256 values are listed in MANIFEST.json, and makes no
network or subprocess call: decide() runs inside NetworkGuard. Live claude -p mode is not implemented yet.
"""

import hashlib
import json
import pathlib
import re
import socket
import subprocess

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


class ResponseInvalid(Exception):
    """The response is not JSON or does not follow the schema."""


class ReplayError(Exception):
    """A saved response is missing, changed, or not covered by the verified manifest."""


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

    def get(self, input_id, attempt):
        """{"text", "provenance"} for one saved attempt; ReplayError if missing or changed."""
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


def decide(source, input_id, employer, posting_title, retrieval, authorize_model_call):
    """One initial call and at most one retry after an invalid response (PLAN.md section 3)."""
    prompt = build_prompt(employer, posting_title, retrieval)
    result = {"execution_mode": source.execution_mode, "provenance": None,
              "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(), "attempts": 0,
              "retry_count": 0, "valid": False, "classification": None, "reasoning": None, "case_numbers": [],
              "errors": []}
    with NetworkGuard():
        for attempt in (1, 2):
            authorize_model_call()
            response = source.get(input_id, attempt)
            result.update(attempts=attempt, retry_count=attempt - 1, provenance=response["provenance"])
            try:
                parsed = parse_response(response["text"])
            except ResponseInvalid as error:
                result["errors"].append(f"attempt {attempt}: {error}")
                continue
            result.update(parsed, valid=True)
            return result
    return result
