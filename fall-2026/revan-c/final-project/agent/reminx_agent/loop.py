"""The manual tool-use loop.

1. Send the system prompt, the tools and the conversation to Claude.
2. stop_reason "tool_use": run the tools, send all results back in one message, go to 1.
3. stop_reason "end_turn": the answer is ready.
The full assistant content goes back into the history unchanged (thinking blocks included).

With an on_event callback, each model pass is streamed, and the loop calls
on_event("text", {"text": ...}) once for the final answer after validation and on_event("tool", {"name": ..., "status": ...})
before and after each tool call. Tool events carry no arguments and no results.
The callback can be called from tool threads, so it must be thread-safe.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable

import anthropic

from . import alerts as alert_mod
from . import policy
from .grounding import unmatched
from .prompt import SYSTEM_PROMPT
from .chart import web_history
from .tools import TOOLS, ReminxClient, ToolError, run_tool

# USD per million tokens: base input, 5-minute cache write, cache read, output.
# Source: platform.claude.com/docs/en/about-claude/pricing (read 2026-12-17).
# Haiku 5.5 price is for prompts up to 100,000 tokens; our prompts are far below that.
PRICES: dict[str, tuple[float, float, float, float]] = {
    "claude-haiku-5-5": (0.10, 0.125, 0.01, 0.50),
    "claude-sonnet-5-5": (2.00, 2.50, 0.10, 10.00),
    "claude-opus-5-5": (4.00, 5.00, 0.20, 20.00),
}

# Models that take Anthropic's server-side refusal fallback. Haiku 5.5 has none.
FALLBACK_MODELS = {"claude-sonnet-5-5", "claude-opus-5-5"}
FALLBACK_BETA = "server-side-fallback-2026-07-01"

MAX_PASSES = 6
MAX_TOOL_CALLS = 8
MAX_PARALLEL = 4
MAX_TOKENS = 4000
MAX_SECONDS = 60
# Streaming only: the longest wait for the next stream event. The API sends events
# (with pings) every few seconds; a longer gap means a stalled stream. Without this,
# each new chunk starts the full read timeout again, so the 60 s limit would not hold.
STREAM_GAP_SECONDS = 20
# Grounding recovery (docs/final-project/controlled-failure.md): at most one repair pass, and only when
# a pass and this much time are left; otherwise the answer gets a visible warning.
REPAIR_MIN_SECONDS = 15
REPAIR_TEMPLATE = ("[Reminx check, not from the user] Your answer has numbers that are in no tool result: {nums}. "
                   "Write the full answer again. Use only numbers from the tool results; do not compute a "
                   "difference, a percent or a total. If the user asked for one, say that Reminx does not "
                   "give it and show the values it is based on.")
WARNING_TEMPLATE = ("\n\n[Check: these numbers are not in the Reminx data and may be wrong: {nums}. "
                    "Do not rely on them.]")


@dataclass
class Usage:
    input: int = 0
    output: int = 0
    cache_write: int = 0
    cache_read: int = 0

    def add(self, u: Any) -> None:
        self.input += u.input_tokens or 0
        self.output += u.output_tokens or 0
        self.cache_write += getattr(u, "cache_creation_input_tokens", 0) or 0
        self.cache_read += getattr(u, "cache_read_input_tokens", 0) or 0

    def cost_usd(self, model: str) -> float:
        p_in, p_cw, p_cr, p_out = PRICES[model]
        return (self.input * p_in + self.cache_write * p_cw + self.cache_read * p_cr + self.output * p_out) / 1e6


@dataclass
class ToolCall:
    name: str
    args: dict[str, Any]
    is_error: bool
    result: str
    chart: dict | None = None


@dataclass
class Grounding:
    """Result of the grounding check on the final answer."""
    first: list[str] = field(default_factory=list)  # numbers flagged in the first final answer
    repaired: bool = False                          # a repair pass ran
    final: list[str] = field(default_factory=list)  # numbers still flagged in the answer shown
    checked: bool = False

    @property
    def status(self) -> str:
        if not self.checked:
            return "not_checked"
        if self.final:
            return "warning"
        return "repaired" if self.repaired else "ok"


@dataclass
class Answer:
    text: str
    stop_reason: str
    passes: int = 0
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: Usage = field(default_factory=Usage)
    seconds: float = 0.0
    served_by: set[str] = field(default_factory=set)
    grounding: Grounding = field(default_factory=Grounding)


class Agent:
    def __init__(self, claude: anthropic.Anthropic, reminx: ReminxClient, model: str, effort: str = "medium",
                 clock: Callable[[], float] = time.monotonic,
                 on_event: Callable[[str, dict[str, Any]], None] | None = None,
                 alerts: alert_mod.AlertContext | None = None, ground_check: bool = True):
        if model not in PRICES:
            raise ValueError(f"unknown model {model}")
        self.claude = claude
        self.reminx = reminx
        self.model = model
        self.effort = effort
        self.messages: list[dict[str, Any]] = []
        self.clock = clock
        self.last_compare: dict[str, Any] | None = None  # input of the last good compare_routes call
        self.on_event = on_event
        self.ground_check = ground_check  # False only to show the behavior before the recovery
        # Price alerts (CLI only). The model gets only read tools, plus propose_price_alert when this is set.
        self.alerts = alerts
        self.proposals: list[alert_mod.Proposal] = []  # built by propose_price_alert; the CLI asks the person
        names = set(policy.model_tools(alerts_enabled=alerts is not None))
        self.tools = [t for t in TOOLS if t["name"] in names]
        self.system = SYSTEM_PROMPT
        self.web_charts = False
        if alerts is not None:
            self.tools.append(alert_mod.PROPOSE_TOOL)
            self.system = SYSTEM_PROMPT + alert_mod.ALERT_PROMPT

    def _create(self, timeout_s: float) -> Any:
        kwargs: dict[str, Any] = dict(
            model=self.model,
            max_tokens=MAX_TOKENS,
            system=self.system,
            tools=self.tools,
            messages=self.messages,
            cache_control={"type": "ephemeral"},
            thinking={"type": "adaptive"},
            output_config={"effort": self.effort},
            timeout=timeout_s,
        )
        api = self.claude.messages
        if self.model in FALLBACK_MODELS:
            api = self.claude.beta.messages
            kwargs.update(betas=[FALLBACK_BETA], fallbacks="default")
        if self.on_event is None:
            return api.create(**kwargs)
        kwargs["timeout"] = anthropic.Timeout(timeout_s, read=min(timeout_s, STREAM_GAP_SECONDS))
        with api.stream(**kwargs) as stream:
            for _ in stream.text_stream:
                pass  # Consume heartbeats and drafts without exposing unverified text.
            return stream.get_final_message()

    def _emit(self, kind: str, data: dict[str, Any]) -> None:
        if self.on_event is not None:
            self.on_event(kind, data)

    def _run_one(self, block: Any) -> tuple[ToolCall, dict[str, Any]]:
        chart = None
        self._emit("tool", {"name": block.name, "status": "start"})
        try:
            try:
                policy.check_model_call(block.name, alerts_enabled=self.alerts is not None)
            except policy.PolicyError as e:
                raise ToolError(str(e)) from None
            if block.name == "propose_price_alert":
                assert self.alerts is not None
                p = alert_mod.build_proposal(self.reminx, block.input, chat_id=self.alerts.chat_id,
                                             now=self.alerts.now())
                self.proposals.append(p)  # list.append is atomic; tool threads may call it
                # Keep the recipient, template and approval hash inside the local gate.
                public = {k: p.data[k] for k in ("corridor", "amount", "provider", "pay_out", "condition", "current")}
                data = {"proposal": public,
                        "status": "Waiting for the person: approve, refuse or defer. Nothing is saved or sent yet."}
            elif self.web_charts and block.name == "get_quote_history":
                chart = {}
                try:
                    data = web_history(self.reminx, block.input, chart)
                except (KeyError, TypeError, ArithmeticError) as exc:
                    raise ToolError("Unexpected history data.") from exc
            else:
                data = run_tool(self.reminx, block.name, block.input)
            result = json.dumps(data, separators=(",", ":"))
            is_error = False
            if block.name == "compare_routes":
                self.last_compare = dict(block.input)
        except ToolError as e:
            result, is_error = str(e), True
        self._emit("tool", {"name": block.name, "status": "error" if is_error else "done"})
        return ToolCall(block.name, block.input, is_error, result, chart), _result_block(block.id, result, is_error)

    def _ungrounded(self, text: str) -> list[str]:
        results, errors, user = _known_texts(self.messages)
        return unmatched(text, results, errors, user)

    def ask(self, question: str) -> Answer:
        start = self.clock()
        deadline = start + MAX_SECONDS
        # After a stop on a limit, the history ends with tool results (a user turn).
        # Add the new question to that turn, so that user and assistant turns stay in order.
        if self.messages and self.messages[-1]["role"] == "user":
            self.messages[-1]["content"].append({"type": "text", "text": question})
        else:
            self.messages.append({"role": "user", "content": [{"type": "text", "text": question}]})
        ans = Answer(text="", stop_reason="")
        while True:
            if ans.passes >= MAX_PASSES:
                ans.stop_reason = "limit_passes"
                break
            remaining = deadline - self.clock()
            if remaining <= 0:
                ans.stop_reason = "limit_time"
                break
            resp = self._create(timeout_s=remaining)
            ans.passes += 1
            ans.usage.add(resp.usage)
            ans.served_by.add(resp.model)
            self.messages.append({"role": "assistant", "content": resp.content})
            ans.stop_reason = resp.stop_reason
            ans.text = "\n".join(b.text for b in resp.content if b.type == "text").strip()

            if resp.stop_reason == "pause_turn":
                continue
            if resp.stop_reason in ("end_turn", "max_tokens") and self.ground_check and ans.text:
                nums = self._ungrounded(ans.text)
                g = ans.grounding
                if not g.checked:
                    g.checked, g.first = True, nums
                g.final = nums
                if nums and resp.stop_reason == "end_turn" and not g.repaired and ans.passes < MAX_PASSES \
                        and deadline - self.clock() >= REPAIR_MIN_SECONDS:
                    g.repaired = True
                    self._emit("tool", {"name": "grounding_check", "status": "error"})
                    self.messages.append({"role": "user", "content": [
                        {"type": "text", "text": REPAIR_TEMPLATE.format(nums=", ".join(nums))}]})
                    continue
                break
            if resp.stop_reason != "tool_use":
                break  # end_turn, max_tokens, refusal

            blocks = [b for b in resp.content if b.type == "tool_use"]
            if len(ans.tool_calls) + len(blocks) > MAX_TOOL_CALLS:
                ans.stop_reason = "limit_tool_calls"
                # Every tool_use needs a result; send errors so the history stays valid.
                self.messages.append({"role": "user", "content": [
                    _result_block(b.id, "Tool call limit reached for this question.", True) for b in blocks]})
                break
            run, extra = blocks[:MAX_PARALLEL], blocks[MAX_PARALLEL:]
            with ThreadPoolExecutor(max_workers=MAX_PARALLEL) as pool:
                done = list(pool.map(self._run_one, run))
            ans.tool_calls.extend(c for c, _ in done)
            results = [b for _, b in done]
            results += [_result_block(b.id, f"Not run: at most {MAX_PARALLEL} tool calls at the same time. "
                                            "Ask for it again in the next step if it is still needed.", True)
                        for b in extra]
            self.messages.append({"role": "user", "content": results})

        if ans.stop_reason in ("end_turn", "max_tokens") and ans.grounding.final:
            ans.text += WARNING_TEMPLATE.format(nums=", ".join(ans.grounding.final))
        if ans.stop_reason == "refusal":
            ans.text = "I cannot help with that question."
        elif ans.stop_reason == "max_tokens":
            ans.text += "\n\n[The answer was cut: output token limit.]"
        elif ans.stop_reason == "limit_time":
            ans.text = f"The question took more than {MAX_SECONDS} seconds. Please try again or ask a smaller question."
        elif ans.stop_reason.startswith("limit_"):
            ans.text = "The question needed too many steps. Please ask a smaller question."
        elif ans.stop_reason != "end_turn":
            ans.text = "The model stopped before completing the answer."
        if ans.text:
            self._emit("text", {"text": ans.text})
        ans.seconds = self.clock() - start
        return ans


def _known_texts(messages: list[dict[str, Any]]) -> tuple[list[str], list[str], list[str]]:
    """Tool results, tool error texts and user texts in the whole conversation (follow-ups may reuse
    numbers from earlier tool results). Repair requests from this loop are not user text."""
    results, errors, user = [], [], []
    for m in messages:
        if m["role"] != "user" or not isinstance(m["content"], list):
            continue
        for b in m["content"]:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_result":
                (errors if b.get("is_error") else results).append(str(b.get("content", "")))
            elif b.get("type") == "text" and not str(b.get("text", "")).startswith("[Reminx check"):
                user.append(b["text"])
    return results, errors, user


def _result_block(tool_use_id: str, content: str, is_error: bool) -> dict[str, Any]:
    block: dict[str, Any] = {"type": "tool_result", "tool_use_id": tool_use_id, "content": content}
    if is_error:
        block["is_error"] = True
    return block
