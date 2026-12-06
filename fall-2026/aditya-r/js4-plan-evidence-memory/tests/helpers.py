"""Constructed captures for tests. Every file written here is labeled SYNTHETIC in its sidecar."""
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REAL = {
    "oct30_dbx": "raw/js1_20261030T213823Z_greenhouse_databricks.json.gz",
    "nov10_dbx": "raw/js2_20261110T232115022Z_01_greenhouse_databricks_a1.json.gz",
    "nov10_figma": "raw/js2_20261110T232115022Z_02_greenhouse_figma_a1.json.gz",
    "nov10_notion": "raw/js2_20261110T232115022Z_03_ashby_notion_a1.json.gz",
    "nov10_404": "raw/js2_20261110T232115022Z_04_greenhouse_js2-no-such-board-zzz_a1.json.gz",
}
S50 = "ashby:notion:85947779-6b87-466a-98bc-30a640448c28"


def write_capture(root, rel, body_obj, *, provider, board, observed_utc, status=200):
    root = Path(root)
    body = json.dumps(body_obj).encode()
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(body, mtime=0))
    meta = {"file": rel, "provider": provider, "board": board, "observed_utc": observed_utc, "status": status,
            "body_sha256": hashlib.sha256(body).hexdigest(), "origin": "SYNTHETIC (constructed for a test)"}
    (root / (rel + ".meta.json")).write_text(json.dumps(meta))
    return rel


def gh_job(i, title="Software Engineer", first_published="2026-01-01T00:00:00-05:00", location="Boston, MA",
           content="&lt;p&gt;Build things.&lt;/p&gt;"):
    return {"id": i, "title": title, "first_published": first_published, "updated_at": first_published,
            "location": {"name": location}, "content": content, "absolute_url": f"https://example.invalid/{i}"}


def gh_capture(root, name, ids, observed_utc, *, board="testboard", meta_total="match", jobs=None):
    jobs = jobs if jobs is not None else [gh_job(i) for i in ids]
    body = {"jobs": jobs}
    if meta_total == "match":
        body["meta"] = {"total": len(jobs)}
    elif meta_total is not None:
        body["meta"] = {"total": meta_total}
    return write_capture(root, f"synthetic/{name}.json.gz", body, provider="greenhouse", board=board,
                         observed_utc=observed_utc)


def ashby_job(jid, title="Software Engineer", **kw):
    job = {"id": jid, "title": title, "location": "Boston, MA", "isRemote": False, "workplaceType": "OnSite",
           "isListed": True, "publishedAt": "2026-01-01T00:00:00.000+00:00", "secondaryLocations": [],
           "descriptionHtml": "<p>Build things.</p>", "jobUrl": f"https://example.invalid/{jid}"}
    job.update(kw)
    return job


def ashby_capture(root, name, ids, observed_utc, *, board="testashby", jobs=None):
    jobs = jobs if jobs is not None else [ashby_job(i) for i in ids]
    return write_capture(root, f"synthetic/{name}.json.gz", {"apiVersion": "1", "jobs": jobs}, provider="ashby",
                         board=board, observed_utc=observed_utc)
