"""Controlled failure PM-2 (packet/pre-mortem.md): a consistently tampered capture. DELIBERATELY PLANTED, in a
temporary copy only; the repository's raw files are never touched. Every decision presented is SYNTHETIC.

  python3 -m js5 failure2 [--out evidence/controlled_failure_2/formal]
"""
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .canon import dump, fingerprint
from .gate import gate
from .inputs import ROOT, allow_list, read_json

NOW = "2026-12-10T15:00:00Z"
S50 = "ashby:notion:85947779-6b87-466a-98bc-30a640448c28"
NOTION = "raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz"


def make_tampered_copy():
    # The whole folder is copied (minus caches and earlier outputs): a partial copy would make every manifest entry it
    # left out look MISSING (found by reading this code before the first run; FRICTIONAL entry 20).
    tmp = Path(tempfile.mkdtemp(prefix="js5-pm2-")) / "copy"
    shutil.copytree(ROOT, tmp, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "PAUSED", "out", "build"))
    p = tmp / NOTION
    data = json.loads(gzip.decompress(p.read_bytes()))
    job = data["jobs"][24]
    assert job["id"] == S50.rsplit(":", 1)[1]
    before = {"workplaceType": job["workplaceType"], "#LI-Onsite in descriptionHtml": "#LI-Onsite" in job["descriptionHtml"],
              "#LI-Onsite in descriptionPlain": "#LI-Onsite" in job["descriptionPlain"]}
    job["workplaceType"] = "Remote"
    job["descriptionHtml"] = job["descriptionHtml"].replace("#LI-Onsite", "")
    job["descriptionPlain"] = job["descriptionPlain"].replace("#LI-Onsite", "")
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    p.write_bytes(gzip.compress(body, mtime=0))
    side = Path(str(p) + ".meta.json")
    meta = json.loads(side.read_text())
    meta["body_sha256"] = hashlib.sha256(body).hexdigest()
    side.write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    after = {"workplaceType": job["workplaceType"], "#LI-Onsite in descriptionHtml": "#LI-Onsite" in job["descriptionHtml"],
             "#LI-Onsite in descriptionPlain": "#LI-Onsite" in job["descriptionPlain"]}
    return tmp, {"file": NOTION, "pointer": "/jobs/24", "before": before, "after": after,
                 "sidecar_body_sha256_now": meta["body_sha256"]}


def stage_before(tmp, out):
    from .run import do_run
    reg = read_json(ROOT, "eval/synthetic_reviewers.json")
    _, p, fp, rep = do_run(root=tmp, out_dir=out / "tampered_run", rules="S1.1", provenance_check=False)  # pre-fix behaviour
    s50 = next((it for it in p["covered"] if it["key"] == S50), None)
    d = {"schema": "js5-decision/1", "decision_id": "D-SYNTH-PM2", "proposal_fingerprint": fp, "outcome": "approve",
         "reviewer": "synthetic-reviewer-1", "reviewer_kind": "synthetic", "decided_utc": "2026-12-10T14:00:00Z",
         "covers": list(p["decision_covers"]), "reason": "SYNTHETIC approval for the PM-2 demonstration",
         "recorded_by": "js5.failure2 (synthetic; not Aditya)"}
    (out / "D-SYNTH-PM2.json").write_text(dump(d))
    g = gate(p, d, NOW, check_report=rep, registry=reg, allow_list=allow_list(tmp), root=tmp, production=False, provenance_check=False)
    man = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/verify_manifest.py"), str(tmp)], capture_output=True, text=True)
    (out / "verify_manifest_stdout.txt").write_text(man.stdout)
    bad = [l.split()[1] for l in man.stdout.splitlines()[1:] if l.strip()]
    return {
        "Q-a": {"covers": p["decision_covers"], "s50_workplace": next(c["value"] for c in s50["claims"] if c["field"] == "workplace") if s50 else None,
                "fingerprint": fp,
                "holds": s50 is not None and p["decision_covers"] == [S50, "greenhouse:figma:6233043004", "greenhouse:figma:5551532004"]
                and next(c["value"] for c in s50["claims"] if c["field"] == "workplace") == "remote in the US (stated)"},
        "Q-b": {"check_status": rep["status"], "summary": rep["summary"],
                "capture_row": next(r for r in rep["results"] if r["item"] == NOTION)["verdict"], "holds": rep["status"] != "FAIL"},
        "Q-c": {"status": g["status"], "failed": g["failed"], "holds": g["status"] == "APPROVED"},
        "Q-d": {"exit": man.returncode, "not_ok": bad,
                "holds": sorted(bad) == sorted([NOTION, NOTION + ".meta.json"])},
    }


