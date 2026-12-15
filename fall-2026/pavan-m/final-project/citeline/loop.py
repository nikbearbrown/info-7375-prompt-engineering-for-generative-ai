"""The agent loop (CONTRACT.md section 4). STUB."""


def run_loop(incidents: list, model_fn, budget, results_dir, runs_per_incident: int = 3, max_retries: int = 1) -> dict:
    """incidents: [{"id", "log_text", "key"}]; model_fn(prompt) -> str.
    Returns {"stop_reason", "calls", "incidents": {id: [run, ...]}}."""
    raise NotImplementedError
