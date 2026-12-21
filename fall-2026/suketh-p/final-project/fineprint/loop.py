"""The loop for one posting (DESIGN.md 5.3 and 5.5; Phase 2 plan, Task 7; INTERFACE.md, read_posting).

Each turn:
  1. Observe: code builds the prompt (fineprint/prompt.py): the posting between its markers, the
     categories still unresolved, what code did with the last reply, and the budget left.
  2. Decide: one call of send(system, user), which returns Claude's reply as text.
  3. Act: the reply is parsed (fineprint/tools.parse_reply), and its actions are taken in order, at
     most budget["actions_per_call"] of them; the rest are refused (actions-per-call). Each action
     passes the menu's shape (tools.shape_problems), then the action policy (policy.check_action),
     then runs:
       record    the record check (checks.check_record); if it passes, the category is resolved
                 and the record keeps the check's flags; otherwise it is refused with the reasons
       abstain   the category is resolved; a sponsorship abstention "not stated" is stored with
                 rule 5's sentence, the words supplied by code
       lookup    lookup(url); "gone" (HTTP 404 or 403) ends the loop, escalated; any other
                 answer goes into the next prompt
       escalate  ends the loop, escalated
       finish    passes only when nothing is unresolved
     An action on a category already resolved is refused ("already resolved").
  4. Record: the turn's prompt hash, actions, checks, refusals, lookups and budget go to the trace.
  5. Stop? A call that failed (transport.TransportError: no reply came back, the claude command
     exited with an error, or its output was not a reply envelope, as when it reports a usage
     limit) -> call-failed, at once: it is not the model's answer, so it is not refused, and its
     words never reach a prompt (review fix 8, 2026-12-13). Every category resolved -> resolved;
     two replies in a row that could not be read (not the JSON) -> model-error; two turns in a row
     in which nothing was accepted -> refused; the calls used up -> budget-exhausted. Otherwise the
     next turn starts.

The loop never stops on a reply's own say-so, and nothing in a reply is an outcome: the decision
is decide.decide's, on what the loop ended with (rule 12). A ReplayError from send propagates: a
replay that cannot answer is never a model error.

Claude Code's calls where the plan is silent: a reply whose actions list is empty counts as a turn
in which nothing was accepted; a bad reply and a turn with nothing accepted each reset the other's
count; actions after an escalate or a "gone" lookup in the same reply are not run (the trace lists
them under not_run); a lookup that the run's network policy refuses is a refusal with the policy's
rule; and the result has one more key, "reason", a line on how the loop ended."""

import hashlib

from fineprint import decide as decide_module
from fineprint.checks import check_record
from fineprint.policy import LOOKUPS_PER_POSTING, check_action
from fineprint.prompt import system_prompt, user_prompt
from fineprint.tools import CATEGORIES, NOT_STATED, ReplyError, parse_reply, shape_problems
from fineprint.transport import TransportError, prompt_sha256
from jobwatch.errors import PolicyDenied
from jobwatch.evidence import CANNOT_TELL_SPONSORSHIP, plain
from jobwatch.normalize import contains_phrase, tokens
from jobwatch.screen import TITLE_TOPICS

DEFAULT_BUDGET = {"calls": 4, "actions_per_call": 20, "lookups": 1}
EXITS = ("resolved", "escalated", "budget-exhausted", "model-error", "refused", "call-failed")
BAD_REPLIES_IN_A_ROW = 2
REFUSED_TURNS_IN_A_ROW = 2
GONE = "gone"
_REASON_CHARS = 300
# Claude Code's reading of "data roles" in answer 2a, beside jobwatch.screen's title topics (review fix 7).
DATA_TITLE_TOPICS = ("data scientist", "data science", "data analyst", "data analytics", "analytics")


def ml_or_data_role(title):
    """True when the title names one of jobwatch.screen's title topics (TITLE_TOPICS, carried
    unchanged) or of DATA_TITLE_TOPICS, as whole words: the scope of the student's answer 2a, "For
    ML and data roles"."""
    title_tokens = tokens(title if isinstance(title, str) else "")
    return any(contains_phrase(title_tokens, topic) for topic in TITLE_TOPICS + DATA_TITLE_TOPICS)


def text_sha256(posting):
    """The SHA-256 of a posting's description as plain text (jobwatch.evidence.plain)."""
    description = posting.get("description") if isinstance(posting, dict) else None
    return hashlib.sha256(plain(description if isinstance(description, str) else "").encode("utf-8")).hexdigest()


