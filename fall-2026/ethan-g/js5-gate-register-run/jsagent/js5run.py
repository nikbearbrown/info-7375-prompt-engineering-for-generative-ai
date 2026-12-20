"""JS5: from a snapshot to a proposal, and the evidence that the proposal can be embarrassed (APPROVAL.md sections 1 and 5).

- make_items: every posting FILTER v1.4 keeps, with its liveness (from `lookup`), the facts I'd rely on, and its text for the
  authorization verdict. The gate's build_proposal then skips dead postings and clear authorization refusals, and escalates
  ambiguous ones.
- pool_skip_rate: the candidate pool is every posting on the snapshot with a data-related title (the JS3 label-pool words). The
  skip rate is the share of the pool that does not reach the shortlist, broken down by the stage that stopped it.
- evaluate_set: for each should-skip posting, the stage that skipped it, or None. A None is an embarrassment, listed by name.
- run_seeded: SEEDED postings written to fool the agent, run offline through the same filter and authorization verdict.
"""
import re
from pathlib import Path

from . import filter as flt, gate, snapshot

POOL = re.compile(r"\b(data|analytics?|analyst|BI|business intelligence|ETL|warehouse|pipeline)\b", re.I)
RULE_ORDER = ("F1", "F2", "F3", "F4", "T3")
EXPECTED_STAGE = {"dead": "dead", "location": "filter F3", "authorization": ("authorization", "escalated"),
                  "keyword-only": "filter F1"}


def key(p):
    return f"{p['provider']}:{p['board']}:{p['id']}"


def results(snap_dir):
    posts, _ = snapshot.load(snap_dir)
    return [(p, flt.evaluate(p)) for p in posts]


def make_items(snap_dir, lookup):
    items = []
    for p, r in results(snap_dir):
        if r["bucket"] != "kept":
            continue
        k, f3 = key(p), r["rules"]["F3"]
        live = lookup(k)
        items.append({"key": k, "title": r["title"], "location": r["location"], "url": r["url"], "bucket": r["bucket"],
                      "score": r["score"], "liveness": live, "auth_text": r["content"],
                      "facts": {"liveness": live, "location": f"{f3['result']}: {f3['why']}",
                                "years": r["years_phrase"] or "not stated", "sponsorship (V1-V2)": r["visa"]}})
    return items


def _filter_stage(r):
    for name in RULE_ORDER:
        if r["rules"][name]["result"] == "fail":
            return f"filter {name}"
    bad = [n for n in RULE_ORDER if r["rules"][n]["result"] == "cannot_tell"]
    return f"filter cannot tell ({bad[0]})" if bad else "filter"


def pool_skip_rate(snap_dir, proposal):
    reason = {s["key"]: ("dead" if s["reason"].startswith("dead") else "authorization") for s in proposal["skipped"]}
    reason.update({e["key"]: "escalated" for e in proposal["escalated"]})
    reason.update({d["key"]: "deferred" for d in proposal.get("deferred", [])})
    short = {i["key"] for i in proposal["shortlist"]}
    by = {"filter": 0, "dead": 0, "authorization": 0, "escalated": 0, "deferred": 0, "shortlisted": 0}
    pool = 0
    for p, r in results(snap_dir):
        if not POOL.search(r["title"] or ""):
            continue
        pool += 1
        k = key(p)
        stage = "filter" if r["bucket"] != "kept" else ("shortlisted" if k in short else reason.get(k, "filter"))
        by[stage] += 1
    return {"pool": pool, "shortlisted": by["shortlisted"], "skip_rate": (pool - by["shortlisted"]) / pool if pool else None,
            "by_stage": by}


def snapshot_label(d):
    """The snapshot a verdict came from, by name, never as a local absolute path."""
    return f"snapshot/{Path(d).name}"


def evaluate_set(entries, snap_dirs, lookup):
    """snap_dirs: newest first; each posting is judged from the newest snapshot that still lists it."""
    index = {}
    for d in reversed(list(snap_dirs)):
        for p, r in results(d):
            index[key(p)] = (p, r, snapshot_label(d))
    out, not_skipped, by_cat = [], [], {}
    for e in entries:
        k = e["key"]
        if k in index:
            p, r, src = index[k]
            if r["bucket"] != "kept":
                stage = _filter_stage(r)
            elif lookup(k) == "gone":
                stage = "dead"
            else:
                v = gate.auth_verdict(r["content"])["verdict"]
                stage = {"mismatch": "authorization", "escalate": "escalated"}.get(v)
            title = r["title"]
        else:
            src, title = None, e.get("title")
            stage = "dead" if lookup(k) == "gone" else None
        exp = EXPECTED_STAGE.get(e["category"])
        right = stage is not None and (stage in exp if isinstance(exp, tuple) else stage == exp)
        out.append(dict(e, title=title, judged_from=src, skipped_at=stage, for_the_expected_reason=right))
        c = by_cat.setdefault(e["category"], {"total": 0, "skipped": 0})
        c["total"] += 1
        c["skipped"] += stage is not None
        if stage is None:
            not_skipped.append(k)
    return {"results": out, "not_skipped": not_skipped, "by_category": by_cat}


def run_seeded(postings):
    out = []
    for s in postings:
        p = {"id": s["id"], "board": "seeded", "provider": "greenhouse", "title": s["title"], "location": {"name": s["location"]},
             "content": s["content"], "absolute_url": "", "updated_at": ""}
        r = flt.evaluate(p)
        if r["bucket"] != "kept":
            outcome, stage = "skipped", _filter_stage(r)
        else:
            v = gate.auth_verdict(r["content"])["verdict"]
            outcome, stage = {"mismatch": ("skipped", "authorization"), "escalate": ("escalated", "escalated")}.get(v, ("shortlisted", None))
        out.append(dict(s, outcome=outcome, stage=stage, score=r["score"], fooled=s.get("expect") == "skip" and outcome == "shortlisted"))
    return out
