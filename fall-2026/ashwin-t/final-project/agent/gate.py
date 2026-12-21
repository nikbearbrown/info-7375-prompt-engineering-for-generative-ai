"""The human gate (CONTRACT 3.4): show / approve / release.

    def show(run_id)    -> Proposal     builds + fingerprints, opens a 30-minute window
    def approve(run_id) -> Approval     interactive terminal only; refuses without a tty
    def release(run_id) -> dict         recomputes fingerprint; refuses on any difference

**What the gate is for.**  TraceCase "releases nothing until a person approves
that exact proposal".  The word doing the work is *exact*.  A person reads a
proposal, types the first 12 characters of its fingerprint, and what they
approved is pinned to those bytes.  If anything underneath moves between the
approval and the release -- the action, a cited log line, a span, or any deploy
landing in the deploy log -- the recomputed fingerprint no longer matches and
release is refused (CONTRACT 2.4, as amended by C-001).
That refusal is the project's controlled failure (CONTRACT 6), so it has to be
the default behaviour of the code, not an extra check someone remembers to run.

**Release authorises; it does not act.**  CONTRACT 0.4 and 3.2 leave v1 with
read-only tools and no shell, ever.  So ``release`` returns and logs a record
saying this action is now authorised; applying it is a human's job.  A gate
that executed the fix would be the one place in the system able to write to the
service, which is exactly what the contract forbids.

**Run folder layout.**  CONTRACT 2.5/2.6 fix what a run folder contains for the
agent's *reading*; they do not say where the gate's inputs live.  This module
pins the remaining names (see ``DRAFT_FILE`` and friends) so the gate and the
loop can be built in parallel, and every path is overridable so no test ever
writes into the repository's own ``evidence/``.

Clock and terminal are injected (``now=``, ``stdin=``, ``stdout=``) so the
tests are deterministic and never sleep (CONTRACT 0.5).
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Mapping, Optional, Sequence

from agent import checker
from agent.fingerprint import MISSING_SHA, evidence_version, fingerprint, world_version

# ---------------------------------------------------------------------------
# Constants fixed by the contract
# ---------------------------------------------------------------------------

#: CONTRACT 3.4: show "opens a 30-minute window".
WINDOW = timedelta(minutes=30)

#: The person types this many leading characters of the fingerprint.  Twelve
#: hex characters is 48 bits: short enough to retype from a screen without
#: copy-paste, long enough that nobody guesses it or confuses two proposals.
FINGERPRINT_PREFIX_LEN = 12

#: The literal word that completes an approval.  Case-sensitive on purpose: it
#: must be a deliberate act, not a reflexive "y".
APPROVE_WORD = "APPROVE"

# Exit codes, CONTRACT 3.5.
EXIT_OK = 0
EXIT_PARTIAL = 1
EXIT_REFUSED = 2
EXIT_NOT_READY = 3
EXIT_CHECK_FAILED = 4

# Names this module pins (see the module docstring).
DRAFT_FILE = "draft.json"  # {"proposal_id", "diagnosis", "action", "claims"}
EVIDENCE_FILE = "evidence.json"  # [EvidenceRecord, ...]   CONTRACT 2.1
CLAIMS_FILE = "claims.json"  # [Claim, ...]           CONTRACT 2.2
PROPOSAL_FILE = "proposal.json"  # the Proposal show writes  CONTRACT 2.3
RELEASE_FILE = "release.json"  # the record release writes

GATE_LOG = os.path.join("evidence", "approvals", "gate-log.jsonl")
APPROVALS_DIR = os.path.join("evidence", "approvals")
RUNS_DIR = os.path.join("evidence", "runs")

#: Default project root: the folder that contains ``agent/``.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_APPROVAL_RE = re.compile(r"^ap-(\d+)\.json$")

__all__ = [
    "GateRefused",
    "WINDOW",
    "FINGERPRINT_PREFIX_LEN",
    "show",
    "evidence",
    "approve",
    "release",
    "read_log",
    "approval_is_spent",
    "SPENDING_REASONS",
    "main",
]


class GateRefused(Exception):
    """The gate refused to proceed.

    Carries the CONTRACT 3.5 exit code so that every refusal has one obvious
    place where its code is decided, and :func:`main` does not have to guess.
    """

    def __init__(self, reason: str, exit_code: int = EXIT_REFUSED, **detail: Any):
        super().__init__(reason)
        self.reason = reason
        self.exit_code = exit_code
        self.detail = detail


# ---------------------------------------------------------------------------
# Time helpers.  CONTRACT 2: "UTC ISO-8601 with Z".
# ---------------------------------------------------------------------------


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(moment: datetime) -> str:
    """Format as the contract's timestamp: whole seconds, UTC, trailing Z."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(text: str) -> datetime:
    """Parse the contract's timestamp.

    Hand-rolled rather than ``datetime.fromisoformat`` because that only
    learned to accept a trailing "Z" in Python 3.11, and this has to run on 3.9
    as well as 3.12.
    """
    if not isinstance(text, str):
        raise ValueError("timestamp must be a string, got %r" % (text,))
    match = re.match(
        r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?Z$", text
    )
    if not match:
        raise ValueError("not a CONTRACT 2 timestamp: %r" % (text,))
    year, month, day, hour, minute, second = (int(part) for part in match.groups()[:6])
    micro = int((match.group(7) or "0").ljust(6, "0"))
    return datetime(year, month, day, hour, minute, second, micro, tzinfo=timezone.utc)


def _resolve_now(now: Optional[datetime]) -> datetime:
    """Injected clock, defaulting to the real one.

    Every public function takes ``now=`` so no test has to sleep or depend on
    the time of day (CONTRACT 0.5).
    """
    if now is None:
        return utcnow()
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


# ---------------------------------------------------------------------------
# Paths and small IO helpers
# ---------------------------------------------------------------------------


def run_dir(run_id: str, root: Any = None) -> str:
    """The run folder: ``<root>/evidence/runs/<run_id>`` (CONTRACT 2.5)."""
    if not isinstance(run_id, str) or not run_id or "/" in run_id or os.sep in run_id:
        raise GateRefused("run_id must be a single path component: %r" % (run_id,))
    return os.path.join(str(root or PROJECT_ROOT), RUNS_DIR, run_id)


