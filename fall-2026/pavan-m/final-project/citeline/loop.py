"""The agent loop (CONTRACT.md section 4): observe, decide, act, record, stop."""
import json
import time
from pathlib import Path
from .contract import parse_answer, ContractError
from .checker import check
from .gate import review_reasons
from .policy import safe_write
from .prompt import build_prompt, PROMPT_VERSION, prompt_sha256


def run_loop(incidents: list, model_fn, budget, results_dir, runs_per_incident: int = 3, max_retries: int = 1) -> dict:
    """incidents: [{"id", "log_text", "key"}]; model_fn(prompt) -> str.
    Returns {"stop_reason", "calls", "incidents": {id: [run, ...]}, "review": {id: [reasons]}}."""
    results_dir = Path(results_dir)
    trace = results_dir / "trace.jsonl"
    out = {"stop_reason": "completed", "calls": 0, "prompt_version": PROMPT_VERSION,
           "prompt_sha256": prompt_sha256(), "incidents": {}, "review": {}}

    def finish():
        safe_write(results_dir / "summary.json", json.dumps(out, indent=2) + "\n", results_dir)
        return out

    for inc in incidents:                                         # observe
        log_text, key = inc["log_text"], inc.get("key")
        n_lines = len(log_text.splitlines())
        prompt = build_prompt(log_text)
        runs = out["incidents"][inc["id"]] = []
        for r in range(1, runs_per_incident + 1):
            retries, answer, error = 0, None, None
            while True:
                stop = budget.exhausted()                         # stop: checked before every call
                if stop:
                    out["stop_reason"] = stop
                    if runs:
                        out["review"][inc["id"]] = review_reasons(runs)
                    return finish()
                raw = model_fn(prompt)                            # decide (the model)
                budget.spend()
                out["calls"] += 1
                safe_write(trace, json.dumps({"incident": inc["id"], "run": r, "attempt": retries + 1,
                                              "t": round(time.time(), 3), "raw": raw}) + "\n",
                           results_dir, append=True)              # record
                try:
                    answer = parse_answer(raw)
                    error = None
                    break
                except ContractError as e:
                    error = str(e)
                    if retries < max_retries:
                        retries += 1
                        continue
                    break
            runs.append({"run": r, "answer": answer, "contract_broken": answer is None, "retries": retries,
                         "error": error,
                         "check": check(answer, n_lines, key) if (answer and key) else None})   # act: check
        out["review"][inc["id"]] = review_reasons(runs)
    return finish()