def _budget(budget):
    merged = {**DEFAULT_BUDGET, **(budget or {})}
    for key in DEFAULT_BUDGET:
        if type(merged[key]) is not int or merged[key] < 0:
            raise ValueError(f"budget {key} must be a whole number from 0, not {merged[key]!r}")
    if merged["calls"] < 1 or merged["actions_per_call"] < 1:
        raise ValueError("a budget allows at least one call and one action per call")
    return merged


def _short(text):
    text = " ".join(str(text).split())
    return text if len(text) <= _REASON_CHARS else text[:_REASON_CHARS - 3] + "..."


class _Posting:
    """One posting's loop: what is resolved, what was refused, and the trace."""

    def __init__(self, posting, approval, budget, lookup):
        self.posting, self.approval, self.budget, self.lookup = posting, approval, budget, lookup
        self.resolved, self.refusals, self.trace = {}, [], []
        self.lookups_used = 0
        self.ended = None                     # (exit, reason) once an action ends the loop
        self.captured_sha256 = text_sha256(posting)

    @property
    def unresolved(self):
        return [category for category in CATEGORIES if category not in self.resolved]

    def lookups_left(self):
        if self.lookup is None or not isinstance(self.approval, dict):
            return 0
        run_left = self.approval.get("lookups")
        if type(run_left) is not int:
            return 0
        return max(0, min(self.budget["lookups"], run_left, LOOKUPS_PER_POSTING) - self.lookups_used)

    def state(self):
        return {"posting": self.posting, "resolved": self.resolved, "unresolved": self.unresolved,
                "lookups_used": self.lookups_used}

    # One turn ----------------------------------------------------------------------------------

    def turn(self, number, actions):
        event = {"checks": [], "refusals": [], "lookups": [], "resolved": [], "not_run": []}
        accepted = 0
        for index, action in enumerate(actions, start=1):
            if self.ended:
                event["not_run"].append(index)
                continue
            refusal = self._act(number, index, action, event)
            if refusal is None:
                accepted += 1
            else:
                event["refusals"].append(refusal)
        return event, accepted

    def _refusal(self, turn, index, action, rule, reasons):
        kind = action.get("kind") if isinstance(action, dict) else None
        category = action.get("category") if isinstance(action, dict) else None
        return {"turn": turn, "action": index, "kind": kind if isinstance(kind, str) else None,
                "category": category if isinstance(category, str) else None, "rule": rule,
                "reasons": [str(reason) for reason in reasons]}

    def _act(self, turn, index, action, event):
        """Take one action. Returns None when it was accepted, otherwise its refusal."""
        limit = self.budget["actions_per_call"]
        if index > limit:
            return self._refusal(turn, index, action, "actions-per-call",
                                 [f"only {limit} actions are read from one reply; this one was not"])
        problems = shape_problems(action)
        if problems:
            return self._refusal(turn, index, action, "malformed", problems)
        try:
            check_action(action, self.state(), self.approval)
        except PolicyDenied as denied:
            return self._refusal(turn, index, action, denied.rule, [denied.detail])
        kind = action["kind"]
        if kind in ("record", "abstain"):
            category = action["category"]
            if category in self.resolved:
                return self._refusal(turn, index, action, "already resolved",
                                     [f"{category} already has a record or an abstention"])
            if kind == "record":
                check = check_record(action, self.posting)
                event["checks"].append({"action": index, "category": category, "ok": check["ok"],
                                        "reasons": list(check["reasons"]), "flags": list(check["flags"])})
                if not check["ok"]:
                    return self._refusal(turn, index, action, "record-check", check["reasons"])
                self.resolved[category] = {**action, "flags": list(check["flags"])}
            else:
                stored = dict(action)
                if category == "sponsorship" and action["reason"] == NOT_STATED:
                    stored["reason"] = CANNOT_TELL_SPONSORSHIP           # rule 5: code supplies the words
                self.resolved[category] = stored
            event["resolved"].append(category)
            return None
        if kind == "lookup":
            return self._lookup(turn, index, action, event)
        if kind == "escalate":
            self.ended = ("escalated", f"escalated by the reader: \"{_short(action['reason'])}\"")
            return None
        self.ended = ("resolved", "every category resolved, and finish was accepted")      # finish
        return None

    def _lookup(self, turn, index, action, event):
        if self.lookups_used >= self.budget["lookups"]:
            return self._refusal(turn, index, action, "lookup-limit",
                                 [f"this posting's budget allows {self.budget['lookups']} lookup(s)"])
        if self.lookup is None:
            return self._refusal(turn, index, action, "lookup-unavailable",
                                 ["no lookup can be made in this run"])
        url = action["url"]
        try:
            answer = self.lookup(url)
        except PolicyDenied as denied:
            return self._refusal(turn, index, action, denied.rule, [denied.detail])
        self.lookups_used += 1
        result = dict(answer)
        sha = result.get("text_sha256")
        result["text_changed"] = None if sha is None else sha != self.captured_sha256
        event["lookups"].append({"action": index, "url": url, "result": result})
        if result.get("state") == GONE:
            self.ended = ("escalated", f"posting gone at its own address (HTTP {result.get('http')})")
        return None