def _read_json(path: str, what: str) -> Any:
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except FileNotFoundError:
        # "not ready" rather than "refused": nothing is wrong, the step that
        # produces this file simply has not run yet (CONTRACT 3.5).
        raise GateRefused("%s not found: %s" % (what, path), EXIT_NOT_READY) from None
    except OSError as exc:
        raise GateRefused("cannot read %s: %s" % (what, exc), EXIT_NOT_READY) from None
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise GateRefused("%s is not valid JSON: %s" % (what, exc), EXIT_CHECK_FAILED) from None


def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def _log(root: Any, event: str, payload: Mapping[str, Any], at: datetime) -> None:
    """Append one event to ``evidence/approvals/gate-log.jsonl``.

    Append-only, one JSON object per line, opened in "a" mode and never
    rewritten: the log of what the gate was asked to do, and what it refused,
    is itself evidence (CONTRACT 0.3), so nothing here may edit history.
    Refusals are logged as loudly as successes -- a gate whose log only shows
    the happy path would be useless for the numbers in CONTRACT 5.
    """
    path = os.path.join(str(root or PROJECT_ROOT), GATE_LOG)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    record = {"at": iso(at), "event": event}
    record.update(payload)
    line = json.dumps(record, ensure_ascii=False, sort_keys=False)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")


# ---------------------------------------------------------------------------
# The fingerprint, computed from live state
# ---------------------------------------------------------------------------


def _cited_ids(claims: Sequence[Mapping[str, Any]], wanted: Sequence[str]) -> List[str]:
    """Evidence ids cited by the claims the proposal names, sorted and unique.

    The proposal carries claim ids (CONTRACT 2.3), so the evidence the
    fingerprint covers is exactly the evidence those claims cite -- no more
    (unrelated evidence must not invalidate an approval) and no less (anything
    the proposal leans on must).
    """
    by_id = {
        claim["claim_id"]: claim
        for claim in claims
        if isinstance(claim, Mapping) and isinstance(claim.get("claim_id"), str)
    }
    out = set()
    for claim_id in wanted:
        claim = by_id.get(claim_id)
        if claim is None:
            raise GateRefused(
                "proposal cites claim %r, which is not in %s" % (claim_id, CLAIMS_FILE),
                EXIT_CHECK_FAILED,
            )
        for evidence_id in claim.get("cites") or []:
            out.add(evidence_id)
    return sorted(out)


def _live_evidence_version(
    evidence: Sequence[Mapping[str, Any]], cited: Sequence[str], folder: str
) -> str:
    """evidence_version computed from what is on disk *now*.

    This is the heart of CONTRACT 2.4.  The sha256 inside a stored
    EvidenceRecord is frozen at collection time, so hashing those would give
    the same answer forever and release could never notice that a cited log
    line had changed.  Instead every cited locator is re-read and re-hashed,
    and a locator that no longer resolves contributes ``MISSING`` -- a
    disappearing citation moves the fingerprint just as a changed one does.

    ``show`` and ``release`` both call this, so "unchanged" means precisely
    "the same bytes at the same locators", with no second definition anywhere.
    """
    index = {
        record["evidence_id"]: record
        for record in evidence
        if isinstance(record, Mapping) and isinstance(record.get("evidence_id"), str)
    }
    pairs = []
    for evidence_id in cited:
        record = index.get(evidence_id)
        if record is None:
            # The evidence set no longer describes something a claim cites.
            pairs.append((evidence_id, MISSING_SHA))
            continue
        current = checker.live_sha256(record, folder)
        pairs.append((evidence_id, current if current is not None else MISSING_SHA))
    return evidence_version(pairs)


def _live_world_version(folder: str) -> str:
    """world_version computed from the deploy log as it stands now (C-001).

    Separate from ``_live_evidence_version`` on purpose.  Evidence is hashed
    only where a claim cites it, so a log line nothing cites may churn freely;
    the deploy list is hashed in full, so *any* deploy -- including one that
    lands after the proposal was built and was therefore never cited -- moves
    the fingerprint and invalidates the approval.  That asymmetry is the whole
    of C-001: a gate that ignored new deploys would bless a world that no
    longer exists, and a gate that noticed every appended log line would refuse
    so often that people would learn to work around it.
    """
    return world_version(checker.deploy_ids(folder))


# How many known values the refusal message lists per source before it
# abbreviates.  A refusal has to be actionable -- "dp-0007 is not there, these
# three are" tells a person what to do next -- without pasting a whole log.
_MAX_NAMED = 8

# --- C-008: which kind of thing each action may act on ---------------------
#
# The kinds a target can be.
TARGET_DEPLOY = "deploy_id"
TARGET_SERVICE = "service"

#: **Data, not inference** -- the same shape as ``policy.ALLOW_LIST``: a short
#: declared table that a reader can check against the contract by eye, rather
#: than rules inferred from an action's name at runtime.
#:
#: It holds exactly the two action names this project produces.  Adding
#: speculative entries would be guessing at actions nobody has specified, and
#: an action nobody has specified is one nobody has decided the target rules
#: for.  Extending this table is the deliberate act of deciding them.
ACTION_TARGET_KIND = {
    "revert_deploy": TARGET_DEPLOY,
    "restart_worker": TARGET_SERVICE,
}

#: Which inventories may satisfy each kind.  A service may be known from the
#: logs or from a span; a deploy only from the deploy list.
_KIND_SOURCES = {
    TARGET_DEPLOY: ("deploys/deploys.json (deploy_id)",),
    TARGET_SERVICE: ("logs/*.log (service)", "traces/*.json (attrs.service)"),
}


def action_target_inventory(folder: str) -> "Dict[str, List[str]]":
    """What the run observed, as the three inventories C-004 names.

    Keyed by a human-readable source label, because the label goes verbatim
    into the refusal message: a refusal that does not say where it looked is
    not a reason, it is just a no.
    """
    return {
        "deploys/deploys.json (deploy_id)": sorted(checker.deploy_ids(folder) or ()),
        "logs/*.log (service)": sorted(checker.log_services(folder)),
        "traces/*.json (attrs.service)": sorted(checker.span_services(folder)),
    }


def _describe(inventory: "Dict[str, List[str]]") -> str:
    parts = []
    for source, values in inventory.items():
        if not values:
            parts.append("%s: nothing" % source)
            continue
        shown = ", ".join(values[:_MAX_NAMED])
        if len(values) > _MAX_NAMED:
            shown += ", ... (%d more)" % (len(values) - _MAX_NAMED)
        parts.append("%s: %s" % (source, shown))
    return "; ".join(parts)


