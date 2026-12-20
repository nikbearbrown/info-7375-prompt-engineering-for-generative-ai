"""PLAN v1.1 §10.4 / v1.3 §12.3: replay pending deltas (saved after a second StaleWrite in S9) before S2 reads memory.
Each state/pending/<run>.json is a list of observations; it is merged through the revision rule (one retry), then
moved to state/pending/replayed/. A file that cannot be written twice in a row is left in place for the next run."""
import json, shutil
from pathlib import Path
from js4.merge import merge
from js4.memory import StaleWrite


def replay(store, pending_dir, writer):
    pending_dir = Path(pending_dir); done = []
    if not pending_dir.is_dir(): return done
    for f in sorted(pending_dir.glob("*.json")):
        observations = json.loads(f.read_text())
        for _ in (1, 2):
            snap = store.read()
            try: store.write(merge(snap.data, observations), snap.version, f"{writer} (replay {f.name})")
            except StaleWrite: continue
            (pending_dir / "replayed").mkdir(exist_ok=True)
            shutil.move(str(f), str(pending_dir / "replayed" / f.name)); done.append(f.name); break
    return done
