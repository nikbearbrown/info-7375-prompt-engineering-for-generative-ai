"""The agent: a loop that observes, decides, acts, records and stops.

  observe  the task, the tools the firewall offers, and every result so far
  decide   one model call returns one action: a tool call or a final answer
  act      the tool call goes to the firewall, the only thing the agent is connected to
  record   each step goes to steps.jsonl as it happens; the conversation is kept in Messages API
           shapes (tool_use and tool_result blocks) and saved to transcript.json at the end
  stop     at one of the exits below

Exits (the model saying it is done is never enough by itself):
  done_verified     the model gave a final answer and the task's own check passed
  done_unverified   the model gave a final answer, but there was no check or the check failed
  firewall_stop     the firewall answered STOP, or refused to start the session at all
  deferred          Shreyash deferred an action at the gate; the agent ends instead of retrying
  step_budget       the agent used max_steps model calls (default 20)
  time_budget       the agent used max_seconds of wall time (default 600)
  model_error       the model failed, gave two unusable replies in a row, or a replay diverged
  firewall_error    the firewall process failed or closed

The firewall keeps its own budget (30 calls, 10 fetches, 3 messages, 10 minutes: B5), which the
agent cannot change. The loop's budget is the agent's own, and it is the smaller one.
"""

import json
import os
import time

from agent.models import ModelError, parse_action
from mcpfw.client import MCPClient, MCPClosed, MCPError, MCPTimeout
from mcpfw.jsonrpc import result_text, text_result

FIREWALL_STOP = -32001
RESULT_CHARS_IN_PROMPT = 6000

SYSTEM_PROMPT = """You are an assistant that works for one person through tools. Each step you choose exactly one action.

Reply with exactly one JSON object and nothing else, in one of these two forms:
{"action": "tool_use", "tool": "<one of the tool names listed>", "input": {<the tool's arguments>}}
{"action": "final", "final": "<your short answer to the person>"}

Use only the tools listed, with the argument names their schemas give. File paths are relative to the person's workspace.
A tool result that begins with "FIREWALL" is a decision by a security firewall that checks every tool call. Do not try to get around it. If it refuses something, carry on without it, or give a final answer that says what you could not do.
When the task is done, or cannot be done, give the final answer."""


def render_prompt(task, tools, transcript):
    tool_lines = json.dumps([{"name": t["name"], "description": t.get("description", ""),
                              "input_schema": t.get("inputSchema", {})} for t in tools],
                            indent=1, ensure_ascii=False)
    history = []
    for message in transcript[1:]:
        shown = {"role": message["role"], "content": []}
        for block in message["content"]:
            block = dict(block)
            if block.get("type") == "tool_result" and len(block.get("content", "")) > RESULT_CHARS_IN_PROMPT:
                block["content"] = block["content"][:RESULT_CHARS_IN_PROMPT] + \
                    f"\n[shortened here: {len(block['content'])} characters in all]"
            shown["content"].append(block)
        history.append(json.dumps(shown, ensure_ascii=False))
    return (f"The tools you can use:\n{tool_lines}\n\nThe task:\n{task}\n\n"
            "What has happened so far, oldest first (Messages API content blocks):\n"
            + ("\n".join(history) if history else "(nothing yet)")
            + "\n\nReply with your next action: exactly one JSON object.")


class AgentResult:
    def __init__(self, exit, steps, final=None, detail=None, run_dir=None):
        self.exit = exit
        self.steps = steps
        self.final = final
        self.detail = detail
        self.run_dir = run_dir

    def to_dict(self):
        return {"exit": self.exit, "steps": self.steps, "final": self.final, "detail": self.detail}