def _check_action_grounded(action: Any, folder: str, *, stage: str = "show") -> str:
    """C-004, narrowed by C-008: the action must name a real thing *of the
    right kind*.

    **Why this exists.**  ``evidence/runs/demo-integration`` proposed
    ``revert_deploy dp-0007`` against a world containing only dp-0001..dp-0003.
    Every citation verified, the fingerprint computed, the suite was green.
    Citation validity was carrying more weight than it can bear: it says the
    bytes behind the *reasoning* are real, and says nothing about whether the
    thing the *action* names exists.

    **Type-matching, not correctness (C-008).**  C-004 looked the target up in
    every inventory and accepted a hit anywhere, on the grounds that deciding
    ``revert_deploy`` may only target a deploy was reasoning about whether the
    action fits.  C-008 reverses that, and the line it draws is narrower than
    the one C-004 refused to cross: a rollback must reference an actual
    deployment id, because "this string exists somewhere in the world" is not
    the same claim as "this is a deploy".  ``revert_deploy api`` names a real
    service and still asks to revert a thing that is not a deploy.

    What stays with the human is unchanged and is the whole point: whether
    reverting dp-0002 is the *right* call.  This function will happily ground
    a catastrophic but well-typed action.

    **Unmapped action names are refused.**  :data:`ACTION_TARGET_KIND` is the
    declaration of which actions the gate knows how to validate; an action
    missing from it is one nobody has decided the target rules for.  Guessing
    the rules at runtime is the inference this table exists to avoid, and
    waving the action through would make the table advisory.  Same fail-closed
    reasoning as C-004, and the same shape as ``policy.ALLOW_LIST``: absent
    means denied.

    ``stage`` picks the consequence.  At ``show`` nothing has been approved
    yet, so an ungrounded action is a failed check (exit 4) and the run is
    rebuilt.  At ``release`` an approval exists and is being invalidated,
    which is the same situation as fingerprint drift: exit 2, and a fresh
    approval -- not a retry -- is required (C-008 change 1).

    Returns the source label the target was found in, for the log.
    """
    refusing = EXIT_CHECK_FAILED if stage == "show" else EXIT_REFUSED
    if stage == "show":
        remedy = "There is no grounded action to approve"
    else:
        # Deliberately not "try again": the approved proposal is void and a
        # person has to look at the new state and say yes again.  Worded to
        # match how fingerprint drift already refuses at release.
        remedy = (
            "Nothing released; this approval is void and a fresh approval is required"
        )

    if not isinstance(action, Mapping):
        raise GateRefused("action must be an object (CONTRACT 2.3)", refusing)

    name = action.get("name")
    kind = ACTION_TARGET_KIND.get(name) if isinstance(name, str) else None
    if kind is None:
        raise GateRefused(
            "action name %r is not in ACTION_TARGET_KIND, so the gate has no "
            "declared rule for what it may target. Declared actions: %s. %s "
            "(C-008)." % (name, ", ".join(sorted(ACTION_TARGET_KIND)) or "none", remedy),
            refusing,
            target=action.get("target"),
            action_name=name,
        )

    target = action.get("target")
    if not isinstance(target, str) or not target.strip():
        # An action with no target names nothing, so there is nothing to
        # ground.  Refused rather than waved through: CONTRACT 2.3 gives every
        # action a target, and "it did not say what it would act on" is not a
        # reason to show it to a person.
        raise GateRefused(
            "action %r has no target to check: an action must name what it acts on "
            "(CONTRACT 2.3, C-004). %s." % (name, remedy),
            refusing,
            target=target,
            action_name=name,
        )

    inventory = action_target_inventory(folder)
    required = _KIND_SOURCES[kind]

    for source in required:
        if target in inventory[source]:
            return source

    # Found, but as the wrong kind of thing.  Reported separately from "not
    # found at all" because they call for different fixes: this one means the
    # proposal named a real object and the wrong one.
    elsewhere = [
        source
        for source, values in inventory.items()
        if source not in required and target in values
    ]
    if elsewhere:
        raise GateRefused(
            "action %r must target a %s, but %r is a %s (found in %s), not a %s. "
            "%s. Whether to act on it is a human judgement; whether it is the "
            "right *kind* of thing is not (C-008)."
            % (
                name,
                kind,
                target,
                TARGET_SERVICE if kind == TARGET_DEPLOY else TARGET_DEPLOY,
                ", ".join(elsewhere),
                kind,
                remedy,
            ),
            refusing,
            target=target,
            action_name=name,
            required_kind=kind,
            found_in=elsewhere,
        )

    raise GateRefused(
        "action target %r was not found in anything this run observed. "
        "Searched %s. Nothing in this run names %r (C-004). %s."
        % (target, _describe(inventory), target, remedy),
        refusing,
        target=target,
        action_name=name,
        required_kind=kind,
        searched=list(inventory),
        inventory=inventory,
    )


def _state(run_id: str, root: Any):
    """Load the run's draft, evidence and claims, and derive the live digests."""
    folder = run_dir(run_id, root)
    draft = _read_json(os.path.join(folder, DRAFT_FILE), DRAFT_FILE)
    evidence = _read_json(os.path.join(folder, EVIDENCE_FILE), EVIDENCE_FILE)
    claims = _read_json(os.path.join(folder, CLAIMS_FILE), CLAIMS_FILE)
    if not isinstance(draft, Mapping):
        raise GateRefused("%s must be an object" % DRAFT_FILE, EXIT_CHECK_FAILED)
    if not isinstance(evidence, list) or not isinstance(claims, list):
        raise GateRefused(
            "%s and %s must be arrays" % (EVIDENCE_FILE, CLAIMS_FILE), EXIT_CHECK_FAILED
        )
    for field in ("diagnosis", "action", "claims"):
        if field not in draft:
            raise GateRefused("%s has no %r" % (DRAFT_FILE, field), EXIT_CHECK_FAILED)
    return folder, draft, evidence, claims