def read_posting(posting, background, send, *, approval=None, budget=None, lookup=None, field_rules=None):
    """One posting's loop. Returns {"exit", "decision", "resolved", "unresolved", "refusals", "turns",
    "trace", "reason"}. send(system, user) -> reply text; lookup(url) -> {"http", "state",
    "text_sha256", "checked_at"}; approval is None or {"run_id", "lookups"}, the lookups the run has
    left; budget is None (DEFAULT_BUDGET) or a dict with calls, actions_per_call and lookups."""
    budget = _budget(budget)
    loop = _Posting(posting, approval, budget, lookup)
    system = system_prompt()
    feedback = None
    bad_in_a_row = refused_in_a_row = turns = 0
    exit_ = reason = failed = None
    last_error = ""
    while exit_ is None:
        turns += 1
        budget_left = {"calls": budget["calls"] - turns, "actions_per_call": budget["actions_per_call"],
                       "lookups": loop.lookups_left()}
        user = user_prompt(posting, unresolved=loop.unresolved, feedback=feedback, budget_left=budget_left)
        event = {"turn": turns, "prompt_sha256": prompt_sha256(system, user)}
        try:
            actions = parse_reply(send(system, user))         # a ReplayError propagates
        except TransportError as error:                       # not the model's answer: the loop ends
            event.update(reply="none: the call failed", call_failed=_short(error), actions=[], checks=[],
                         refusals=[], lookups=[], resolved=[], not_run=[])
            failed = f"turn {turns}: the call to Claude failed: {_short(error)}"
        except ReplyError as error:
            refusal = {"turn": turns, "action": None, "kind": None, "category": None, "rule": "reply",
                       "reasons": [_short(error)]}
            loop.refusals.append(refusal)
            event.update(reply=f"could not be read: {_short(error)}", actions=[], checks=[], refusals=[refusal],
                         lookups=[], resolved=[], not_run=[])
            if getattr(error, "detail", None):
                event["reply_detail"] = _short(error.detail)         # the parser's words: the trace only
            bad_in_a_row, refused_in_a_row = bad_in_a_row + 1, 0
            feedback = [refusal]
            last_error = _short(error)
        else:
            outcome, accepted = loop.turn(turns, actions)
            loop.refusals.extend(outcome["refusals"])
            event.update(reply="read", actions=actions, **outcome)
            bad_in_a_row = 0
            refused_in_a_row = 0 if accepted else refused_in_a_row + 1
            feedback = outcome["refusals"] + [{"turn": turns, "action": item["action"], "kind": "lookup",
                                               "category": None, "rule": None, "url": item["url"],
                                               "result": item["result"]} for item in outcome["lookups"]]
            feedback.sort(key=lambda item: item["action"])
        event["budget_left"] = {"calls": budget["calls"] - turns, "lookups": loop.lookups_left()}
        loop.trace.append(event)

        if failed is not None:
            exit_, reason = "call-failed", failed
        elif loop.ended:
            exit_, reason = loop.ended
        elif not loop.unresolved:
            exit_, reason = "resolved", "every category resolved"
        elif bad_in_a_row >= BAD_REPLIES_IN_A_ROW:
            exit_, reason = "model-error", f"{bad_in_a_row} replies in a row could not be read; the last: {last_error}"
        elif refused_in_a_row >= REFUSED_TURNS_IN_A_ROW:
            exit_, reason = "refused", f"nothing was accepted in {refused_in_a_row} turns in a row"
        elif turns >= budget["calls"]:
            exit_ = "budget-exhausted"
            reason = (f"the posting's {budget['calls']} model calls were used up with "
                      f"{', '.join(loop.unresolved)} unresolved")

    unresolved = loop.unresolved if exit_ != "resolved" else []
    decision = decide_module.decide(loop.resolved, background, unresolved=unresolved, ended_by=exit_,
                                    field_rules=field_rules,
                                    ml_or_data_role=ml_or_data_role(posting.get("title") if isinstance(posting, dict)
                                                                    else None))
    return {"exit": exit_, "decision": decision, "resolved": loop.resolved, "unresolved": unresolved,
            "refusals": loop.refusals, "turns": turns, "trace": loop.trace, "reason": reason}