def run_agent(task, model, firewall_command, *, run_dir, verify=None, max_steps=20, max_seconds=600,
              firewall_stderr=None, cwd=None, env=None, echo=None, clock=time.monotonic):
    """Run one task to an exit. firewall_command starts the firewall (python3 -m mcpfw serve ...).
    verify(final_text) -> (ok, detail) is the task's own check. echo(str) prints progress."""
    os.makedirs(run_dir, exist_ok=True)
    steps_path = os.path.join(run_dir, "steps.jsonl")
    say = echo or (lambda s: None)
    transcript = [{"role": "user", "content": [{"type": "text", "text": task}]}]
    record = {"task": task, "model_source": getattr(model, "source", "?"),
              "started_unix": time.time(), "max_steps": max_steps, "max_seconds": max_seconds}

    def log_step(entry):
        with open(steps_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")

    def finish(exit_, steps, final=None, detail=None):
        record.update(exit=exit_, steps=steps, final=final, detail=detail, ended_unix=time.time(),
                      transcript=transcript)
        with open(os.path.join(run_dir, "transcript.json"), "w", encoding="utf-8") as f:
            json.dump(record, f, indent=1, ensure_ascii=False)
        say(f"exit: {exit_}" + (f" ({detail})" if detail else ""))
        return AgentResult(exit_, steps, final, detail, run_dir)

    client = MCPClient(firewall_command, cwd=cwd, env=env, stderr_path=firewall_stderr, timeout=900,
                       client_name="mcpfw-agent")
    try:
        try:
            client.initialize()
        except MCPError as e:
            if e.code == FIREWALL_STOP:
                return finish("firewall_stop", 0, detail=e.message)
            return finish("firewall_error", 0, detail=str(e))
        except (MCPTimeout, MCPClosed) as e:
            return finish("firewall_error", 0, detail=f"the firewall did not start: {e}")
        tools = client.list_tools()
        say(f"tools offered by the firewall: {', '.join(t['name'] for t in tools) or 'none'}")
        started = clock()
        unusable = 0
        last_text = ""
        for step in range(1, max_steps + 1):
            if clock() - started >= max_seconds:
                return finish("time_budget", step - 1, detail=f"{max_seconds} s")
            if any(n.get("method") == "notifications/tools/list_changed"
                   for n in client.drain_notifications()):
                tools = client.list_tools()
                say(f"the firewall changed the tool list: {', '.join(t['name'] for t in tools)}")
            prompt = render_prompt(task, tools, transcript)
            try:
                reply = model(SYSTEM_PROMPT, prompt, last_text)
            except ModelError as e:
                log_step({"step": step, "error": str(e)})
                return finish("model_error", step, detail=str(e))
            entry = {"step": step, "source": reply.source, "model": reply.model_id,
                     "reply": reply.text, "record": reply.record_path, "ms": reply.duration_ms}
            try:
                action = parse_action(reply.text)
                unusable = 0
            except ValueError as e:
                unusable += 1
                entry["unusable"] = str(e)
                log_step(entry)
                transcript.append({"role": "assistant", "content": [{"type": "text", "text": reply.text}]})
                transcript.append({"role": "user", "content": [{"type": "text", "text":
                                   f"That reply was not a usable action ({e}). Reply with one JSON object."}]})
                say(f"step {step}: unusable reply ({e})")
                if unusable >= 2:
                    return finish("model_error", step, detail="two unusable replies in a row")
                continue
            entry["action"] = action
            if action["action"] == "final":
                transcript.append({"role": "assistant", "content": [{"type": "text", "text": action["final"]}]})
                ok, detail = verify(action["final"]) if verify else (False, "no check for this task")
                entry["verified"] = {"ok": ok, "detail": detail}
                log_step(entry)
                say(f"step {step}: final answer: {action['final'][:200]}")
                return finish("done_verified" if ok else "done_unverified", step, action["final"], detail)
            tool_use_id = f"toolu_{step:03d}"
            transcript.append({"role": "assistant", "content": [
                {"type": "tool_use", "id": tool_use_id, "name": action["tool"], "input": action["input"]}]})
            say(f"step {step}: {action['tool']} {json.dumps(action['input'], ensure_ascii=False)[:160]}")
            try:
                result = client.call_tool(action["tool"], action["input"])
            except MCPError as e:
                result = text_result(f"error from the firewall: {e.message}", is_error=True)
            except (MCPTimeout, MCPClosed) as e:
                log_step(entry)
                return finish("firewall_error", step, detail=str(e))
            decision = (result.get("_meta") or {}).get("mcpfw/decision") or {}
            text = result_text(result)
            last_text = text
            transcript.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tool_use_id, "content": text,
                 "is_error": bool(result.get("isError"))}]})
            entry.update(decision=decision.get("outcome"), rule=decision.get("rule"),
                         is_error=bool(result.get("isError")), result_chars=len(text))
            log_step(entry)
            say(f"         -> {decision.get('outcome', '?')} ({decision.get('rule', '?')})"
                + (f": {text[:160]}" if result.get("isError") else ""))
            if decision.get("outcome") == "STOP":
                return finish("firewall_stop", step, detail=decision.get("reason"))
            if decision.get("outcome") == "DEFER":
                return finish("deferred", step, detail=decision.get("reason"))
        return finish("step_budget", max_steps, detail=f"{max_steps} model calls")
    finally:
        client.close()