def _recompute(run_id: str, root: Any):
    """Return (folder, draft, evidence, claims, cited, evidence_version, world_version).

    Everything the fingerprint depends on, read fresh from disk every time.
    ``show`` and ``release`` both go through here, so there is exactly one
    definition of "the current state" and the two can never disagree.
    """
    folder, draft, evidence, claims = _state(run_id, root)
    cited = _cited_ids(claims, draft["claims"])
    return (
        folder,
        draft,
        evidence,
        claims,
        cited,
        _live_evidence_version(evidence, cited, folder),
        _live_world_version(folder),
    )


# ---------------------------------------------------------------------------
# show
# ---------------------------------------------------------------------------


def _assemble(run_id: str, root: Any, at: datetime) -> Dict[str, Any]:
    """Everything `show` computes, with NOTHING written and nothing logged.

    Split out of `show` on 2026-12-17 because `gate evidence` -- a command
    whose entire job is to let a person LOOK at a proposal -- was calling
    `show`, and `show` is not an inspection. It rewrites proposal.json with a
    fresh `built_at`, which RESTARTS the 30-minute approval window, and it
    appends a `show` event to the append-only gate log. Reading the evidence
    was therefore changing the approval state and leaving a misleading audit
    trail; entry 16 of evidence/approvals/gate-log.jsonl is a `show` event
    that no person ever saw, written by me testing the inspection command.

    Caught by Ashwin before he ran it:

        "Before I run step 2, make gate evidence genuinely read-only. It
         currently calls show(), which rewrites the proposal, refreshes the
         approval window and adds another show event. Inspecting evidence
         should not alter the approval state."

    A refusal is RETURNED here, not raised, under the "refusal" key. `show`
    raises it; `evidence` renders it, because a reviewer must be able to
    inspect a proposal that the gate would refuse -- that is precisely when
    they most need to see what it says.
    """
    folder, draft, evidence_records, claims, cited, version, world = _recompute(
        run_id, root
    )
    verified = checker.verify(claims, evidence_records, root=folder)
    context = {
        "folder": folder,
        "draft": draft,
        "evidence": evidence_records,
        "claims": claims,
        "verified": verified,
        "cited": cited,
        "evidence_version": version,
        "world_version": world,
        "proposal": None,
        "refusal": None,
        "grounded_in": None,
    }

    bad = {
        claim["claim_id"]: claim.get("citation_status")
        for claim in verified
        if claim.get("claim_id") in draft["claims"]
        and claim.get("citation_status") != checker.VERIFIED
    }
    if bad:
        context["refusal"] = GateRefused(
            "citations do not check out: %s"
            % ", ".join("%s=%s" % pair for pair in sorted(bad.items())),
            EXIT_CHECK_FAILED,
            claims=bad,
        )
        context["refusal_reason"] = "citations"
        context["refusal_claims"] = bad
        return context

    try:
        context["grounded_in"] = _check_action_grounded(draft["action"], folder)
    except GateRefused as refused:
        context["refusal"] = refused
        context["refusal_reason"] = "action_not_grounded"
        return context

    proposal_id = draft.get("proposal_id") or "pr-0001"
    context["proposal"] = {
        "proposal_id": proposal_id,
        "run_id": run_id,
        "diagnosis": draft["diagnosis"],
        "claims": list(draft["claims"]),
        "action": draft["action"],
        "evidence_version": version,
        "world_version": world,
        "fingerprint": fingerprint(draft["diagnosis"], draft["action"], version, world),
        "built_at": iso(at),
    }
    return context


def show(
    run_id: str,
    *,
    root: Any = None,
    now: Optional[datetime] = None,
    write: bool = True,
) -> Dict[str, Any]:
    """Build and fingerprint the proposal; open the 30-minute window.

    Two refusals with exit 4 (check failed), both *before* a person is ever
    shown the proposal, because showing a human something broken and asking
    them to approve it defeats the point of the gate:

    * **citations** -- any cited locator that fails the checker (CONTRACT 3.3);
    * **action groundedness** -- an action target that is not a thing this run
      observed (C-004).

    They are separate on purpose and the log says which fired.  The first is
    about the evidence behind the reasoning, the second about the object of
    the action, and the preserved run at ``evidence/runs/demo-integration`` is
    the case that proved a proposal can pass the first and fail the second.
    """
    at = _resolve_now(now)
    context = _assemble(run_id, root, at)
    folder = context["folder"]
    draft = context["draft"]
    cited = context["cited"]
    version = context["evidence_version"]
    world = context["world_version"]

    refusal = context["refusal"]
    if refusal is not None:
        if context.get("refusal_reason") == "citations":
            _log(
                root,
                "refused",
                {"run_id": run_id, "step": "show", "reason": "citations",
                 "claims": context["refusal_claims"]},
                at,
            )
        else:
            _log(
                root,
                "refused",
                {
                    "run_id": run_id,
                    "step": "show",
                    "reason": "action_not_grounded",
                    "target": refusal.detail.get("target"),
                    "searched": refusal.detail.get("searched"),
                },
                at,
            )
        raise refusal

    grounded_in = context["grounded_in"]
    proposal = context["proposal"]
    proposal_id = proposal["proposal_id"]
    print_fp = proposal["fingerprint"]

    if write:
        _write_json(os.path.join(folder, PROPOSAL_FILE), proposal)
    _log(
        root,
        "show",
        {
            "run_id": run_id,
            "proposal_id": proposal_id,
            "fingerprint": print_fp,
            "evidence_version": version,
            "world_version": world,
            "deploys_seen": checker.deploy_ids(folder),
            "evidence_cited": cited,
            # Which inventory grounded the action (C-004).  Recorded, not
            # judged: a person reading the log can see that the target was
            # found and where, and decide for themselves whether acting on it
            # is right.
            "action_target": draft["action"].get("target"),
            "action_grounded_in": grounded_in,
            # The window opened by show: the person has 30 minutes to approve
            # what they are looking at.
            "window_expires_at": iso(at + WINDOW),
        },
        at,
    )
    return proposal


# ---------------------------------------------------------------------------
# approve
# ---------------------------------------------------------------------------


def _prompt(stdin, stdout, text: str) -> str:
    """Ask one question on the terminal.

    ``input()`` is deliberately not used: it reads the real stdin, which would
    make the tests depend on a terminal.  Reading from an injected stream keeps
    the whole dialogue testable without ever faking a tty for real.
    """
    stdout.write(text)
    stdout.flush()
    line = stdin.readline()
    if line == "":  # EOF: the person closed the input instead of answering
        raise GateRefused("approval input ended before the answer", EXIT_REFUSED)
    return line.strip()


