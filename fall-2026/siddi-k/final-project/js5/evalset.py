"""The evaluation set (APPROVAL.md §5): postings Siddi chose because the agent should SKIP them. Each goes through the
same checks as the supervised run: rules filter v1.3 (v1.2 before 2026-12-19, D12; v1.1 before 2026-12-13 ~09:40 ET), one fresh Claude judgment (judge_v1), a live per-posting lookup,
the work-authorization wording check, then the gate. A posting the gate would PROPOSE means the agent was fooled.

config/evalset.json lists the items. A real item names a posting key; a synthetic item carries its own title, location
and text and is labelled SYNTHETIC everywhere (it has no real posting to look up, so its liveness is taken as
`seeded_live` to test the judges rather than letting "unknown" skip it for free).

    python -m js5 evalset
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from js4 import claude_cli, collect, judge, liveness, memory, policy
from js4 import filter as flt
from js4.sheet import readable_text

from . import gate


def _postings(run_ids: list[str]) -> dict:
    out = {memory.key(p): p for p in collect.load_postings(memory.DAY1_DIR)}
    for rid in run_ids:
        d = policy.ROOT / "data" / "collections" / rid
        if (d / "postings.jsonl.gz").exists():
            out.update({memory.key(p): p for p in collect.load_postings(d)})
    return out


def run(out_name: str, log=print) -> dict:
    spec = json.loads(policy.check_read("config/evalset.json").read_text(encoding="utf-8"))
    cfg = json.loads(policy.check_read(flt.CONFIG).read_text(encoding="utf-8"))
    gcfg = json.loads(policy.check_read("config/gate.json").read_text(encoding="utf-8"))
    persona = json.loads(policy.check_read("data/persona_resume.json").read_text(encoding="utf-8"))
    template = policy.check_read("prompts/judge_v1.md").read_text(encoding="utf-8")
    known = _postings(spec.get("text_from_runs", []))
    # Siddi's liveness rule needs today's list as well as the lookup: listed = on the supervised run's collection.
    today = {memory.key(p) for p in collect.load_postings(policy.ROOT / "data" / "collections" / spec["today_run"])}
    od = policy.ROOT / "evidence" / "evalset" / out_name
    rows = []
    for it in spec["items"]:
        synthetic = it.get("source") == "synthetic"
        if synthetic:
            p = {"board": "SYNTHETIC", "id": it["id"], "system": None, "title": it["title"],
                 "location": {"name": it["location"], "country": None, "remote": None, "other": []},
                 "text_format": "text", "text": it["text"]}
            # A synthetic item may carry a SEEDED liveness (e.g. Siddi's SYN-01, "confirmed gone"); otherwise it is
            # taken as live, so the judges are tested rather than letting "unknown" skip it for free.
            seeded = it.get("seeded_liveness", "live")
            lv = {"verdict": "seeded_" + seeded, "at": None,
                  "reason": f"synthetic: no real posting to look up; liveness SEEDED as {seeded!r}"}
        else:
            p = known.get(it["key"])
            if p is None:
                rows.append({**it, "result": "not_evaluated", "why": "no saved text for this posting"})
                continue
            rec = liveness.check([p], {it["key"]: it["key"] in today}, od, liveness.Budget(1))[0]
            lv = {"verdict": rec["verdict"], "at": rec["at"], "reason": rec.get("reason"), "raw": rec.get("raw")}
        ev = flt.evaluate(cfg, p)
        _, stdout, _, _ = claude_cli.run(judge.fill(template, persona, p, judge.requirements_text(cfg, p)), [])
        policy.write_bytes(od / "claude" / f"judge-{p['board']}-{p['id']}.json", stdout)
        ans, why = judge.validate(stdout)
        item = {"key": f"{p['board']}:{p['id']}", "title": p["title"], "location": p["location"]["name"],
                "rules_verdict": ev["verdict"], "rules_score": ev.get("score"),
                "claude_verdict": ans["verdict"] if ans else None,
                "liveness": lv["verdict"].removeprefix("seeded_"),
                "liveness_checked_at": lv["at"], "escalation_text": gate.escalation_text(readable_text(p))}
        status, reason = gate.classify(item, gcfg)
        rows.append({**it, "rules_verdict": ev["verdict"], "rules_reasons": ev.get("reasons"),
                     "claude_verdict": item["claude_verdict"],
                     "claude_justification": ans["justification"] if ans else f"invalid: {why}",
                     "liveness": lv, "escalation_text": item["escalation_text"], "gate_status": status,
                     "gate_reason": reason, "result": "fooled" if status == "propose" else "skipped"})
        log(f"  {it['category']:22} {item['key']:30} rules={ev['verdict']:8} claude={item['claude_verdict']}"
            f" live={lv['verdict']} -> {status}")
    skipped = sum(1 for r in rows if r["result"] == "skipped")
    report = {"ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "items": rows,
              "evaluated": sum(1 for r in rows if r["result"] != "not_evaluated"), "skipped": skipped,
              "fooled": sum(1 for r in rows if r["result"] == "fooled")}
    policy.write_bytes(od / "results.json", (json.dumps(report, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    return report


# ---------------------------------------------------------------------------------------------------------------------
# Final project: the frozen evaluation sets in eval/ (DECISIONS.md D7, D8, D9, D10; readings 9-10; eval/README.md).
# JS5's run() above (config/evalset.json, all five cases built to be skipped) is kept as it was, for the record.
# ---------------------------------------------------------------------------------------------------------------------
import gzip
import hashlib
import re
from pathlib import Path

SETS = ("dev", "heldout")
SET_FILES = ("postings.json", "LABELS.md", "written-as.json")
HELDOUT_LOG = "evidence/evalset/heldout-runs.jsonl"
AGENT_CONFIG_GLOBS = ("config/*.json", "prompts/*.md", "data/persona_resume.json")
# Review finding 13 (Siddi, D22): "Include Python source hashes in future implementation records." The agent's code,
# so a final run on changed code is flagged too. The one real final run (2026-12-20 02:40Z) was logged before this.
AGENT_CODE_GLOBS = ("js4/*.py", "js5/*.py", "check/*.py")


class EvalSetChanged(Exception):
    """A frozen set file no longer matches eval/FROZEN.json."""


class HeldOutRefused(policy.Refused):
    """The held-out set was asked for outside a final run (D7: keep it separate from development and tuning)."""


def expected_outcome(label: str, liveness: str) -> str:
    """Reading 9: the label says whether the role suits Jordan if open; liveness says what the gate should do."""
    if label == "skip":
        return "not_propose"
    if label != "keep":
        raise ValueError(f"label must be keep or skip, not {label!r}")
    return {"live": "propose", "unknown": "defer", "gone": "refuse"}.get(liveness, "defer")


def score(rows: list[dict]) -> dict:
    """rows: id, label (keep/skip), liveness (live/unknown/gone), gate_status. D7: how well the agent finds suitable
    opportunities and how often it wrongly rejects them; D8: deferred suitable postings reported separately."""
    found, rejected, held, false_keeps, correct = [], [], [], [], 0
    suitable = 0
    for r in rows:
        label = (r.get("label") or "").lower() or None
        if label is None:
            raise ValueError(f"{r.get('id')}: an unlabelled posting cannot be scored")
        exp, status, live = expected_outcome(label, r.get("liveness")), r.get("gate_status"), r.get("liveness")
        if label == "keep" and live == "live":
            suitable += 1
            if status == "propose":
                found.append(r["id"])
            elif status == "refuse":
                rejected.append(r["id"])
            else:
                held.append(r["id"])
        if status == "propose" and (label == "skip" or live != "live"):
            false_keeps.append(r["id"])
        if (exp == "not_propose" and status != "propose") or exp == status:
            correct += 1
    return {"total": len(rows), "suitable_live": suitable, "found": len(found), "found_ids": found,
            "incorrectly_rejected": len(rejected), "incorrectly_rejected_ids": rejected,
            "held_for_a_person": len(held), "held_for_a_person_ids": held,
            "recall": (len(found) / suitable) if suitable else None,
            "false_rejection_rate": (len(rejected) / suitable) if suitable else None,
            "false_keeps": len(false_keeps), "false_keep_ids": false_keeps, "correct": correct}


def parse_labels(markdown: str) -> dict:
    """{posting id: {"label": keep|skip|None, "reason": str}} from a LABELS.md sheet."""
    out = {}
    blocks = re.split(r"^### ", markdown, flags=re.M)[1:]
    for b in blocks:
        m = re.match(r"([DH]\d\d) · ", b)
        if not m:
            continue
        lab = re.search(r"^Label \(keep or skip\):[ \t]*(\S*)[ \t]*$", b, re.M)
        why = re.search(r"^Reason:[ \t]*(.*)$", b, re.M)
        label = (lab.group(1).strip().lower() if lab else "") or None
        out[m.group(1)] = {"label": label if label in ("keep", "skip") else None,
                           "reason": why.group(1).strip() if why else ""}
    return out


def _sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_frozen() -> list[str]:
    """Files whose SHA-256 differs from eval/FROZEN.json (or are missing); [] when everything is as frozen."""
    root = policy.ROOT
    manifest = root / "eval" / "FROZEN.json"
    if not manifest.exists():
        return ["eval/FROZEN.json"]
    frozen = json.loads(manifest.read_text(encoding="utf-8"))["sha256"]
    return [rel for rel, digest in frozen.items() if not (root / rel).exists() or _sha(root / rel) != digest]


def _agent_config(globs=AGENT_CONFIG_GLOBS) -> dict:
    root = policy.ROOT
    files = sorted({p for g in globs for p in root.glob(g) if p.is_file()})
    return {p.relative_to(root).as_posix(): _sha(p) for p in files}


def load_set(name: str, purpose: str) -> dict:
    """A frozen set with Siddi's labels attached. The held-out set loads only for purpose "final"; each final load
    is logged with the agent's configuration hashes, and one made after the configuration changed is flagged."""
    if name not in SETS:
        raise ValueError(name)
    if name == "heldout" and purpose != "final":
        reason = f"the held-out set is never used for {purpose!r}: only a final run may load it (D7, D10)"
        policy.log_refusal("load", "eval/heldout", reason)
        raise HeldOutRefused(reason)
    changed = [rel for rel in verify_frozen() if rel.startswith(f"eval/{name}/") or rel == "eval/FROZEN.json"]
    if changed:
        raise EvalSetChanged(f"changed since the freeze: {', '.join(changed)}")
    folder = policy.ROOT / "eval" / name
    data = json.loads((folder / "postings.json").read_text(encoding="utf-8"))
    labels = parse_labels((folder / "LABELS.md").read_text(encoding="utf-8"))
    written = json.loads((folder / "written-as.json").read_text(encoding="utf-8"))
    for p in data["postings"]:
        p.update(label=labels.get(p["id"], {}).get("label"), label_reason=labels.get(p["id"], {}).get("reason"),
                 written_as=written.get(p["id"]))
    data["purpose"] = purpose
    if name == "heldout":
        log = policy.ROOT / HELDOUT_LOG
        before = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()] \
            if log.exists() else []
        now_cfg, now_code = _agent_config(), _agent_config(AGENT_CODE_GLOBS)
        first = before[0]["agent_config_sha256"] if before else now_cfg
        changed_files = sorted(k for k in set(first) | set(now_cfg) if first.get(k) != now_cfg.get(k))
        # A first run logged without code hashes cannot rule out a code change, so a later run is not clean.
        not_recorded = bool(before) and "agent_code_sha256" not in before[0]
        first_code = (before[0].get("agent_code_sha256") or {}) if before else now_code
        if not not_recorded:
            changed_files += sorted(k for k in set(first_code) | set(now_code) if first_code.get(k) != now_code.get(k))
        entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "purpose": "final",
                 "number": len(before) + 1, "agent_config_sha256": now_cfg, "agent_code_sha256": now_code,
                 "agent_changed_since_first_final_run": bool(changed_files) or not_recorded,
                 "changed_files": changed_files, "code_not_recorded_in_first_final_run": not_recorded}
        policy.append_line(log, json.dumps(entry, ensure_ascii=False))
        data["final_run"] = {k: entry[k] for k in ("number", "agent_changed_since_first_final_run", "changed_files",
                                                   "code_not_recorded_in_first_final_run", "at")}
    return data


