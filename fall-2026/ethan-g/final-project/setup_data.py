"""A fresh clone's data: download the public months, rebuild every data file, and check each one against its hash.

  .venv/bin/python setup_data.py

The data is never committed (CONTRACT.md section 15); its hashes are. This rebuilds, from the public NYC TLC months:
  1. data/clean.parquet                      yellow September 2026, version 1's development copy (get_data.py)
  2. data/green/clean.parquet                green September 2026, version 1's green development copy (get_green.py)
  3. data/controlled-failure/clean.parquet   the controlled failure's copy (datasentry/controlled.py)
  4. data/heldout/<set>/                     version 1's three frozen sets (freeze_heldout.py)
  5. data/v2/                                version 2's development copies (build_v2.py)
  6. data/heldout-v2/<set>/                  version 2's three frozen sets (build_v2.py)
  7. runs/<run>/exam/planted-<seed>/        each approved run's planted development copies, which its approval is
                                             bound to (planted again from the run's committed plan with exam.plant)
and compares every file's sha256 with results/2026-12-17-dev/data.json, results/2026-12-17-green-dev/data.json,
eval/controlled-failure/clean-copy.json, heldout/MANIFEST.json, results/2026-12-18-v2-data/data.json and
heldout/MANIFEST-v2.json, and each approved run's copies with approved/<run>/approval.json. It never writes a manifest or a record, so it freezes nothing: freeze_heldout.py and
build_v2.py refuse to run once their manifest exists, and this is how a fresh clone gets the same files instead.
Anything already built and matching is left alone. Six months are downloaded (about 270 MB) the first time.
Exit code 0 only if every file matches.
"""
import hashlib
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _raw_in_set(folder, key):
    """Manifests name a set's downloaded month raw/<file>; the scripts keep it at <set>/<file>."""
    return folder / key[4:] if key.startswith("raw/") and not (folder / key).exists() else folder / key


def compare(folder, want):
    """The files under folder that are missing or differ from their sha256 ([] = all match)."""
    folder = Path(folder)
    return sorted(k for k, v in want.items() if not _raw_in_set(folder, k).is_file()
                  or sha256(_raw_in_set(folder, k)) != v)


def ensure(name, folder, want, build, out=print):
    if not compare(folder, want):
        out(f"ok    {name} (already built, every file matches)")
        return True
    build()
    bad = compare(folder, want)
    out(f"ok    {name}" if not bad else f"FAIL  {name}: differs from its record: {', '.join(bad)}")
    return not bad


def _download(url, path):
    path = Path(path)
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url}")
    try:
        urllib.request.urlretrieve(url, path)
    except Exception as e:
        path.unlink(missing_ok=True)
        sys.exit(f"the download failed ({type(e).__name__}: {e}). Download {url} by hand into {path.parent}/ and run "
                 f"this again.")


def _json(rel):
    return json.loads((HERE / rel).read_text())


def approved_planted():
    """(run folder, seed, {file: sha256}) for each planted development copy an approval is bound to."""
    for a in sorted((HERE / "approved").glob("*/approval.json")):
        approval = json.loads(a.read_text())
        run_dir = HERE / "runs" / approval["run_id"]
        for key, want in sorted(approval["bound_to"]["data"].items()):
            if key.startswith("dev_planted_"):
                yield run_dir, int(key[len("dev_planted_"):]), want


def plant_copies(run_dir, seed, folder):
    """Plant the run's committed plan into the run's development copy, with the code the run used (exam.plant), and
    copy into `folder` every file not already there. A file already there (the committed answer key) is never
    replaced, so a difference is reported by compare(), not hidden."""
    import shutil

    import pandas as pd

    from datasentry import exam
    run_dir, folder = Path(run_dir), Path(folder)
    state = json.loads((run_dir / "state.json").read_text())
    plan = json.loads((run_dir / "exam" / "plan.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        exam.plant(pd.read_parquet(HERE / state["dev_clean"]), plan, seed, Path(tmp))
        folder.mkdir(parents=True, exist_ok=True)
        for f in sorted(Path(tmp).iterdir()):
            if not (folder / f.name).exists():
                shutil.copyfile(f, folder / f.name)


def run(out=print):
    import build_v2
    import freeze_heldout
    import get_data
    import get_green
    from datasentry import controlled

    data, ok = HERE / "data", []
    dev = _json("results/2026-12-17-dev/data.json")
    ok.append(ensure("yellow September 2026, version 1 development copy", data,
                     {"raw/" + get_data.RAW.name: dev["raw_sha256"], "clean.parquet": dev["clean_sha256"]},
                     lambda: get_data.main(tempfile.mkdtemp()), out))
    green = _json("results/2026-12-17-green-dev/data.json")
    ok.append(ensure("green September 2026, version 1 development copy", data,
                     {"raw/" + get_green.RAW.name: green["raw_sha256"], "green/clean.parquet": green["clean_sha256"]},
                     lambda: (_download(get_green.URL, get_green.RAW), get_green.make()), out))
    cf = _json("eval/controlled-failure/clean-copy.json")
    ok.append(ensure("the controlled failure's copy", data,
                     {"controlled-failure/clean.parquet": cf["controlled_clean_sha256"]}, controlled.make, out))
    v1 = {s["name"]: s["sha256"] for s in _json("heldout/MANIFEST.json")["sets"]}
    for s in freeze_heldout.SETS:
        ok.append(ensure(f"version 1 frozen set {s['name']}", freeze_heldout.OUT / s["name"], v1[s["name"]],
                         lambda s=s: freeze_heldout.freeze(s), out))
    for c in _json("results/2026-12-18-v2-data/data.json")["copies"]:
        spec = next(x for x in build_v2.DEV if x["table"] == c["table"])
        ok.append(ensure(f"version 2 {c['table']} development copy", HERE, {c["clean_file"]: c["clean_sha256"]},
                         lambda spec=spec: build_v2.build_dev(spec, spec["raw"], spec["out"]), out))
    v2 = {s["name"]: s["sha256"] for s in _json("heldout/MANIFEST-v2.json")["sets"]}
    for s in build_v2.SETS:
        ok.append(ensure(f"version 2 frozen set {s['name']}", build_v2.OUT / s["name"], v2[s["name"]],
                         lambda s=s: build_v2.build_set(s, build_v2._raw_for(s), build_v2.OUT), out))
    for run_dir, seed, want in approved_planted():
        folder = run_dir / "exam" / f"planted-{seed}"
        ok.append(ensure(f"approved run {run_dir.name}, planted copies for seed {seed}", folder, want,
                         lambda r=run_dir, s=seed, f=folder: plant_copies(r, s, f), out))
    out(f"\n{sum(ok)} of {len(ok)} match their recorded hashes" + ("" if all(ok) else "; see FAIL above"))
    return all(ok)


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