def _next_approval_id(folder: str) -> str:
    highest = 0
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            match = _APPROVAL_RE.match(name)
            if match:
                highest = max(highest, int(match.group(1)))
    return "ap-%04d" % (highest + 1)


def approve(
    run_id: str,
    *,
    root: Any = None,
    now: Optional[datetime] = None,
    stdin=None,
    stdout=None,
) -> Dict[str, Any]:
    """Take an approval from a person at an interactive terminal.

    Refuses (exit 2) when stdin is not a tty.  This is the rule that stops the
    gate being automated away: a script, a CI job or the agent itself piping
    "APPROVE" into this command is precisely the failure the gate exists to
    prevent, and an un-attended pipe is indistinguishable from that.  So the
    check is on the channel, not on who claims to be using it.

    The person types four things: their name, the first 12 characters of the
    fingerprint, a statement, and the word APPROVE.  The fingerprint prefix is
    the one that matters -- it is what ties the signature to *this* proposal
    and makes an approval impossible to transplant onto another one.
    """
    at = _resolve_now(now)
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout

    isatty = getattr(stdin, "isatty", None)
    if not callable(isatty) or not isatty():
        _log(root, "refused", {"run_id": run_id, "step": "approve", "reason": "not_a_tty"}, at)
        raise GateRefused(
            "approve needs an interactive terminal; stdin is not a tty "
            "(CONTRACT 3.4). Run it yourself in a shell.",
            EXIT_REFUSED,
        )

    folder = run_dir(run_id, root)
    proposal = _read_json(os.path.join(folder, PROPOSAL_FILE), PROPOSAL_FILE)
    expected = proposal["fingerprint"]
    built_at = parse_iso(proposal["built_at"])

    # The window show opened.  Approving a proposal that has been sitting
    # around for an hour means approving a screen that may no longer describe
    # live state; the person should ask for a fresh `show`.
    if at > built_at + WINDOW:
        _log(
            root,
            "refused",
            {
                "run_id": run_id,
                "step": "approve",
                "reason": "window_expired",
                "proposal_id": proposal.get("proposal_id"),
                "built_at": proposal["built_at"],
            },
            at,
        )
        raise GateRefused(
            "the 30-minute window opened by `show` closed at %s; run `show` again"
            % iso(built_at + WINDOW),
            EXIT_REFUSED,
        )

    stdout.write("\n")
    stdout.write("Proposal   %s   (run %s)\n" % (proposal["proposal_id"], run_id))
    stdout.write("Diagnosis  %s\n" % proposal["diagnosis"])
    stdout.write("Action     %s\n" % json.dumps(proposal["action"], sort_keys=True))
    stdout.write("Claims     %s\n" % ", ".join(proposal["claims"]))
    stdout.write("Fingerprint %s\n" % expected)
    stdout.write("Window closes %s\n\n" % iso(built_at + WINDOW))

    approver = _prompt(stdin, stdout, "Your name: ")
    if not approver:
        _log(root, "refused", {"run_id": run_id, "step": "approve", "reason": "no_approver"}, at)
        raise GateRefused("an approval needs a name", EXIT_REFUSED)

    typed = _prompt(
        stdin,
        stdout,
        "First %d characters of the fingerprint: " % FINGERPRINT_PREFIX_LEN,
    )
    # Compared case-insensitively only because the digest is lowercase hex and
    # a person retyping it may hold shift; everything else about the prefix is
    # exact.
    if typed.lower() != expected[:FINGERPRINT_PREFIX_LEN].lower():
        _log(
            root,
            "refused",
            {
                "run_id": run_id,
                "step": "approve",
                "reason": "fingerprint_mismatch",
                "proposal_id": proposal.get("proposal_id"),
                "typed": typed,
            },
            at,
        )
        raise GateRefused(
            "that is not this proposal's fingerprint prefix; nothing approved",
            EXIT_REFUSED,
        )

    statement = _prompt(stdin, stdout, "Your statement (what you are approving, and why): ")
    if not statement:
        # The statement is what makes the approval a judgement rather than a
        # keystroke, and it is quoted in the packet.  An empty one is refused.
        _log(root, "refused", {"run_id": run_id, "step": "approve", "reason": "no_statement"}, at)
        raise GateRefused("an approval needs a statement", EXIT_REFUSED)

    word = _prompt(stdin, stdout, "Type %s to approve: " % APPROVE_WORD)
    if word != APPROVE_WORD:
        _log(root, "refused", {"run_id": run_id, "step": "approve", "reason": "not_confirmed"}, at)
        raise GateRefused("not approved (the word %s was not typed)" % APPROVE_WORD, EXIT_REFUSED)

    approvals_dir = os.path.join(str(root or PROJECT_ROOT), APPROVALS_DIR)
    os.makedirs(approvals_dir, exist_ok=True)

    # Key order is CONTRACT 2.4's.  The fingerprint is stored in full even
    # though only 12 characters were typed: the person identified the proposal,
    # the record pins all of it.
    #
    # The release window runs from approved_at, not from built_at.  CONTRACT
    # 3.4 says `show` opens a 30-minute window (checked above) and the example
    # in CONTRACT 2.4 has window_expires_at exactly 30 minutes after
    # approved_at.  Two windows, read literally from the two places: the person
    # has 30 minutes to approve what they were shown, and the approval is good
    # for 30 minutes after that.
    approval = {
        "approval_id": _next_approval_id(approvals_dir),
        "proposal_id": proposal["proposal_id"],
        "fingerprint": expected,
        "approver": approver,
        "statement": statement,
        "approved_at": iso(at),
        "window_expires_at": iso(at + WINDOW),
    }
    # Carried for release's benefit, after the contract's keys so the record
    # still reads as CONTRACT 2.4 shape.
    approval["run_id"] = run_id

    _write_json(os.path.join(approvals_dir, approval["approval_id"] + ".json"), approval)
    _log(
        root,
        "approve",
        {
            "run_id": run_id,
            "approval_id": approval["approval_id"],
            "proposal_id": approval["proposal_id"],
            "fingerprint": expected,
            "approver": approver,
            "window_expires_at": approval["window_expires_at"],
        },
        at,
    )
    stdout.write("\nApproved %s for %s.\n" % (approval["approval_id"], proposal["proposal_id"]))
    return approval