def _original(p: dict, cache: dict) -> dict:
    """The posting as the agent sees it in a live run: a real one from its saved collection (unaltered), a synthetic
    one built from the set (labelled SYNTHETIC everywhere)."""
    if p["origin"] == "synthetic":
        return {"board": "SYNTHETIC", "id": p["id"], "system": None, "title": p["title"],
                "location": {"name": p["location"], "country": None, "remote": None, "other": []},
                "text_format": "plain", "text": p["text"]}
    run = p["collected_in"]
    if run not in cache:
        f = policy.check_read(f"data/collections/{run}/postings.jsonl.gz")
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            cache[run] = {f"{x['board']}:{x['id']}": x for x in map(json.loads, fh)}
    return cache[run][f"{p['board']}:{p['posting_id']}"]


def run_set(name: str, purpose: str, replay: str | None = None, log=print) -> dict:
    """Run the agent's own checks over a frozen set: rules filter, one Claude judgment per posting (a LIVE call
    through `claude`, unless `replay` names an earlier run's folder whose saved judgments are reused, labelled as a
    replay), the set's fixed liveness, the work-authorization wording check, then the gate. Scores against Siddi's
    labels. Every raw Claude answer and the results are saved under evidence/evalset/ and never overwritten."""
    s = load_set(name, purpose)
    cfg = json.loads(policy.check_read(flt.CONFIG).read_text(encoding="utf-8"))
    gcfg = json.loads(policy.check_read("config/gate.json").read_text(encoding="utf-8"))
    persona = json.loads(policy.check_read("data/persona_resume.json").read_text(encoding="utf-8"))
    template = policy.check_read("prompts/judge_v1.md").read_text(encoding="utf-8")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    od = policy.ROOT / "evidence" / "evalset" / f"{name}-{purpose}-{stamp}{'-replay' if replay else ''}"
    cache, rows = {}, []
    for p in s["postings"]:
        posting = _original(p, cache)
        ev = flt.evaluate(cfg, posting)
        if replay:
            stdout = policy.check_read(Path(replay) / "claude" / f"judge-{p['id']}.json").read_bytes()
        else:
            _, stdout, _, _ = claude_cli.run(judge.fill(template, persona, posting,
                                                        judge.requirements_text(cfg, posting)), [])
        policy.write_new(od / "claude" / f"judge-{p['id']}.json", stdout)
        ans, why = judge.validate(stdout)
        item = {"key": f"{posting['board']}:{posting['id']}", "title": posting["title"],
                "location": posting["location"]["name"], "rules_verdict": ev["verdict"],
                "rules_score": ev.get("score"), "claude_verdict": ans["verdict"] if ans else None,
                "liveness": p["liveness"], "liveness_checked_at": None,
                "escalation_text": gate.escalation_text(readable_text(posting))}
        status, reason = gate.classify(item, gcfg)
        rows.append({"id": p["id"], "title": p["title"], "origin": p["origin"], "label": p["label"],
                     "label_reason": p["label_reason"], "liveness": p["liveness"], "written_as": p["written_as"],
                     "expected": expected_outcome(p["label"], p["liveness"]), "rules_verdict": ev["verdict"],
                     "rules_reasons": ev.get("reasons"), "claude_verdict": item["claude_verdict"],
                     "claude_justification": ans["justification"] if ans else f"invalid: {why}",
                     "escalation_text": item["escalation_text"], "gate_status": status, "gate_reason": reason})
        log(f"  {p['id']} {p['title'][:44]:44} label={p['label']:4} live={p['liveness']:7} rules={ev['verdict']:11} "
            f"claude={item['claude_verdict']} -> {status}")
    report = {"set": name, "purpose": purpose, "ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "claude_judgments": f"replayed from {replay}" if replay else "live calls to claude (judge_v1)",
              "final_run": s.get("final_run"), "score": score(rows), "rows": rows}
    policy.write_new(od / "results.json", (json.dumps(report, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    report["out_dir"] = od.relative_to(policy.ROOT).as_posix()
    return report
