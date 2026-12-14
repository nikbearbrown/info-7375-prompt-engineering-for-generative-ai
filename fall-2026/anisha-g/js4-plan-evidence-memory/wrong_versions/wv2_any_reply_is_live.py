"""WRONG VERSION 2 (on purpose): any reply that is not a 404 counts as live (follows the HTML-redirect trap, review point 5)."""
def classify(pid, resp):
    if isinstance(resp, Exception): return "unknown", "error"
    return ("gone", "404") if resp.status == 404 else ("live", f"HTTP {resp.status}")