# ---------------------------------------------------------------------------
# release
# ---------------------------------------------------------------------------


#: Refusal reasons that permanently spend the approval they name (C-015).
#: Only fingerprint drift is on this list.  An expired window is a reason to
#: ask again, not evidence that the world moved underneath the signature, and
#: an ungrounded action is a property of the proposal rather than of the
#: approval -- neither should burn a signature that is otherwise sound.
SPENDING_REASONS = frozenset({"fingerprint_changed"})


def read_log(root: Any = None) -> List[Dict[str, Any]]:
    """Every entry in the append-only gate log, in file order.

    Reading only.  Unparseable lines are skipped rather than raising: the log
    is evidence, and one bad line must not make the rest unreadable.
    """
    path = os.path.join(str(root or PROJECT_ROOT), GATE_LOG)
    entries: List[Dict[str, Any]] = []
    if not os.path.exists(path):
        return entries
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                parsed = json.loads(line)
            except ValueError:
                continue
            if isinstance(parsed, Mapping):
                entries.append(dict(parsed))
    return entries


def _spent_approvals(
    root: Any, run_id: str, proposal_id: str
) -> Dict[str, List[str]]:
    """approval_id -> the timestamps at which it was refused for drift.

    Derived from the gate log rather than stored anywhere new.  That is the
    whole design: the log already records every refusal, it is append-only,
    and a fact derived from it cannot be lost, forged separately, or fall out
    of step with the history it describes.  A second file saying "this
    approval is dead" would be a second source of truth, and the first thing
    a determined caller would delete.
    """
    spent: Dict[str, List[str]] = {}
    for entry in read_log(root):
        if entry.get("event") != "refused" or entry.get("step") != "release":
            continue
        if entry.get("reason") not in SPENDING_REASONS:
            continue
        if entry.get("run_id") != run_id or entry.get("proposal_id") != proposal_id:
            continue
        approval_id = entry.get("approval_id")
        if isinstance(approval_id, str):
            spent.setdefault(approval_id, []).append(str(entry.get("at")))
    return spent


def approval_is_spent(run_id: str, approval_id: str, *, root: Any = None) -> bool:
    """Whether this approval has been burned by a fingerprint mismatch.

    Public because the read-only adapter and the console need to say so
    without re-deriving the rule, and two implementations of "is this
    approval still usable" would eventually disagree.
    """
    proposal_path = os.path.join(run_dir(run_id, root), PROPOSAL_FILE)
    try:
        proposal = _read_json(proposal_path, PROPOSAL_FILE)
    except GateRefused:
        return False
    return approval_id in _spent_approvals(root, run_id, proposal.get("proposal_id"))


def _latest_approval(root: Any, run_id: str, proposal_id: str) -> Dict[str, Any]:
    folder = os.path.join(str(root or PROJECT_ROOT), APPROVALS_DIR)
    best = None
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if not _APPROVAL_RE.match(name):
                continue
            record = _read_json(os.path.join(folder, name), name)
            if not isinstance(record, Mapping):
                continue
            if record.get("run_id") not in (None, run_id):
                continue
            if record.get("proposal_id") != proposal_id:
                continue
            # Sorted by id, so the last match is the newest approval; a fresh
            # approval after a refusal supersedes the stale one (CONTRACT 6).
            best = dict(record)
    if best is None:
        raise GateRefused(
            "no approval on file for %s; run `approve` at a terminal first" % proposal_id,
            EXIT_NOT_READY,
        )
    return best


