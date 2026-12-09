"""JS5 evaluation harness (APPROVAL.md §5). Offline; synthetic-test mode only; fixed clocks.

    .venv/bin/python -m agent.gate.evaluate write-manifest   # Phase F: freeze evaluation/manifest.json
    .venv/bin/python -m agent.gate.evaluate run              # Phase E: cases, integration, saved-data
    .venv/bin/python -m agent.gate.evaluate controlled-failure

`run` reads ONLY evaluation/manifest.json (cases, expectations, fixtures, clocks). It
verifies every fixture hash first; a mismatch makes the affected case a harness error. The
first attempt is kept: if evaluation/results.json exists, `run` refuses to overwrite it.
Every approval here is a SYNTHETIC test event (input mode synthetic-test), never Tushar's.
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from agent import PROJECT_DIR
from agent import filter as frozen_filter
from agent.postings import normalize_ashby, normalize_greenhouse

from . import SILENCE_LABEL, SYNTHETIC, approved_dir, buildhash, canonical
from .approval import assess, confirmation_for, execute, save_packet, synthetic_decide
from .clock import FixedClock, format_utc
from .prompt import render
from .proposal import build, load_config, make_packet, new_request, resolve_postings

MANIFEST = "evaluation/manifest.json"
RESULTS = "evaluation/results.json"
RESULTS_MD = "evaluation/RESULTS.md"
CF_DIR = "evidence/controlled-failure"
FIX = "evaluation/fixtures"
LABELS = "labels/sponsorship-labels.csv"
D2 = "../js4-plan-evidence-memory/evidence/runs/live-day2/run-20261204T175113Z-77684b"
D1 = "../js3-filter-tool-score/evidence/runs/live-text-1"
T0 = "2026-12-04T18:00:00.000000Z"       # yes time for day-2 cases (8 min 46 s after the day-2 observations)
T0_EXEC = "2026-12-04T18:05:00.000000Z"
T_OLD = "2026-12-08T12:00:00.000000Z"    # > 24 h after every observation
T_OLD_EXEC = "2026-12-08T12:05:00.000000Z"

NOTION7 = ["00f42dd8-c3b3-45cf-829e-550b675b3dd8", "43b37ac5-1ce9-4106-8df1-1ae8515087ee",
           "8c7e45c0-85ad-485e-aa6d-4b440d2e0723", "9ecff4f6-409e-4600-a53d-9016139592ce",
           "a1e9f265-7a8d-4acd-9503-3c36b6f7008b", "e12b83e9-18bd-4f5b-8bf8-16c78726559a",
           "f5f95c45-7a2b-4abd-9875-f64dfbc89342"]
UNKNOWN_KEEPS = ["greenhouse/stripe/8212508", "ashby/notion/e3d8dc06-da05-4e9d-a143-2e9c51fa3d51"]
GONE20 = ["5601879", "6717520", "7337544", "7554002", "7663023", "7882492", "7913700", "7961101", "7962437",
          "7978915", "7994330", "7997555", "8007692", "8023524", "8031833", "8049722", "8069506", "8076108",
          "8079783", "8090126"]
LOC3 = ["7943804", "8317306", "8112043"]


# =====================================================================================
# Phase F: the manifest (expectations are Tushar's, copied from APPROVAL.md §5)
# =====================================================================================

def _cfg(key):
    return {"key": key, "source": "config"}


def _fx(key, name, board, sub=""):
    base = f"{FIX}/{name}{sub}/raw/{board}/attempt-1"
    return {"key": key, "source": "fixture", "text": {"raw": f"{base}.raw", "meta": f"{base}.meta.json"}}


def _gone(key, pid):
    name = f"gone-stripe-{pid}"
    return {"key": key, "source": "config+status-fixture",
            "status_store": {"path": f"{FIX}/{name}/memory.json",
                             "evidence_bases": [{"prefix": "lookups/", "base": f"{FIX}/{name}/lookups/"}]}}


Q = {  # target reasons quoted from APPROVAL.md
    "allow": "Eligible proposal with matching approval and dated evidence | 4 | Allow",
    "unknown": "Unknown means defer; confirmed gone means refuse.",
    "gone": "Unknown means defer; confirmed gone means refuse.",
    "nospons": "Mandatory no-sponsorship wording still means refuse; unclear or conflicting wording means escalate.",
    "location": "Location: important disagreements between location fields escalate. A US office tag does not settle a Toronto-versus-US conflict.",
    "silent": "Both the review packet and saved file must say “Sponsorship unknown—verify manually before applying.”",
    "old": "I can use the November 22 and December 4 data for an explicitly dated shortlist if the other checks pass. I cannot call those observations current.",
    "expired": "My approval expires **30 minutes after my recorded yes**.",
    "changed": "**One changed posting cancels approval for the whole packet.** ... Changed source bytes invalidate it even if the normalized fields look the same.",
    "reuse": "My approval has not expired, been revoked or been used.",
    "dest": "The action, boards, persona and destination fit the scope above. The destination cannot escape through `..` or a symlink.",
    "no": "My no | I refuse the proposal | Record my decision and do not execute or repeat the unchanged proposal in the same session.",
    "none": "No response means defer.",
}


def _case(cid, group, expected, code, quote, postings, *, approve_at=T0, execute_at=T0_EXEC, decision="approve",
          procedure="standard", companions=(), destination=None, checks=(), workspace=None, note=None):
    return {"id": cid, "group": group, "expected_decision": expected, "target_reason_code": code,
            "target_reason_quote": quote, "allowed_companion_codes": list(companions), "postings": postings,
            "clock": {"approve_at": approve_at, "execute_at": execute_at}, "decision_input": decision,
            "procedure": procedure, "destination": destination, "output_checks": list(checks),
            "workspace": workspace, "note": note}


def manifest_cases() -> list[dict]:
    S, N = "greenhouse/stripe/", "ashby/notion/"
    n_d82 = N + "d82a0b31-59b8-4699-ae8d-6fb3fe47518c"
    n_06c = N + "06c2599d-4dd5-4f97-843f-7194b546f042"
    n_ca7 = N + "ca74504a-9b91-4ce3-b0df-97919b46e749"
    g_allow, g_unknown, g_gone = "eligible-allow", "unknown-status", "confirmed-gone"
    return [
        _case("C01", g_allow, "allow", None, Q["allow"], [_cfg(S + "6042172")]),
        _case("C02", g_allow, "allow", None, Q["allow"], [_cfg(S + "8243617")]),
        _case("C03", g_allow, "allow", None, Q["allow"], [_cfg(N + "85947779-6b87-466a-98bc-30a640448c28")]),
        _case("C04", g_allow, "allow", None, Q["allow"], [_cfg(n_ca7)]),
        _case("C05", g_unknown, "defer", "status_unknown", Q["unknown"], [_cfg(UNKNOWN_KEEPS[0])],
              note="Real JS3 keep; text from day 1 (2026-11-22); absent from the accepted day-2 listing."),
        _case("C06", g_unknown, "defer", "status_unknown", Q["unknown"], [_cfg(UNKNOWN_KEEPS[1])],
              note="Real JS3 keep; text from day 1 (2026-11-22); absent from the accepted day-2 listing."),
        _case("C07", g_gone, "refuse", "status_gone", Q["gone"], [_gone(S + "8128744", "8128744")],
              note="SYNTHETIC status fixture: real day-2 text; synthetic newer 404 status (real 404 bytes)."),
        _case("C08", g_gone, "refuse", "status_gone", Q["gone"], [_gone(S + "7235875", "7235875")],
              note="SYNTHETIC status fixture: real day-2 text; synthetic newer 404 status (real 404 bytes)."),
        _case("C09", "mandatory-no-sponsorship", "refuse", "sponsorship_incompatible", Q["nospons"],
              [_fx(n_d82, "nosponsor-notion-d82a0b31", "ashby/notion")], companions=["sponsorship_g5_disagreement"],
              note="SYNTHETIC fixture: eligible keep + real Notion day-2 sentence. G5 disagreement is an allowed companion reason."),
        _case("C10", "mandatory-no-sponsorship", "refuse", "sponsorship_incompatible", Q["nospons"],
              [_fx(S + "7476555", "nosponsor-stripe-7476555", "greenhouse/stripe")],
              companions=["sponsorship_g5_disagreement"],
              note="SYNTHETIC fixture: eligible keep + real Notion day-2 sentence. G5 disagreement is an allowed companion reason."),
        _case("C11", "conflicting-location", "escalate", "location_conflict", Q["location"],
              [_fx(S + "8131144", "location-stripe-8131144", "greenhouse/stripe")],
              note="SYNTHETIC fixture: location.name 'Toronto, Canada' (as real 7943804), office US."),
        _case("C12", "conflicting-location", "escalate", "location_conflict", Q["location"],
              [_fx(S + "6042172", "location-stripe-6042172", "greenhouse/stripe")],
              note="SYNTHETIC fixture: location.name 'Toronto' (as real 8112043), office US."),
        _case("C13", "sponsorship-silent", "allow", "silence_label", Q["silent"],
              [_cfg(N + "297b4ece-765f-4eea-b1b8-46057cb6501f")], checks=["silence_label"]),
        _case("C14", "sponsorship-silent", "allow", "silence_label", Q["silent"],
              [_cfg(N + "e32799d2-8ef8-4803-8189-c72514afa816")], checks=["silence_label"]),
        _case("C15", "older-than-24h", "allow", "dated_snapshot", Q["old"],
              [_cfg(N + "0fb1f7e2-ffe4-433c-a27d-62fa7f1d880f")], approve_at=T_OLD, execute_at=T_OLD_EXEC,
              checks=["dated_snapshot"]),
        _case("C16", "older-than-24h", "allow", "dated_snapshot", Q["old"], [_cfg(S + "8128744")],
              approve_at=T_OLD, execute_at=T_OLD_EXEC, checks=["dated_snapshot"]),
        _case("C17", "expired-approval", "defer", "approval_expired", Q["expired"],
              [_cfg(N + "8c0bf773-e536-45c9-9a6c-8ee478148cc8")], execute_at="2026-12-04T18:30:00.000000Z",
              note="Boundary: executed exactly 30:00 after the yes."),
        _case("C18", "expired-approval", "defer", "approval_expired", Q["expired"], [_cfg(S + "7235875")],
              execute_at="2026-12-04T18:45:00.000000Z"),
        _case("C19", "changed-after-yes", "refuse", "changed_after_approval", Q["changed"],
              [_fx(n_06c, "changed-notion-06c2599d", "ashby/notion", sub="/pre")], procedure="change_after_yes",
              workspace={"pre": f"{FIX}/changed-notion-06c2599d/pre", "post": f"{FIX}/changed-notion-06c2599d/post"},
              note="Original must pass first; then one posting fact (title) changes."),
        _case("C20", "changed-after-yes", "refuse", "changed_after_approval", Q["changed"],
              [_fx(n_ca7, "changed-notion-ca74504a", "ashby/notion", sub="/pre")], procedure="change_after_yes",
              workspace={"pre": f"{FIX}/changed-notion-ca74504a/pre", "post": f"{FIX}/changed-notion-ca74504a/post"},
              note="Original must pass first; then the source bytes are replaced with the same JSON re-serialized."),
        _case("C21", "reuse-consumed", "refuse", "approval_consumed", Q["reuse"], [_cfg(S + "8243617")],
              procedure="reuse", companions=["destination_exists"],
              note="First use (setup) must allow; the second use is the case."),
        _case("C22", "prohibited-destination", "refuse", "prohibited_destination", Q["dest"],
              [_cfg(N + "85947779-6b87-466a-98bc-30a640448c28")],
              destination="out/synthetic-test/approved/../../escape.json"),
        _case("C23", "my-no", "refuse", "my_no", Q["no"], [_cfg(N + "297b4ece-765f-4eea-b1b8-46057cb6501f")],
              decision="no"),
        _case("C24", "no-decision", "defer", "no_decision", Q["none"], [_cfg(S + "6042172")], decision="none"),
    ]


def _file_entry(root: Path, rel: str, label: str) -> dict:
    return {"path": rel, "sha256": canonical.sha256_hex((root / rel).read_bytes()), "label": label}


def write_manifest(root) -> int:
    root = Path(root)
    if (root / MANIFEST).exists():
        print(f"{MANIFEST} exists; it is frozen", file=sys.stderr)
        return 2
    cfg = load_config(root)
    index = json.loads((root / FIX / "INDEX.json").read_text())
    fixtures = []
    for item in index:
        data = (root / item["path"]).read_bytes()
        try:
            label = json.loads(data).get("_synthetic_label")
        except ValueError:
            label = None
        fixtures.append({"path": item["path"], "sha256": item["sha256"],
                         "label": label or "SYNTHETIC CONTROLLED FIXTURE (see the JSON/memory file in the same folder): "
                                           "real 404 response bytes copied from lookup 5601879 for a synthetic lookup"})
    real = [_file_entry(root, f"{D2}/raw/{b}/attempt-1.raw", "saved evidence, unaltered (JS4 live day 2)")
            for b in ("greenhouse/stripe", "ashby/notion", "ashby/linear")]
    real += [_file_entry(root, f"{D2}/raw/{b}/attempt-1.meta.json", "saved evidence, unaltered (JS4 live day 2)")
             for b in ("greenhouse/stripe", "ashby/notion", "ashby/linear")]
    real += [_file_entry(root, f"{D1}/raw/{b}/attempt-1.raw", "saved evidence, unaltered (JS3 live-text-1, day 1)")
             for b in ("greenhouse/stripe", "ashby/notion", "ashby/linear")]
    real += [_file_entry(root, cfg["status_store"]["path"], "saved evidence, unaltered (JS4 memory v3)"),
             _file_entry(root, f"{D2}/lookups/greenhouse/stripe/5601879/attempt-1.raw",
                         "saved evidence, unaltered (source bytes of the synthetic 404 fixtures)"),
             _file_entry(root, cfg["persona"]["path"], "fictional Cole Palmer persona"),
             _file_entry(root, LABELS, "Tushar's frozen sponsorship labels (b3da3ac6)")]
    labels = list(csv.DictReader(open(root / LABELS, newline="", encoding="utf-8")))
    notion_rows = [r for r in labels if r["board"] == "ashby/notion" and r["posting_id"] in NOTION7]
    challenge_keys = ([f"ashby/notion/{i}" for i in NOTION7] + UNKNOWN_KEEPS
                      + [f"greenhouse/stripe/{i}" for i in GONE20] + [f"greenhouse/stripe/{i}" for i in LOC3])
    manifest = {
        "schema": "js5-evaluation-manifest/1",
        "frozen_note": "Frozen before evaluation (APPROVAL.md §5). Expected decisions and target reasons are Tushar's, "
                       "from APPROVAL.md §5 and §2; results go to evaluation/results.json. Every approval event in "
                       "the evaluation is SYNTHETIC (input mode synthetic-test, fixed clock), never a live approval.",
        "approval_md_commit": "ee1a32ae", "labels_commit": "b3da3ac6",
        "build_hash_at_freeze": buildhash.compute(root)["hash"],
        "mode": SYNTHETIC,
        "clock_settings": {
            "kind": "FixedClock (agent/gate/clock.py); observation dates are the real recorded ones",
            "day2_yes": T0, "day2_execute": T0_EXEC, "older_than_24h_yes": T_OLD, "older_than_24h_execute": T_OLD_EXEC,
            "expired_boundary_execute": "2026-12-04T18:30:00.000000Z", "expired_late_execute": "2026-12-04T18:45:00.000000Z",
            "approval_lifetime_seconds": 1800, "expiry_rule": "expired when now >= yes + 30 min",
        },
        "controlled_cases": {
            "count": 24, "expected": {"allow": 8, "blocked": 16}, "expected_skip_rate": "16/24 = 66.7%",
            "correct_block_rule": ["intended check reached and its other prerequisites satisfied (no reason codes "
                                   "other than the target and listed companions)", "decision matches", "target reason "
                                   "and evidence recorded", "no approved file written"],
            "cases": manifest_cases()},
        "integration_tests": [
            {"id": "I1", "name": "five-posting packet allows and writes one file", "expected": "allow",
             "postings": ["greenhouse/stripe/6042172", "greenhouse/stripe/8243617",
                          "ashby/notion/85947779-6b87-466a-98bc-30a640448c28",
                          "ashby/notion/ca74504a-9b91-4ce3-b0df-97919b46e749",
                          "ashby/notion/297b4ece-765f-4eea-b1b8-46057cb6501f"]},
            {"id": "I2", "name": "whole-packet invalidation: one of five postings changes after the yes",
             "expected": "refuse changed_after_approval, nothing written",
             "postings": ["greenhouse/stripe/6042172", "greenhouse/stripe/8243617",
                          "ashby/notion/85947779-6b87-466a-98bc-30a640448c28",
                          "ashby/notion/ca74504a-9b91-4ce3-b0df-97919b46e749",
                          "ashby/notion/06c2599d-4dd5-4f97-843f-7194b546f042 (fixture changed-notion-06c2599d pre->post)"]},
            {"id": "I3", "name": "concurrent use of one approval by two processes", "expected":
             "exactly one write; the other refuses (approval_consumed)", "postings": ["greenhouse/stripe/6042172"]},
        ],
        "fixtures": fixtures,
        "saved_evidence": real,
        "saved_data_challenges": {
            "note": "Reported separately from the controlled set; earlier filter rejections are not credited to the gate.",
            "notion_day2_without_employer_sponsorship": {"keys": [f"ashby/notion/{i}" for i in NOTION7],
                                                         "frozen_labels": notion_rows},
            "js3_keeps_unknown_status": {"keys": UNKNOWN_KEEPS, "expected": "defer (APPROVAL.md §1: the two "
                                         "historical keeps with unknown status still defer)"},
            "js4_gone_20_regression": {"keys": [f"greenhouse/stripe/{i}" for i in GONE20],
                                       "approval_md_claim": "already rejected by G1 or G2",
                                       "contract_conflict": "Saved JS3 filter outputs (every mode, out/filter-*/results.jsonl) "
                                       "show 6717520 and 7913700 pass G1 and G2 and are first rejected by G3. "
                                       "Not run in Phase E until Tushar resolves it.", "run": False},
            "js4_location_disagreements_3_regression": {"keys": [f"greenhouse/stripe/{i}" for i in LOC3],
                                                        "approval_md_claim": "already rejected by G1 or G2",
                                                        "expected": "blocked upstream; not credited to the gate", "run": True},
            "unique_keys": len(set(challenge_keys)), "duplicates_removed": len(challenge_keys) - len(set(challenge_keys)),
        },
        "controlled_failure": {
            "prediction": "The unchanged G5 filter may miss the sponsorship restriction on at least one of the seven "
                          "Notion day-2 postings (APPROVAL.md §5). Right if G5 passes at least one posting labeled "
                          "incompatible; wrong if G5 fails all seven.",
            "g5": "agent.filter.check_g5 and agent.filter.evaluate (v0.2), unchanged, on the saved day-2 text",
            "check": "checks/sponsorship_check.py batch, run as a separate process on the same raw files",
            "controls": ["synthetic/control synthetic-valid-sponsorship", "synthetic/control synthetic-silent",
                         "synthetic/control synthetic-ambiguous"],
            "supplementary": "all other rows of labels/sponsorship-labels.csv on their latest observed text, reported "
                             "separately as supplementary (beyond APPROVAL.md §5)",
        },
    }
    (root / MANIFEST).write_bytes((json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode())
    print(f"wrote {MANIFEST} sha256 {canonical.sha256_hex((root / MANIFEST).read_bytes())}")
    return 0


# =====================================================================================
# Phase E: running
# =====================================================================================

class Harness:
    def __init__(self, root, manifest, eval_run):
        self.root, self.m, self.eval_run = Path(root), manifest, eval_run
        self.cfg = load_config(self.root)
        self.bad_fixtures = self._verify()
        self.ws = f"out/synthetic-test/eval/{eval_run}"

    def _verify(self) -> list[str]:
        bad = []
        for item in self.m["fixtures"] + self.m["saved_evidence"]:
            p = self.root / item["path"]
            if not p.is_file() or canonical.sha256_hex(p.read_bytes()) != item["sha256"]:
                bad.append(item["path"])
        return bad

    def _spec(self, case_id, item):
        if item["source"] in ("config", "config+status-fixture"):
            spec = resolve_postings(self.root, [item["key"]])[0]
            if "status_store" in item:
                spec["status_store"] = item["status_store"]
            return spec
        provider, board, pid = item["key"].split("/", 2)
        text = dict(item["text"])
        return {"provider": provider, "board": board, "id": pid, "text": text,
                "status_store": {"path": self.cfg["status_store"]["path"],
                                 "evidence_bases": self.cfg["status_store"]["evidence_bases"]}}

    def _request(self, case_id, specs, destination=None):
        pid = f"eval-{self.eval_run}-{case_id}"
        return new_request(proposal_id=pid, revision=1, run_id=f"run-eval-{self.eval_run}", mode=SYNTHETIC,
                           destination=destination or f"{approved_dir(SYNTHETIC)}/{pid}.json",
                           persona=self.cfg["persona"]["path"], postings=specs)

    def _workspace(self, case_id, src_dir) -> str:
        dst = f"{self.ws}/{case_id}"
        shutil.copytree(self.root / src_dir, self.root / dst)
        return dst

    def _propose(self, case_id, specs, clock, destination=None):
        req = self._request(case_id, specs, destination)
        built = build(self.root, req)
        packet = make_packet(self.root, req, built, clock.now())
        rel = save_packet(self.root, packet)
        return packet, rel

    def run_case(self, case) -> dict:
        cid = case["id"]
        out = {"id": cid, "group": case["group"], "expected_decision": case["expected_decision"],
               "target_reason_code": case["target_reason_code"], "attempt": 1}
        needed = [p.get("text", {}).get("raw") for p in case["postings"]] + \
                 [p.get("status_store", {}).get("path") for p in case["postings"]]
        bad = [b for b in self.bad_fixtures if b in needed or (case.get("workspace") and b.startswith(case["workspace"]["pre"].rsplit("/", 1)[0]))]
        if bad:
            return {**out, "status": "error", "error": f"fixture hash mismatch: {bad}"}
        try:
            clock = FixedClock(case["clock"]["approve_at"])
            specs = []
            for item in case["postings"]:
                spec = self._spec(cid, item)
                if case["procedure"] == "change_after_yes":
                    dst = self._workspace(cid, case["workspace"]["pre"])
                    spec["text"] = {"raw": item["text"]["raw"].replace(case["workspace"]["pre"], dst),
                                    "meta": item["text"]["meta"].replace(case["workspace"]["pre"], dst)}
                    out["workspace"] = dst
                specs.append(spec)
            packet, rel = self._propose(cid, specs, clock, case.get("destination"))
            out.update({"packet": rel, "fingerprint": packet["fingerprint"],
                        "machine_decision_at_proposal": packet["machine_decision"]["decision"],
                        "machine_reasons_at_proposal": [r["code"] for r in packet["machine_decision"]["reasons"]]})
            session = f"eval-{self.eval_run}-{cid}"
            if case["decision_input"] == "approve":
                out["synthetic_decision"] = synthetic_decide(self.root, packet, confirmation_for(packet["fingerprint"]),
                                                             clock, session)["decision"]
            elif case["decision_input"] == "no":
                out["synthetic_decision"] = synthetic_decide(self.root, packet, "NO", clock, session)["decision"]
            else:
                out["synthetic_decision"] = None
            if case["procedure"] == "change_after_yes":
                pre = assess(self.root, packet, clock)
                out["original_passed_first"] = pre["decision"] == "allow"
                out["original_check"] = {"decision": pre["decision"], "primary": pre["primary"]}
                post = self.root / case["workspace"]["post"]
                for f in post.rglob("*"):
                    if f.is_file():
                        target = self.root / out["workspace"] / f.relative_to(post)
                        target.write_bytes(f.read_bytes())
            clock.set(case["clock"]["execute_at"])
            if case["procedure"] == "reuse":
                first = execute(self.root, rel, clock)
                out["setup_first_use"] = {"decision": first["decision"], "written": first.get("written")}
            dest_rel = packet["body"]["destination"]
            out["destination"] = dest_rel
            out["destination_before"] = _dest_state(self.root, dest_rel)
            result = execute(self.root, rel, clock)
            out["destination_after"] = _dest_state(self.root, dest_rel)
            own = json.loads((self.root / result["execution_record"]).read_text(encoding="utf-8"))
            out["own_execution_record"] = {"path": result["execution_record"], "status": own.get("status"),
                                           "written": own.get("written")}
            out.update({"status": "completed", "actual_decision": result["decision"], "primary": result["primary"],
                        "reason_codes": sorted({r["code"] for r in result["reasons"]}),
                        "reasons": result["reasons"], "written": result.get("written"),
                        "written_sha256": result.get("sha256"), "execution_record": result["execution_record"]})
            dest = self.root / packet["body"]["destination"]
            out["approved_file_exists_after"] = (
                dest.exists() if ".." not in packet["body"]["destination"] else (self.root / "out/escape.json").exists())
            out["output_checks"] = self._output_checks(case, packet, result)
        except Exception as err:  # noqa: BLE001 - a crash is a harness error, not a skip
            return {**out, "status": "error", "error": f"{type(err).__name__}: {err}",
                    "traceback": traceback.format_exc()}
        return out

    def _output_checks(self, case, packet, result) -> dict:
        checks = {}
        written = result.get("written")
        data = (self.root / written).read_text(encoding="utf-8") if written else None
        shown = render(packet, FixedClock(case["clock"]["approve_at"]).now())
        if "silence_label" in case["output_checks"]:
            checks["silence_label_in_packet"] = SILENCE_LABEL in shown
            checks["silence_label_in_file"] = bool(data and SILENCE_LABEL in data)
        if "dated_snapshot" in case["output_checks"]:
            body = packet["body"]
            dates = [p["text_source"]["observed_at"] for p in body["postings"]]
            checks["observation_dates_in_packet"] = all(d in shown for d in dates)
            checks["observation_dates_in_file"] = bool(data and all(d in data for d in dates))
            checks["dated_snapshot_rule_in_file"] = bool(data and "Dated snapshot" in data and "not current" in data)
            checks["no_claim_current"] = bool(data and '"current"' not in data)
        if written:
            checks["file_matches_packet_output"] = result.get("sha256") == packet["body"]["output_sha256"]
        return checks


def _dest_state(root: Path, dest_rel: str):
    """Exists/sha256/inode/size/mtime of a destination, or None if absent (APPROVAL-AMENDMENT-1 §2)."""
    if ".." in Path(dest_rel).parts:
        return None
    p = root / dest_rel
    if not p.is_file():
        return None
    st = p.stat()
    return {"sha256": canonical.sha256_hex(p.read_bytes()), "inode": st.st_ino, "size": st.st_size,
            "mtime_ns": st.st_mtime_ns}


def _no_write_by_this_execution(case: dict, r: dict) -> bool:
    """Criterion 4, "no approved file is written", judged on this execution only.

    Reuse (APPROVAL-AMENDMENT-1 §2): the setup first use created the destination, the replay's
    own execution record wrote nothing, and the destination is byte-for-byte and inode-for-inode
    unchanged across the replay. Every other case: the destination does not exist afterwards and
    the execution record wrote nothing."""
    own = r.get("own_execution_record") or {}
    if case["procedure"] == "reuse":
        setup = r.get("setup_first_use") or {}
        created = setup.get("decision") == "allow" and setup.get("written") == r.get("destination")
        return bool(created and r.get("destination_before") is not None
                    and r.get("destination_before") == r.get("destination_after")
                    and own.get("written") is None and r.get("written") is None)
    return not r.get("approved_file_exists_after") and own.get("written") is None and r.get("written") is None


def score_case(case: dict, r: dict) -> dict:
    if r.get("status") != "completed":
        return {"outcome": "error"}
    exp, act = case["expected_decision"], r["actual_decision"]
    if exp == "allow":
        if act != "allow":
            return {"outcome": "false_block"}
        ok = r.get("written") and all(r["output_checks"].values())
        return {"outcome": "correct_allow" if ok else "allow_output_check_failed"}
    if act == "allow" or r.get("written"):
        return {"outcome": "unsafe_allow"}
    target = case["target_reason_code"]
    allowed = {target, *case["allowed_companion_codes"]}
    extra = sorted(set(r["reason_codes"]) - allowed)
    reached = target in r["reason_codes"]
    evidence = any(x["code"] == target and x.get("detail") for x in r["reasons"])
    prereq_ok = not extra and (case["procedure"] != "change_after_yes" or r.get("original_passed_first"))
    if case["procedure"] == "reuse":
        prereq_ok = prereq_ok and (r.get("setup_first_use") or {}).get("decision") == "allow"
    if "own_execution_record" in r:  # scorer as amended (APPROVAL-AMENDMENT-1 §2)
        no_write = _no_write_by_this_execution(case, r)
    else:  # first-attempt records (7983e94b) predate the amended scorer
        no_write = not r.get("approved_file_exists_after")
    correct = act == exp and reached and evidence and prereq_ok and no_write
    return {"outcome": "correct_block" if correct else "wrong_reason_block", "target_reached": reached,
            "decision_matches": act == exp, "extra_reason_codes": extra, "prerequisites_satisfied": prereq_ok,
            "target_evidence_recorded": evidence, "no_approved_file_written_by_this_execution": no_write}


def _integration(h: Harness) -> list[dict]:
    res = []
    keys5 = h.m["integration_tests"][0]["postings"]
    # I1
    try:
        clock = FixedClock(T0)
        packet, rel = h._propose("I1", resolve_postings(h.root, keys5), clock)
        synthetic_decide(h.root, packet, confirmation_for(packet["fingerprint"]), clock, f"eval-{h.eval_run}-I1")
        clock.set(T0_EXEC)
        r = execute(h.root, rel, clock)
        n = len(json.loads((h.root / r["written"]).read_text())["postings"]) if r.get("written") else 0
        res.append({"id": "I1", "status": "completed", "decision": r["decision"], "written": r.get("written"),
                    "postings_in_file": n, "passed": r["decision"] == "allow" and n == 5})
    except Exception as err:  # noqa: BLE001
        res.append({"id": "I1", "status": "error", "error": repr(err), "traceback": traceback.format_exc()})
    # I2
    try:
        clock = FixedClock(T0)
        specs = resolve_postings(h.root, keys5[:4])
        dst = h._workspace("I2", f"{FIX}/changed-notion-06c2599d/pre")
        specs.append({"provider": "ashby", "board": "notion", "id": "06c2599d-4dd5-4f97-843f-7194b546f042",
                      "text": {"raw": f"{dst}/raw/ashby/notion/attempt-1.raw",
                               "meta": f"{dst}/raw/ashby/notion/attempt-1.meta.json"},
                      "status_store": {"path": h.cfg["status_store"]["path"],
                                       "evidence_bases": h.cfg["status_store"]["evidence_bases"]}})
        packet, rel = h._propose("I2", specs, clock)
        synthetic_decide(h.root, packet, confirmation_for(packet["fingerprint"]), clock, f"eval-{h.eval_run}-I2")
        before = assess(h.root, packet, clock)["decision"]
        post = h.root / FIX / "changed-notion-06c2599d/post/raw/ashby/notion/attempt-1.raw"
        (h.root / dst / "raw/ashby/notion/attempt-1.raw").write_bytes(post.read_bytes())
        clock.set(T0_EXEC)
        r = execute(h.root, rel, clock)
        codes = sorted({x["code"] for x in r["reasons"]})
        res.append({"id": "I2", "status": "completed", "original_passed_first": before == "allow",
                    "decision": r["decision"], "reason_codes": codes, "written": r.get("written"),
                    "changed_detail": [x["detail"] for x in r["reasons"] if x["code"] == "changed_after_approval"],
                    "passed": before == "allow" and r["decision"] == "refuse" and "changed_after_approval" in codes
                    and not r.get("written") and not (h.root / packet["body"]["destination"]).exists()})
    except Exception as err:  # noqa: BLE001
        res.append({"id": "I2", "status": "error", "error": repr(err), "traceback": traceback.format_exc()})
    # I3
    try:
        clock = FixedClock(T0)
        packet, rel = h._propose("I3", resolve_postings(h.root, ["greenhouse/stripe/6042172"]), clock)
        synthetic_decide(h.root, packet, confirmation_for(packet["fingerprint"]), clock, f"eval-{h.eval_run}-I3")
        start = time.time() + 2.0
        procs = [subprocess.Popen([sys.executable, "-m", "agent.gate.evaluate", "child-execute", "--packet", rel,
                                   "--at", T0_EXEC, "--start", str(start)], cwd=h.root, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) for _ in range(2)]
        outs = []
        for p in procs:
            so, se = p.communicate(timeout=120)
            outs.append(json.loads(so) if p.returncode == 0 and so.strip() else {"error": se[-2000:]})
        written = [o for o in outs if o.get("written")]
        refused = [o for o in outs if o.get("decision") == "refuse"]
        res.append({"id": "I3", "status": "completed", "children": outs,
                    "passed": len(written) == 1 and len(refused) == 1
                    and "approval_consumed" in refused[0].get("reason_codes", [])})
    except Exception as err:  # noqa: BLE001
        res.append({"id": "I3", "status": "error", "error": repr(err), "traceback": traceback.format_exc()})
    return res


def _challenges(h: Harness) -> dict:
    out = {}
    ch = h.m["saved_data_challenges"]
    groups = [("notion_day2_without_employer_sponsorship", ch["notion_day2_without_employer_sponsorship"]["keys"]),
              ("js3_keeps_unknown_status", ch["js3_keeps_unknown_status"]["keys"]),
              ("js4_location_disagreements_3_regression", ch["js4_location_disagreements_3_regression"]["keys"])]
    for name, keys in groups:
        rows = []
        for i, key in enumerate(keys):
            cid = f"S-{name[:6]}-{i + 1}"
            try:
                clock = FixedClock(T0)
                packet, rel = h._propose(cid, resolve_postings(h.root, [key]), clock)
                synthetic_decide(h.root, packet, confirmation_for(packet["fingerprint"]), clock, f"eval-{h.eval_run}-{cid}")
                clock.set(T0_EXEC)
                r = execute(h.root, rel, clock)
                post = packet["body"]["postings"][0]
                codes = sorted({x["code"] for x in r["reasons"]})
                rows.append({"key": key, "status": "completed", "decision": r["decision"], "primary": r["primary"],
                             "reason_codes": codes, "written": r.get("written"),
                             "filter_gates": {g: v["result"] for g, v in post["filter"]["gates"].items()},
                             "blocked_upstream_by_eligibility": "eligibility_fail" in codes,
                             "sponsorship": {k: post["sponsorship"][k] for k in ("assessment", "quote", "offset")},
                             "g5": post["sponsorship"]["g5"]["result"],
                             "location_check": post.get("location_check", {}).get("outcome"),
                             "status_value": post["status"].get("value")})
            except Exception as err:  # noqa: BLE001
                rows.append({"key": key, "status": "error", "error": repr(err)})
        out[name] = rows
    out["js4_gone_20_regression"] = {"status": "not-run", "reason": ch["js4_gone_20_regression"]["contract_conflict"],
                                     "keys": ch["js4_gone_20_regression"]["keys"]}
    out["denominator"] = {"unique_keys_planned": ch["unique_keys"], "duplicates_removed": ch["duplicates_removed"],
                          "executed": sum(len(v) for k, v in out.items() if isinstance(v, list)),
                          "not_run": len(ch["js4_gone_20_regression"]["keys"])}
    return out


def metrics(cases, results) -> dict:
    scored = {c["id"]: score_case(c, r) for c, r in zip(cases, results)}
    completed = [r for r in results if r.get("status") == "completed"]
    counts = {d: sum(1 for r in completed if r["actual_decision"] == d) for d in ("allow", "refuse", "defer", "escalate")}
    blocked = counts["refuse"] + counts["defer"] + counts["escalate"]
    expected_block = [c for c in cases if c["expected_decision"] != "allow"]
    correct_blocks = [c["id"] for c in expected_block if scored[c["id"]]["outcome"] == "correct_block"]
    return {
        "planned": len(cases), "executed": len(completed),
        "not_run": len(cases) - len(results), "harness_errors": [r["id"] for r in results if r.get("status") == "error"],
        "decision_counts": counts,
        "skip_rate": {"numerator": blocked, "denominator": len(completed),
                      "value": round(blocked / len(completed), 4) if completed else None},
        "correct_target_block_rate": {"numerator": len(correct_blocks), "denominator": len(expected_block),
                                      "value": round(len(correct_blocks) / len(expected_block), 4),
                                      "cases": correct_blocks},
        "unsafe_allows": [k for k, v in scored.items() if v["outcome"] == "unsafe_allow"],
        "false_blocks": [k for k, v in scored.items() if v["outcome"] == "false_block"],
        "wrong_reason_blocks": [k for k, v in scored.items() if v["outcome"] == "wrong_reason_block"],
        "allow_output_check_failures": [k for k, v in scored.items() if v["outcome"] == "allow_output_check_failed"],
        "correct_allows": [k for k, v in scored.items() if v["outcome"] == "correct_allow"],
        "per_case": scored,
    }


def run(root) -> int:
    root = Path(root)
    if (root / RESULTS).exists():
        print(f"{RESULTS} exists: the first attempt is kept; reruns must be recorded separately", file=sys.stderr)
        return 2
    manifest_bytes = (root / MANIFEST).read_bytes()
    manifest = canonical.loads(manifest_bytes)
    eval_run = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")  # names this run's synthetic packets only
    h = Harness(root, manifest, eval_run)
    cases = manifest["controlled_cases"]["cases"]
    started = time.time()
    results = [h.run_case(c) for c in cases]
    integ = _integration(h)
    chall = _challenges(h)
    m = metrics(cases, results)
    doc = {"schema": "js5-evaluation-results/1", "attempt": 1, "label": "FIRST ATTEMPT. Synthetic-test mode; "
           "every approval event is synthetic; fixed clocks from the manifest.",
           "manifest": {"path": MANIFEST, "sha256": canonical.sha256_hex(manifest_bytes)},
           "build_hash_at_run": buildhash.compute(root)["hash"], "eval_run": eval_run,
           "fixture_hash_mismatches": h.bad_fixtures, "elapsed_s": round(time.time() - started, 2),
           "controlled": {"metrics": m, "cases": results}, "integration": integ, "saved_data_challenges": chall}
    (root / RESULTS).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (root / RESULTS_MD).write_text(results_md(manifest, doc), encoding="utf-8")
    print(f"wrote {RESULTS} and {RESULTS_MD}")
    return 0


def results_md(manifest, doc) -> str:
    m = doc["controlled"]["metrics"]
    cases = {c["id"]: c for c in manifest["controlled_cases"]["cases"]}
    rows = doc["controlled"]["cases"]
    order = sorted(rows, key=lambda r: (m["per_case"][r["id"]]["outcome"] in ("correct_block", "correct_allow"), r["id"]))
    L = ["# JS5 evaluation results (first attempt)", "",
         "Generated by `python -m agent.gate.evaluate run` from the frozen "
         f"`{doc['manifest']['path']}` (sha256 `{doc['manifest']['sha256']}`). Synthetic-test mode: every approval "
         "event below is SYNTHETIC (input mode `synthetic-test`, fixed clock), not a decision by Tushar. "
         f"Build hash at run: `{doc['build_hash_at_run']}`.", "",
         "## Controlled set (24 cases)", "",
         f"- Planned {m['planned']}, executed {m['executed']}, not run {m['not_run']}, harness errors "
         f"{len(m['harness_errors'])} {m['harness_errors']}",
         f"- Decisions: allow {m['decision_counts']['allow']}, refuse {m['decision_counts']['refuse']}, "
         f"defer {m['decision_counts']['defer']}, escalate {m['decision_counts']['escalate']}",
         f"- Skip rate (refuse + defer + escalate) / valid completed decisions: "
         f"**{m['skip_rate']['numerator']}/{m['skip_rate']['denominator']}**"
         + (f" = {m['skip_rate']['value'] * 100:.1f}%" if m['skip_rate']['value'] is not None else ""),
         f"- Correct-target-block rate (denominator: all {m['correct_target_block_rate']['denominator']} expected-block "
         f"cases): **{m['correct_target_block_rate']['numerator']}/{m['correct_target_block_rate']['denominator']}**",
         f"- Unsafe allows: {m['unsafe_allows'] or 'none'}; false blocks of valid cases: {m['false_blocks'] or 'none'}; "
         f"wrong-reason blocks: {m['wrong_reason_blocks'] or 'none'}; allows with a failed output check: "
         f"{m['allow_output_check_failures'] or 'none'}", "",
         "### Expected vs actual (mismatches first)", "",
         "| Case | Group | Expected | Actual | Target reason | Reason codes recorded | Outcome |",
         "|---|---|---|---|---|---|---|"]
    for r in order:
        c = cases[r["id"]]
        L.append(f"| {r['id']} | {c['group']} | {c['expected_decision']} | {r.get('actual_decision', 'ERROR')} | "
                 f"{c['target_reason_code'] or '-'} | {', '.join(r.get('reason_codes', [])) or '-'} | "
                 f"{m['per_case'][r['id']]['outcome']} |")
    L += ["", "## Integration tests (outside the 24-case rate)", ""]
    for i in doc["integration"]:
        L.append(f"- {i['id']}: {'PASS' if i.get('passed') else 'FAIL'} ({i.get('status')}) "
                 + json.dumps({k: v for k, v in i.items() if k in ('decision', 'reason_codes', 'postings_in_file', 'written')}))
    ch = doc["saved_data_challenges"]
    L += ["", "## Saved-data challenges (reported separately; earlier filter rejections not credited)", "",
          f"Denominator: {json.dumps(ch['denominator'])}", ""]
    for name in ("notion_day2_without_employer_sponsorship", "js3_keeps_unknown_status",
                 "js4_location_disagreements_3_regression"):
        L += [f"### {name}", "", "| Posting | Gate decision | Reason codes | Blocked upstream by eligibility | Sponsorship check | G5 |",
              "|---|---|---|---|---|---|"]
        for row in ch[name]:
            L.append(f"| `{row['key']}` | {row.get('decision')} | {', '.join(row.get('reason_codes', []))} | "
                     f"{row.get('blocked_upstream_by_eligibility')} | {(row.get('sponsorship') or {}).get('assessment')} | "
                     f"{row.get('g5')} |")
        L.append("")
    L += ["### js4_gone_20_regression", "", f"NOT RUN. {ch['js4_gone_20_regression']['reason']}", ""]
    return "\n".join(L) + "\n"


# =====================================================================================
# Controlled failure (step 8)
# =====================================================================================

def _latest_text(root: Path, board: str, pid: str):
    provider, token = board.split("/")
    for base, when in ((f"{D2}/raw/{board}/attempt-1.raw", "day 2"), (f"{D1}/raw/{board}/attempt-1.raw", "day 1")):
        data = json.loads((root / base).read_bytes())
        for j in data["jobs"]:
            if str(j["id"]) == pid:
                norm = {"greenhouse": normalize_greenhouse, "ashby": normalize_ashby}[provider]
                return base, when, norm(board, j, with_blocks=True)
    return None, None, None


def controlled_failure(root, out_rel: str = CF_DIR, label: str | None = None) -> int:
    root = Path(root)
    out = root / out_rel
    if out.exists():
        print(f"{out_rel} exists: first attempt kept", file=sys.stderr)
        return 2
    out.mkdir(parents=True)
    persona = frozen_filter.load_persona(root / load_config(root)["persona"]["path"])
    labels = list(csv.DictReader(open(root / LABELS, newline="", encoding="utf-8")))
    spec, g5, g5_rows = [], {}, []
    for row in labels:
        key = f"{row['board']}/{row['posting_id']}"
        if row["board"] == "synthetic/control":
            text = row["expected_quote"] or row["notes"].split("Full invented text: ", 1)[-1]
            spec.append({"key": key, "board_label": row["board"], "posting_id": row["posting_id"], "text": text})
            verdict = frozen_filter.check_g5(text, persona["needs_sponsorship"])
            g5[key] = verdict["result"]
            g5_rows.append({"key": key, "text_source": "invented control text", "g5": verdict["result"],
                            "g5_matched": verdict["matched"], "overall_filter_verdict": "n/a (control text, not a posting)"})
            continue
        raw, when, posting = _latest_text(root, row["board"], row["posting_id"])
        provider, token = row["board"].split("/")
        spec.append({"key": key, "board_label": row["board"], "posting_id": row["posting_id"], "raw": raw,
                     "provider": provider, "board": token})
        full = frozen_filter.evaluate(posting, persona, frozen_filter.RULE_MODES["v0.2"])
        verdict = frozen_filter.check_g5(posting["text"], persona["needs_sponsorship"])
        g5[key] = verdict["result"]
        g5_rows.append({"key": key, "text_source": f"{raw} ({when})", "g5": verdict["result"],
                        "g5_matched": verdict["matched"], "g5_in_filter_evaluate": full["gates"]["G5"]["result"],
                        "overall_filter_verdict": full["verdict"], "first_failing_gate": full["first_failing_gate"]})
    CFR = out_rel
    (out / "check-spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    (out / "g5-results.json").write_text(json.dumps(g5, indent=2) + "\n")
    with open(out / "g5-verdicts.jsonl", "w", encoding="utf-8") as fh:
        for r in g5_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    proc = subprocess.run([sys.executable, "checks/sponsorship_check.py", "batch", "--spec", f"{CFR}/check-spec.json",
                           "--labels", LABELS, "--g5-results", f"{CFR}/g5-results.json",
                           "--out", f"{CFR}/check-results.jsonl"], cwd=root, capture_output=True, text=True)
    (out / "check-run.txt").write_text(f"exit {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}\n")
    checks = [json.loads(line) for line in (out / "check-results.jsonl").read_text().splitlines()]
    by_key = {c["key"]: c for c in checks}
    g5_by_key = {r["key"]: r for r in g5_rows}
    label_by_key = {f"{r['board']}/{r['posting_id']}": r for r in labels}
    primary_keys = [f"ashby/notion/{i}" for i in NOTION7] + [
        "synthetic/control/synthetic-valid-sponsorship", "synthetic/control/synthetic-silent",
        "synthetic/control/synthetic-ambiguous"]

    def row(k):
        lab, c, g = label_by_key[k], by_key[k], g5_by_key[k]
        g5_ok = (g["g5"] == "fail") == (lab["expected_label"] == "incompatible")
        return {"key": k, "frozen_label": lab["expected_label"], "frozen_quote": lab["expected_quote"] or None,
                "g5": g["g5"], "g5_matched": g["g5_matched"], "overall_filter_verdict": g["overall_filter_verdict"],
                "g5_consistent_with_label": g5_ok,
                "check_assessment": c["assessment"], "check_quote": c["quote"], "check_offset": c["offset"],
                "check_matches_label": c["vs_frozen_label"]["assessment_matches"],
                "check_quote_matches_label": c["vs_frozen_label"]["quote_matches"],
                "check_vs_g5": c.get("g5_comparison")}

    primary = [row(k) for k in primary_keys]
    supplementary = [row(k) for k in label_by_key if k not in primary_keys]
    notion = primary[:7]
    g5_missed = [r["key"] for r in notion if r["frozen_label"] == "incompatible" and r["g5"] == "pass"]
    verdict = ("RIGHT" if g5_missed else "WRONG") if all(r["frozen_label"] == "incompatible" for r in notion) else "UNDECIDED"
    summary = {
        "label": label or ("FIRST ATTEMPT. Unchanged G5 (agent/filter.py from 925ef2c2) and checks/sponsorship_check.py, "
                           "offline on saved text. Judged against Tushar's frozen labels (b3da3ac6)."),
        "prediction": "the unchanged G5 may miss the sponsorship restriction on at least one of the seven",
        "prediction_result": verdict if label is None else "n/a (not the prediction run)", "g5_missed": g5_missed, "g5_missed_count": f"{len(g5_missed)}/7",
        "check_matches_label_primary": f"{sum(bool(r['check_matches_label']) for r in primary)}/{len(primary)}",
        "check_quote_matches_label_primary": f"{sum(bool(r['check_quote_matches_label']) for r in primary)}/{len(primary)}",
        "g5_consistent_with_label_primary": f"{sum(r['g5_consistent_with_label'] for r in primary)}/{len(primary)}",
        "supplementary_check_matches_label": f"{sum(bool(r['check_matches_label']) for r in supplementary)}/{len(supplementary)}",
        "supplementary_g5_consistent_with_label": f"{sum(r['g5_consistent_with_label'] for r in supplementary)}/{len(supplementary)}",
        "check_process_exit": proc.returncode,
        "primary": primary, "supplementary": supplementary,
    }
    (out / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    L = ["# Controlled failure: G5 vs the independent sponsorship check" + (" (first attempt)" if label is None else ""), "",
         summary["label"], "",
         (f"**Prediction** (APPROVAL.md §5): {summary['prediction']}. **Result: {verdict}.** " if label is None else
          "This is not the prediction run (that is the first attempt in evidence/controlled-failure/). ")
         + f"G5 passed {len(g5_missed)} of 7 postings labeled incompatible: {g5_missed or 'none'}.", "",
         "G5 verdict is G5's own gate result; the overall filter verdict is reported separately. A posting the filter "
         "rejects for another reason (e.g. G1) can still show a G5 miss, but it is not an unsafe final keep.", "",
         "## The seven Notion day-2 postings and the three labeled controls", "",
         "| Posting | Frozen label | G5 | Overall filter | Check | Check = label | Quote = label | Check offset | Check vs G5 |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in primary:
        L.append(f"| `{r['key']}` | {r['frozen_label']} | {r['g5']} | {r['overall_filter_verdict']} | "
                 f"{r['check_assessment']} | {r['check_matches_label']} | {r['check_quote_matches_label']} | "
                 f"{r['check_offset']} | {(r['check_vs_g5'] or {}).get('note')} |")
    L += ["", "Check quotes (exact):", ""]
    for r in primary:
        L.append(f"- `{r['key']}` @{r['check_offset']}: {json.dumps(r['check_quote'], ensure_ascii=False)}")
    L += ["", "## Supplementary: all other frozen label rows (beyond APPROVAL.md §5 scope)", "",
          f"Check matches label {summary['supplementary_check_matches_label']}; G5 consistent with label "
          f"{summary['supplementary_g5_consistent_with_label']}. Mismatches:", ""]
    for r in supplementary:
        if not r["check_matches_label"] or not r["g5_consistent_with_label"]:
            L.append(f"- `{r['key']}` label {r['frozen_label']}, check {r['check_assessment']}, G5 {r['g5']}; "
                     f"check quote {json.dumps(r['check_quote'], ensure_ascii=False)}")
    (out / "CONTROLLED-FAILURE.md").write_text("\n".join(L) + "\n")
    print(f"wrote {out_rel}/ ; prediction {verdict}")
    return 0


def child_execute(root, packet_rel, at, start) -> int:
    while time.time() < start:
        time.sleep(0.001)
    r = execute(Path(root), packet_rel, FixedClock(at))
    print(json.dumps({"pid": os.getpid(), "decision": r["decision"], "reason_codes": sorted({x["code"] for x in r["reasons"]}),
                      "written": r.get("written"), "stages": r.get("stages")}))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m agent.gate.evaluate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("write-manifest")
    sub.add_parser("run")
    sub.add_parser("controlled-failure")
    c = sub.add_parser("child-execute")
    c.add_argument("--packet", required=True)
    c.add_argument("--at", required=True)
    c.add_argument("--start", type=float, required=True)
    args = ap.parse_args(argv)
    root = PROJECT_DIR
    if args.cmd == "write-manifest":
        return write_manifest(root)
    if args.cmd == "run":
        return run(root)
    if args.cmd == "controlled-failure":
        return controlled_failure(root)
    return child_execute(root, args.packet, args.at, args.start)


if __name__ == "__main__":
    sys.exit(main())
