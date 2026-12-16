"""CONTROLLED FAILURE (CONTRACT §7), SEEDED. Not Claude output: a scripted model gives every dev question its gold SQL
except D10, where it gives the FAN-OUT query (Invoice.Total summed once per Rock invoice line).

    python3 tools/stage_failure.py <run_id>                 # the failure
    python3 tools/stage_failure.py <run_id> --then-correct  # recovery re-run: fan-out first, the correct query if retried
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gtsql import harness, model  # noqa: E402

FAN_OUT = ("SELECT i.BillingCountry, ROUND(SUM(i.Total), 2) AS revenue\nFROM Invoice i\n"
           "JOIN InvoiceLine il ON il.InvoiceId = i.InvoiceId\nJOIN Track t ON t.TrackId = il.TrackId\n"
           "JOIN Genre g ON g.GenreId = t.GenreId\nWHERE g.Name = 'Rock'\nGROUP BY i.BillingCountry\n"
           "ORDER BY revenue DESC\nLIMIT 5")


class Seeded(model.ScriptedModel):
    name = "SEEDED scripted model (not Claude): fan-out on D10"

    def __init__(self, dev, then_correct):
        super().__init__([])
        self.by_q = {q["question"]: q for q in dev}
        self.then_correct = then_correct

    def __call__(self, prompt):
        self.prompts.append(prompt); self.calls += 1
        q = next(v for k, v in self.by_q.items() if f"Question: {k}\n" in prompt)
        if q["id"] == "D10":
            retry = "earlier attempts at THIS question failed" in prompt
            sql = q["gold_sql"] if (retry and self.then_correct) else FAN_OUT
        else:
            sql = q["gold_sql"]
        return f"```sql\n{sql}\n```"


def main():
    run_id = sys.argv[1]
    dev = json.loads((ROOT / "eval" / "dev.json").read_text())["dev"]
    path = harness.run("dev", Seeded(dev, "--then-correct" in sys.argv), 3, run_id)
    card = json.loads(path.read_text())
    d10 = next(q for q in card["questions"] if q["id"] == "D10")
    print(json.dumps({k: d10[k] for k in ("stop", "attempts", "grade", "cause", "reason", "rows", "gold_rows",
                                          "recompute_agrees_with_agent", "own_check_history")}, indent=1))


if __name__ == "__main__":
    main()
