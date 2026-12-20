"""check_sponsor: the November co-op sponsor matcher (sponsor/coop_sponsor_check.py, copied unchanged) wrapped as a
read-only tool for the agent. Built 2026-12-19 to the plan (packet/plan.md, 3f3b68b5) and gates (packet/gates.md).

The matcher's matching logic is NOT changed here. This wrapper only:
  - checks the permission policy before it opens a file (policy.require)
  - turns the matcher's four statuses into the plan's three result words
        matched                -> record found     (one legal entity + its CSV line)
        ambiguous              -> needs a person   (candidates listed, no entity named)
        not-in-dataset         -> unknown          ("not evidence it does not sponsor")
        no-sponsorship-record  -> unknown          (row exists, approvals blank/zero; its line kept)
  - looks each distinct employer up once per run, at most LOOKUP_BUDGET of them
  - validates every result before it can reach a proposal (plan point 6)
  - RELATED-RECORD CHECK (recovery, 2026-12-19, Arundhati's rule in packet/pre-mortem.md §4, written after the D1
    FAIL in commit 31db7cab): an exact single match is sent to a person when another row starts with the same first
    word. The dataset has only names, so that is the one sign of a related or competing record the code can see.
    This check does not depend on `safeguard`.

safeguard=False exists for ONE purpose: the pre-mortem's test-only fallback (packet/pre-mortem.md). It makes an
ambiguous result come back as a wrong "record found" (top row by approvals) so the independent reference sheet can
be shown to catch it. run.py has no way to set it.
"""
import importlib.util
from pathlib import Path

from . import policy

LOOKUP_BUDGET = 25
MAX_SHOWN = 10  # related rows listed for the person; the count is always given
RESULTS = ("record found", "unknown", "needs a person")
NOT_CHECKED = "not checked (budget)"

_spec = importlib.util.spec_from_file_location("coop_sponsor_check", policy.HERE / "sponsor" / "coop_sponsor_check.py")
matcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(matcher)


class NoEmployer(Exception):
    pass


class SponsorResultError(Exception):
    pass


def validate(r):
    """Plan point 6: a result that is not one of the three words, a 'record found' without one entity and a CSV
    line, or a 'needs a person' that names an entity, does not pass."""
    res = r.get("result")
    if res == NOT_CHECKED:
        if r.get("legal_entity") is not None:
            raise SponsorResultError("'not checked (budget)' may not name an entity")
        return r
    if res not in RESULTS:
        raise SponsorResultError(f"unexpected sponsor result {res!r}")
    if res == "record found" and (not r.get("legal_entity") or not isinstance(r.get("csv_line"), int)):
        raise SponsorResultError("'record found' must name one legal entity and its CSV line")
    if res == "needs a person" and r.get("legal_entity") is not None:
        raise SponsorResultError("'needs a person' may not name a legal entity: a person picks it")
    return r


class SponsorTool:
    def __init__(self, csv_path=policy.SPONSOR_CSV, alias_path=policy.ALIASES, safeguard=True, enforce=True,
                 budget=LOOKUP_BUDGET):
        csv_path = Path(csv_path)
        if enforce:
            policy.require("check_sponsor", "read", csv_path)
            if alias_path:
                policy.require("check_sponsor", "read", Path(alias_path))
        self.csv_path, self.safeguard, self.budget = csv_path, safeguard, budget
        self.idx = matcher.load_sponsor_index(str(csv_path))
        self.aliases = matcher.load_aliases(str(alias_path) if alias_path else None)
        self.lookups = 0
        self.by_first = {}
        for rows in self.idx.values():
            for row in rows:
                w = matcher.norm_name(row["company_name"]).split()
                if w:
                    self.by_first.setdefault(w[0], []).append(row)

    def related(self, row):
        """Other rows whose name starts with the same first word as `row` (the recovery rule)."""
        w = matcher.norm_name(row["company_name"]).split()
        return [r for r in self.by_first.get(w[0], []) if r["_line"] != row["_line"]] if w else []

    def check(self, name):
        if not name or not name.strip():
            raise NoEmployer("no employer name: not looked up")
        ev = matcher.resolve_company({"company": name.strip()}, self.idx, rules=_RULES, aliases=self.aliases)
        st = ev["status"]
        out = {"employer": name.strip(), "matcher_status": st, "legal_entity": None, "csv_line": None,
               "candidates": [], "note": ev.get("note", ""), "safeguard_off": not self.safeguard,
               "dataset": self.csv_path.name}
        if st == "matched":
            row = ev["rows"][0]
            others = self.related({"company_name": row["csv_name"], "_line": row["csv_line"]})
            if others:
                first = matcher.norm_name(row["csv_name"]).split()[0]
                out["candidates"] = [{"company_name": row["csv_name"], "csv_line": row["csv_line"],
                                      "found_by": "exact name"}] + \
                    [{"company_name": r["company_name"], "csv_line": r["_line"],
                      "found_by": f"same first word {first} (related-record check)"} for r in others[:MAX_SHOWN]]
                out.update(result="needs a person", related_records=len(others),
                           note=(f"one exact row, but {len(others)} other row(s) start with {first}: a related or "
                                 "competing record may make the match misleading (recovery rule, pre-mortem §4)"
                                 + (f"; first {MAX_SHOWN} shown" if len(others) > MAX_SHOWN else "")))
            else:
                out.update(result="record found", legal_entity=row["csv_name"], csv_line=row["csv_line"],
                           note=f"one exact row; Total Approvals {ev['total_approvals']['value']:g}")
        elif st == "ambiguous":
            out["candidates"] = [{"company_name": r["company_name"], "csv_line": r["csv_line"],
                                  "found_by": r["found_by"]} for r in ev["rows"]]
            if self.safeguard:
                out["result"] = "needs a person"
            else:  # test-only: the wrong automatic match the pre-mortem predicts
                top = ev["rows"][0]
                out.update(result="record found", legal_entity=top["company_name"], csv_line=top["csv_line"],
                           note="SAFEGUARD OFF (test only): top candidate taken without a person")
        elif st == "no-sponsorship-record":
            out.update(result="unknown", csv_line=ev["rows"][0]["csv_line"])
        else:  # not-in-dataset
            out["result"] = "unknown"
        return validate(out)

    def check_all(self, names):
        """Each distinct employer (case and spacing ignored) once; past the budget -> 'not checked (budget)'."""
        res, seen = {}, {}
        for n in names:
            key = " ".join((n or "").split()).lower()
            if not key:
                continue
            if key in seen:
                continue
            seen[key] = n
            if self.lookups >= self.budget:
                res[n] = {"employer": n, "result": NOT_CHECKED, "legal_entity": None, "csv_line": None,
                          "candidates": [], "note": f"over the {self.budget}-employer budget: no assumed result",
                          "safeguard_off": not self.safeguard}
                continue
            self.lookups += 1
            res[n] = self.check(n)
        return res


# resolve_company needs tier rules only to label a 'matched' row Proven/Likely/Possible. The agent does not use the
# tier; these values only let the matcher run. They are not a probability claim.
_RULES = {"proven_min_approvals": 10, "p_proven": None, "p_likely": None, "p_sponsors_not_software": None}