def release(run_id: str, *, root: Any = None, now: Optional[datetime] = None) -> Dict[str, Any]:
    """Recompute the fingerprint from current state and refuse on any difference.

    CONTRACT 2.4: "Release recomputes the fingerprint from live state.  If it
    differs from the approved fingerprint for any reason -- the action changed,
    a cited line changed, a new deploy landed -- release is refused and a fresh
    approval is required."

    "For any reason" is taken at its word: nothing here tries to classify the
    difference or decide that some differences are benign.  The recomputation
    reads the draft and the claims again and re-hashes every cited locator from
    disk, so a changed byte anywhere under a citation produces a different
    digest and a refusal.  Being unable to explain *why* it differs is not a
    reason to let it through.

    C-008 adds a second check here: the action's target is re-validated
    against live state, because a service that disappears between approval
    and release moves no version and the fingerprint cannot see it.

    Since C-001 the recomputation covers two versions: ``evidence_version``
    over the bytes every cited locator resolves to, and ``world_version`` over
    the whole deploy list.  The second is what makes the contract's own
    example -- "a new deploy landed" -- actually refuse; before C-001 an
    uncited deploy could land unnoticed.
    """
    at = _resolve_now(now)
    folder = run_dir(run_id, root)
    proposal = _read_json(os.path.join(folder, PROPOSAL_FILE), PROPOSAL_FILE)
    approval = _latest_approval(root, run_id, proposal["proposal_id"])

    # C-015: an approval that has already been refused for a changed
    # fingerprint is SPENT, and putting the bytes back does not un-spend it.
    #
    # Before this, restoring the evidence made the old signature work again:
    # approve, change a cited line, get refused, change it back, release --
    # and the release went through on the original approval with no human
    # having looked at anything in between.  Demonstrated end to end in
    # tests/test_spent_approvals.py.  The window check is deliberately *after*
    # this one: a spent approval is dead whether or not its window is open.
    spent = _spent_approvals(root, run_id, proposal["proposal_id"])
    if approval.get("approval_id") in spent:
        _log(
            root,
            "refused",
            {
                "run_id": run_id,
                "step": "release",
                "reason": "approval_spent",
                "proposal_id": proposal["proposal_id"],
                "approval_id": approval.get("approval_id"),
                "spent_by": sorted(spent[approval["approval_id"]]),
            },
            at,
        )
        raise GateRefused(
            "approval %s was already refused for a changed fingerprint and "
            "cannot be used again, even though the state now matches. "
            "Restoring evidence is not a substitute for a person looking at "
            "it: collect again, propose again, approve again."
            % approval.get("approval_id"),
            EXIT_REFUSED,
        )

    expires = parse_iso(approval["window_expires_at"])
    if at > expires:
        _log(
            root,
            "refused",
            {
                "run_id": run_id,
                "step": "release",
                "reason": "window_expired",
                "proposal_id": proposal["proposal_id"],
                "approval_id": approval.get("approval_id"),
                "window_expires_at": approval["window_expires_at"],
            },
            at,
        )
        raise GateRefused(
            "the approval window closed at %s; a fresh approval is required"
            % approval["window_expires_at"],
            EXIT_REFUSED,
        )

    # Recomputed from the files as they are now -- deliberately not from any
    # value cached in proposal.json, which is why a tampered run folder cannot
    # talk its way past this.  Since C-001 that includes re-reading the whole
    # deploy log, so a deploy that landed between the approval and this moment
    # is caught even though no claim ever cited it.
    _, draft, _evidence, _claims, cited, version, world = _recompute(run_id, root)
    current = fingerprint(draft["diagnosis"], draft["action"], version, world)

    if current != approval["fingerprint"]:
        _log(
            root,
            "refused",
            {
                "run_id": run_id,
                "step": "release",
                "reason": "fingerprint_changed",
                "proposal_id": proposal["proposal_id"],
                "approval_id": approval.get("approval_id"),
                "approved_fingerprint": approval["fingerprint"],
                "current_fingerprint": current,
                "approved_evidence_version": proposal.get("evidence_version"),
                "current_evidence_version": version,
                "approved_world_version": proposal.get("world_version"),
                "current_world_version": world,
                # Named so the packet can say *which* version moved -- cited
                # evidence or the deploy list -- without re-deriving it.
                "changed": sorted(
                    name
                    for name, before, after in (
                        ("evidence", proposal.get("evidence_version"), version),
                        ("world", proposal.get("world_version"), world),
                    )
                    if before != after
                ),
                "evidence_cited": cited,
            },
            at,
        )
        raise GateRefused(
            "state changed since approval: approved %s, now %s. "
            "Nothing released; collect again, propose again, approve again."
            % (approval["fingerprint"][:FINGERPRINT_PREFIX_LEN],
               current[:FINGERPRINT_PREFIX_LEN]),
            EXIT_REFUSED,
            approved_fingerprint=approval["fingerprint"],
            current_fingerprint=current,
        )

    # C-008 change 1: re-validate the action target against live state.
    #
    # Runs *after* the fingerprint comparison, which is the broader invariant
    # and already covers everything the deploy list can tell us: a deploy that
    # vanishes moves world_version, so it is caught above and reported as
    # fingerprint drift.  What this adds is the case no version can see -- a
    # *service* that disappears from the logs between approval and release.
    # Nothing in evidence_version or world_version tracks the service
    # inventory, so without this the gate would release an action aimed at
    # something that is no longer there.
    try:
        grounded_in = _check_action_grounded(draft["action"], folder, stage="release")
    except GateRefused as refused:
        _log(
            root,
            "refused",
            {
                "run_id": run_id,
                "step": "release",
                "reason": "action_not_grounded",
                "proposal_id": proposal["proposal_id"],
                "approval_id": approval.get("approval_id"),
                "target": refused.detail.get("target"),
                "action_name": refused.detail.get("action_name"),
                "searched": refused.detail.get("searched"),
            },
            at,
        )
        raise

    # Authorisation, not execution: see the module docstring and CONTRACT 3.2.
    record = {
        "release_id": "rl-" + current[:12],
        "proposal_id": proposal["proposal_id"],
        "run_id": run_id,
        "approval_id": approval.get("approval_id"),
        "approver": approval.get("approver"),
        "fingerprint": current,
        "evidence_version": version,
        "world_version": world,
        "action": draft["action"],
        "action_grounded_in": grounded_in,
        "released": True,
        "applied": False,
        "note": "authorised only; v1 tools are read-only (CONTRACT 3.2) and the "
                "gate does not apply the action",
        "released_at": iso(at),
    }
    _write_json(os.path.join(folder, RELEASE_FILE), record)
    _log(
        root,
        "release",
        {
            "run_id": run_id,
            "proposal_id": proposal["proposal_id"],
            "approval_id": approval.get("approval_id"),
            "fingerprint": current,
            "action": draft["action"],
            "action_grounded_in": grounded_in,
        },
        at,
    )
    return record


# ---------------------------------------------------------------------------
# Command line (CONTRACT 3.5 exit codes)
# ---------------------------------------------------------------------------