def stage_after(tmp, out):
    """The same tamper, with the PM-2 fix in force (the default): Q-e."""
    from .inputs import ScopeError
    from .run import do_run
    try:
        do_run(root=tmp, out_dir=out / "after_fix_run", rules="S1.1")
        refused = None
    except ScopeError as e:
        refused = str(e)
    p = json.loads((out / "tampered_run" / "proposal.json").read_text())
    d = json.loads((out / "D-SYNTH-PM2.json").read_text())
    rep = json.loads((out / "tampered_run" / "check.json").read_text())
    g = gate(p, d, NOW, check_report=rep, registry=read_json(ROOT, "eval/synthetic_reviewers.json"), allow_list=allow_list(tmp),
             root=tmp, production=False)
    # untampered inputs, the real folder: the reviewed and corrected proposals are unchanged
    _, p1, fp1, _ = do_run(root=ROOT, out_dir=out / "untampered_S1", rules="S1")
    _, p2, fp2, _ = do_run(root=ROOT, out_dir=out / "untampered_S1.1", rules="S1.1")
    same = {"S1": (out / "untampered_S1/proposal.json").read_bytes() == (ROOT / "out/runs/production/proposal.json").read_bytes(),
            "S1.1": (out / "untampered_S1.1/proposal.json").read_bytes() == (ROOT / "out/runs/corrected/proposal.json").read_bytes()}
    shutil.rmtree(out / "untampered_S1")
    shutil.rmtree(out / "untampered_S1.1")
    obs = ROOT / "evidence/controlled_failure_2/before_fix_observed"
    # T4: every file of the before-fix state except RESULT.json/stdout.txt (which also hold the after-fix part), plus the
    # before-fix section of RESULT.json itself; a missing record counts as NOT reproduced
    names = sorted(str(f.relative_to(obs)) for f in obs.rglob("*") if f.is_file() and f.name not in ("RESULT.json", "stdout.txt")) \
        if obs.exists() else []
    rerun_same = bool(names) and all((out / n).read_bytes() == (obs / n).read_bytes() for n in names)
    # T3: the PM-1 replay, run into a temporary folder and compared file by file with the committed PM-1 record
    from . import failure as _pm1
    pm1_tmp = Path(tempfile.mkdtemp(prefix="js5-pm1-")) / "formal"
    _pm1.run(out=pm1_tmp)
    pm1_dir = ROOT / "evidence/controlled_failure/formal"
    pm1_files = sorted(str(f.relative_to(pm1_dir)) for f in pm1_dir.rglob("*") if f.is_file() and f.name != "stdout.txt")
    pm1_same = all((pm1_tmp / n).is_file() and (pm1_tmp / n).read_bytes() == (pm1_dir / n).read_bytes() for n in pm1_files)
    shutil.rmtree(pm1_tmp.parent)
    return {"run_refused": refused, "gate_on_saved_tampered_proposal": g["status"], "gate_failed": g["failed"],
            "untampered_fingerprints": {"S1": fp1, "S1.1": fp2}, "untampered_byte_identical": same,
            "before_fix_state_reproduced_byte_for_byte": rerun_same, "before_fix_files_compared": len(names),
            "pm1_replay_identical": pm1_same, "pm1_files_compared": len(pm1_files),
            "holds": refused is not None and "MANIFEST" in refused and g["status"] == "SCOPE_INVALID" and all(same.values())
            and rerun_same and pm1_same}


def _safe_out(out):
    """T7 (PM-2 technical review): this command deletes and rebuilds its output folder, so the folder must be inside
    this project's evidence/ or inside the system temporary directory, and never the project itself."""
    import tempfile
    o = Path(out).resolve()
    ok = (o.is_relative_to((ROOT / "evidence").resolve()) and o != (ROOT / "evidence").resolve()) or \
        o.is_relative_to(Path(tempfile.gettempdir()).resolve())
    if not ok:
        raise SystemExit(f"refused: --out {out} is not inside evidence/ or a temporary directory")
    return o


def run(out=None):
    out = _safe_out(out or ROOT / "evidence" / "controlled_failure_2" / "formal")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    tmp, tamper = make_tampered_copy()
    try:
        res = {"label": "DELIBERATELY PLANTED controlled failure PM-2 (consistent capture tamper, temporary copy only); decisions SYNTHETIC",
               "tamper": tamper, "before_fix": stage_before(tmp, out)}
        res["Q-e (after the fix)"] = stage_after(tmp, out)
    finally:
        shutil.rmtree(tmp.parent)
    (out / "RESULT.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    return res


def main(argv):
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    r = run(out)
    lines = [r["label"], f"tamper: {json.dumps(r['tamper'], ensure_ascii=False)}"]
    for k, v in list(r["before_fix"].items()) + [("Q-e", r["Q-e (after the fix)"])]:
        brief = {kk: vv for kk, vv in v.items() if kk not in ("failed", "gate_failed")}
        lines.append(f"{k}: prediction {'HELD' if v['holds'] else 'DID NOT HOLD'}  {json.dumps(brief, ensure_ascii=False)}")
    text = "\n".join(lines) + "\n"
    Path(out or ROOT / "evidence" / "controlled_failure_2" / "formal").joinpath("stdout.txt").write_text(text)
    sys.stdout.write(text)
    return 0