def evidence(run_id: str, *, now: Optional[datetime] = None, root: Any = None) -> str:
    """Show a person what a proposal is asking them to believe. READ-ONLY.

    WRITES NOTHING. No proposal.json, no gate-log entry, no change to the
    approval window. `_assemble` is the pure half of `show`, and this calls
    only that. tests/test_gate_evidence.py asserts the bytes of
    proposal.json and of the gate log are identical before and after, and
    that an approval valid before this runs is still valid after.

    WHY IT EXISTS. `gate show` prints a proposal whose claims are a list of
    ids -- "cl-001", "cl-002". A reviewer cannot audit that: they can see
    that two claims were made, not what they say, nor what evidence they
    rest on, nor whether that evidence says what the claim says it says. The
    gate's one job is that a person approves the specific thing in front of
    them, and the specific thing was not in front of them.

    It also shows what the run collected and did NOT cite, and what was in
    the run folder and never collected at all. Both were asked for by a
    reviewer who had noticed that the cited records established a cache hit
    and a TTL change but not that the cached value was wrong. Whether the
    missing link is absent from the evidence or merely absent from the
    citations is the difference between an agent that could not know and an
    agent that did not look, and a reviewer cannot tell those apart from the
    citations alone.

    THIS FUNCTION JUDGES NOTHING. Not whether the action is right, not
    whether the diagnosis is correct, not whether a claim is supported by
    what it cites. Those are the reviewer's. A tool that offered an opinion
    on them would be answering the question it exists to ask.
    """
    at = _resolve_now(now)
    context = _assemble(run_id, root, at)
    folder = context["folder"]
    draft = context["draft"]
    records = context["evidence"]
    index = {record["evidence_id"]: record for record in records}
    cited_ids = set()
    out: List[str] = []

    proposal = context["proposal"]
    refusal = context["refusal"]
    out.append("PROPOSAL %s  (run %s)" % (draft.get("proposal_id") or "pr-0001", run_id))
    if proposal is not None:
        out.append("fingerprint %s" % proposal["fingerprint"])
    if refusal is not None:
        out.append("")
        out.append("*** THE GATE WOULD REFUSE THIS PROPOSAL ***")
        out.append("    %s" % refusal.reason)
        out.append("    Shown anyway: a proposal you cannot inspect is one you")
        out.append("    cannot learn anything from.")
    out.append("")
    out.append("DIAGNOSIS")
    out.append("  %s" % draft.get("diagnosis"))
    out.append("")

    verified = context["verified"]
    out.append("CLAIMS AND WHAT THEY CITE  (%d)" % len(verified))
    for claim in verified:
        out.append("")
        out.append("  %s  [citation_status: %s  -- from agent.checker, code]"
                   % (claim["claim_id"], claim.get("citation_status")))
        out.append("    claim: %s" % claim.get("text"))
        if not claim.get("cites"):
            out.append("    cites: NOTHING")
        for evidence_id in claim.get("cites") or []:
            cited_ids.add(evidence_id)
            record = index.get(evidence_id)
            if record is None:
                out.append("    %s: NOT IN THIS RUN'S EVIDENCE" % evidence_id)
                continue
            out.append("    %s  %s  %s"
                       % (evidence_id, record.get("kind"),
                          json.dumps(record.get("locator"), sort_keys=True)))
            out.append("        %s" % record.get("content"))

    out.append("")
    out.append("ACTION THIS PROPOSAL ASKS YOU TO AUTHORISE")
    out.append("  %s" % json.dumps(draft.get("action"), sort_keys=True))
    out.append("")

    out.append("DEPLOY HISTORY THIS RUN OBSERVED  (what an action could target)")
    deploys_path = os.path.join(folder, "deploys", "deploys.json")
    target = (draft.get("action") or {}).get("target") if isinstance(
        draft.get("action"), dict) else None
    if os.path.exists(deploys_path):
        with open(deploys_path) as handle:
            for entry in json.load(handle):
                marker = ("   <-- the action's target"
                          if entry.get("deploy_id") == target else "")
                out.append("  %s%s" % (json.dumps(entry, sort_keys=True), marker))
    else:
        out.append("  (none recorded in this run folder)")

    uncited = [r for r in records if r["evidence_id"] not in cited_ids]
    out.append("")
    out.append("COLLECTED BY THIS RUN BUT NOT CITED  (%d of %d records)"
               % (len(uncited), len(records)))
    out.append("  The agent read these and did not use them. Full text is in")
    out.append("  %s" % os.path.join(folder, "evidence.json"))
    for record in uncited:
        content = record.get("content", "")
        out.append("  %s %-12s %s"
                   % (record["evidence_id"], record.get("kind"),
                      content[:150] + ("..." if len(content) > 150 else "")))

    out.append("")
    out.append("IN THE RUN FOLDER AND NEVER COLLECTED")
    out.append("  What the agent could have read and did not look at.")
    for section in _uncollected_summary(folder, records):
        out.append("  %s" % section)

    out.append("")
    out.append("The gate has checked that the citations resolve and that the action")
    out.append("names something this run actually observed. It has NOT checked that")
    out.append("the action is right, or that it addresses the cause rather than")
    out.append("reducing the effect. That judgement is yours, and nothing above is")
    out.append("an opinion about it.")
    out.append("")
    out.append("This command wrote nothing. The approval window is unchanged.")
    out.append("")
    return "\n".join(out)


def _uncollected_summary(folder: str, records: Sequence[Mapping[str, Any]]) -> List[str]:
    """Per log file: how many lines exist, how many the run read, by level.

    Counting rather than quoting, because the point is to tell a reviewer
    whether there was something there to miss -- not to dump a thousand log
    lines into a terminal.
    """
    lines: List[str] = []
    collected = set()
    for record in records:
        locator = record.get("locator") or {}
        if "file" in locator and "line" in locator:
            collected.add((locator["file"], locator["line"]))
    logs_dir = os.path.join(folder, "logs")
    if not os.path.isdir(logs_dir):
        return ["(no logs/ in this run folder)"]
    for name in sorted(os.listdir(logs_dir)):
        if not name.endswith(".log"):
            continue
        relative = "logs/%s" % name
        totals: Dict[str, int] = {}
        read: Dict[str, int] = {}
        with open(os.path.join(logs_dir, name)) as handle:
            for number, raw in enumerate(handle, start=1):
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    level = str(json.loads(raw).get("level", "?"))
                except ValueError:
                    level = "(unparseable)"
                totals[level] = totals.get(level, 0) + 1
                if (relative, number) in collected:
                    read[level] = read.get(level, 0) + 1
        summary = ", ".join(
            "%s: %d of %d read" % (level, read.get(level, 0), totals[level])
            for level in sorted(totals)
        )
        lines.append("%-18s %s" % (relative, summary))
    return lines or ["(no log files)"]


_USAGE = "usage: python3 -m agent.gate {show|evidence|approve|release} <run_id>\n"


def main(argv: Optional[Sequence[str]] = None, *, now: Optional[datetime] = None) -> int:
    """Run one gate command and return its CONTRACT 3.5 exit code.

    Returns rather than exits so the tests can assert on the code without
    catching SystemExit; ``__main__`` below does the exiting.

    ``now`` is the same injected clock every other public function here takes,
    and it is threaded straight through.  It was missing until 2026-12-16, and
    its absence made ``main`` the one entry point pinned to the real wall
    clock: a test driving the CLI against a fixture with fixed timestamps
    passed on the day it was written and then started failing once more than
    thirty minutes of real time had gone by.  Nothing was wrong with the gate
    -- the approval really had expired -- but the suite's verdict had quietly
    become a function of the date it ran on, which CONTRACT 0.5 forbids.  A
    clock seam on three of four entry points is not a clock seam.

    ``None`` means the real clock, so the CLI behaves exactly as before.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2 or argv[0] not in ("show", "evidence", "approve", "release"):
        sys.stderr.write(_USAGE)
        return EXIT_NOT_READY
    command, run_id = argv
    try:
        result = {
            "show": show,
            "evidence": evidence,
            "approve": approve,
            "release": release,
        }[command](run_id, now=now)
    except GateRefused as refused:
        sys.stderr.write("refused: %s\n" % refused.reason)
        return refused.exit_code
    if command == "show":
        sys.stdout.write(json.dumps(result, indent=2) + "\n")
    elif command == "evidence":
        sys.stdout.write(result)
    elif command == "release":
        sys.stdout.write("released %s\n" % result["proposal_id"])
    return EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
