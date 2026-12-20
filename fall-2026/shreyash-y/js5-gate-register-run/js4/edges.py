"""The handoff conditions on the edges (PLAN.md section 5). Each one reads only saved files and returns
a list of problems (empty: the condition holds). A stranger runs one with

  python3 -m js4 edge runs/<run> <E2|E3|...|E9> --watcher <A|B>

The runner calls the same functions between steps."""
import hashlib
import json
import pathlib

from jsagent import check as js2check
from js3 import corpus, filtering
from js4 import lookup, sourcetext, store



def _w(run_dir, wid):
    return pathlib.Path(run_dir) / wid


def _load(p):
    return json.loads(pathlib.Path(p).read_text())


def _memory(run_dir, wid, project):
    return pathlib.Path(project) / _load(_w(run_dir, wid) / "notes-read.json").get("memory", "runs/memory")


def _notes_file(project, n, run_dir=None, wid=None):
    root = _memory(run_dir, wid, project) if run_dir is not None else pathlib.Path(project) / "runs" / "memory"
    return root / f"notes-v{n:04d}.json"


def _plan_watcher(project, wid):
    from js4 import plan
    return plan.parse((pathlib.Path(project) / "PLAN.md").read_text())["watchers"][wid]


def E2(run_dir, wid, project):
    nr = _load(_w(run_dir, wid) / "notes-read.json")
    f = _notes_file(project, nr["version"], run_dir, wid)
    out = []
    if hashlib.sha256(f.read_bytes()).hexdigest() != nr["sha256"]:
        out.append(f"{f.name} does not hash to the sha256 the watcher read")
    s = store.Store(_memory(run_dir, wid, project), runs_root=pathlib.Path(project) / "runs")
    out += s.verify()
    return out


def E3(run_dir, wid, project):
    run_dir = pathlib.Path(run_dir)
    loop_dir = _w(run_dir, wid) / "collect" / f"{run_dir.name}-{wid}"
    return js2check.check_run(loop_dir, project)


def E4(run_dir, wid, project):
    """Recount new and not-listed from the raw bytes with JS2's check parser, against the notes version
    the watcher read (loaded straight from its file), and compare with observations.json."""
    obs = _load(_w(run_dir, wid) / "observations.json")
    nr = _load(_w(run_dir, wid) / "notes-read.json")
    notes = _load(_notes_file(project, nr["version"], run_dir, wid))
    out = []
    for token, o in obs.items():
        if o["status"] != "ok":
            if o.get("new") or o.get("not_listed"):
                out.append(f"{token}: status {o['status']} but new/not-listed entries were recorded")
            continue
        ids = js2check.raw_ids(o["ats"], json.loads((pathlib.Path(project) / o["raw_file"]).read_bytes()))
        known = {r["id"]: r for r in notes["postings"].values() if r["board"] == token}
        if set(o["listed"]) != ids:
            out.append(f"{token}: listed has {len(o['listed'])} ids, the raw bytes have {len(ids)}")
        if set(o["new"]) != ids - set(known):
            out.append(f"{token}: new {len(o['new'])}, the recount gives {len(ids - set(known))}")
        exp_nl = {i for i, r in known.items() if i not in ids and r["status"]["value"] != "gone"}
        if {x["id"] for x in o["not_listed"]} != exp_nl:
            out.append(f"{token}: not-listed {len(o['not_listed'])}, the recount gives {len(exp_nl)}")
    return out


def E5(run_dir, wid, project):
    """Every kept posting's quotes, re-checked against the saved bytes: JS3's verify_quotes on a fresh parse
    of the raw job, and each content quote looked up in js4/sourcetext's own decoding. The filter's own
    quote_problems field is not trusted (review of ee1ce0b, finding 7). Reads P2's summary, not P3's output,
    because P4 runs before P3 in the plan's order."""
    run_dir = pathlib.Path(run_dir)
    summary = _load(_w(run_dir, wid) / "collect" / f"{run_dir.name}-{wid}" / "summary.json")
    raws = {b["token"]: (b["ats"], (pathlib.Path(project) / b["raw_files"][-1]).read_bytes())
            for b in summary["boards"] if b["status"] == "ok"}
    out = []
    for line in (_w(run_dir, wid) / "filter.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["verdict"] != "Relevant":
            continue
        if r["board"] not in raws:
            out.append(f"{r['key']}: kept, but its board has no successful response in this run")
            continue
        ats, raw = raws[r["board"]]
        job = sourcetext.find(ats, raw, r["id"])
        if job is None:
            out.append(f"{r['key']}: kept but not in today's saved list")
            continue
        out += [f"{r['key']}: {p}" for p in filtering.verify_quotes(r, corpus.parse_job(ats, r["board"], job))]
        text = sourcetext.text(ats, job)
        for rule in r["rules"]:
            for e in rule["evidence"]:
                if e["field"] == "content" and not sourcetext.contains(text, e["quote"]):
                    out.append(f"{r['key']}: rule {rule['n']} quote {e['quote'][:60]!r} is not in the decoded posting")
    return out


def E6(run_dir, wid, project):
    out = []
    for c in _load(_w(run_dir, wid) / "claims.json"):
        for k in ("id", "posting", "type", "route"):
            if not c.get(k):
                out.append(f"{c.get('id')}: no {k}")
        if "value" not in c:
            out.append(f"{c.get('id')}: no value")
        quotes_ok = bool(c.get("quotes")) and all(q.get("field") and q.get("quote") for q in c["quotes"])
        if not quotes_ok and not c.get("searched_terms"):
            out.append(f"{c.get('id')}: neither a quote with its field nor the searched terms")
    return out


def E7(run_dir, wid, project):
    out, n = [], 0
    for line in (_w(run_dir, wid) / "lookups.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        n += 1
        l = json.loads(line)
        try:
            lookup.check("GET", l["url"])
        except Exception as e:  # noqa: BLE001 - any refusal is a finding
            out.append(f"lookup {l['n']}: {e}")
        if l.get("status") is None:
            # A request that got no answer has no status or body; it must say why (PLAN.md v2.2, E7).
            if not l.get("error"):
                out.append(f"lookup {l['n']}: no status, no body and no error")
        elif not (l.get("body_file") and l.get("sha256")):
            out.append(f"lookup {l['n']}: a status without a saved body and its sha256")
        else:
            b = (pathlib.Path(project) / l["body_file"]).read_bytes()
            if hashlib.sha256(b).hexdigest() != l["sha256"]:
                out.append(f"lookup {l['n']}: the saved body does not match its sha256")
        if not l.get("asked_at"):
            out.append(f"lookup {l['n']}: no time")
    cap = _plan_watcher(project, wid)["budget"]["max_lookups"]
    if n > cap:
        out.append(f"{n} lookups, the budget is {cap}")
    return out


def E8(run_dir, wid, project):
    claims = _load(_w(run_dir, wid) / "claims.json")
    results = _load(_w(run_dir, wid) / "verified.json")
    out = []
    by = {}
    for r in results:
        by.setdefault(r["claim"], []).append(r)
    for c in claims:
        rs = by.get(c["id"], [])
        if len(rs) != 1:
            out.append(f"{c['id']}: {len(rs)} results")
            continue
        r = rs[0]
        if r["result"] not in ("verified", "failed", "not-checked"):
            out.append(f"{c['id']}: result {r['result']!r}")
        if not r.get("check"):
            out.append(f"{c['id']}: no check named")
        if r["result"] == "verified" and r["check"] == c["route"]:
            out.append(f"{c['id']}: verified by its own producing route")
    return out


def E9(run_dir, wid, project):
    w = _w(run_dir, wid)
    out_rec = _load(w / "write.json")
    if out_rec.get("version") is None:
        return []
    k = out_rec["version"]
    v = _load(_notes_file(project, k, run_dir, wid))
    out = []
    read = _load(w / "notes-read.json")["version"]
    parent = v["parent_version"]
    # The parent must be the version the watcher read, or (after P8b) a newer one that its own rejected
    # attempt names. write.json alone is not trusted (review of ee1ce0b, finding 2).
    stale = [json.loads(p.read_text()) for p in (_memory(run_dir, wid, project) / "attempts").glob("*-rejected-stale.json")]
    reread_ok = any(a.get("writer") == wid and a.get("run") == pathlib.Path(run_dir).name and a.get("base") == read
                    and parent >= a.get("existing", -1) for a in stale)
    if parent != read and not reread_ok:
        out.append(f"v{k:04d}: parent_version {parent}, but the watcher read v{read:04d} and no stale-write record explains it")
    parent_file = _notes_file(project, parent, run_dir, wid)
    if hashlib.sha256(parent_file.read_bytes()).hexdigest() != v["parent_sha256"]:
        out.append(f"v{k:04d}: parent_sha256 does not match v{parent:04d}")
    silent, lost = store.undeclared(json.loads(parent_file.read_text()), v)
    if silent:
        out.append(f"v{k:04d}: {len(silent)} facts differ from its parent without being in its changed list, e.g. {silent[:3]}")
    if lost:
        out.append(f"v{k:04d}: drops {len(lost)} of its parent's source labels")
    owned = {b for b in _plan_watcher(project, wid)["boards"]}
    boards = json.loads((pathlib.Path(project) / "boards.json").read_text())["boards"]
    owned_tokens = {b["token"] for b in boards if b["name"] in owned}
    for key in v["changed"]:
        section, name = key.split("/", 1)
        board = name if section == "boards" else store.board_of(name)
        if board not in owned_tokens:
            out.append(f"v{k:04d}: changed {key}, which is not watcher {wid}'s")
    out += store.content_problems(v, f"v{k:04d}")
    if v["mode"] == "SEEDED":
        recorded = {}
        info = _load(w / "run-info.json")
        trace = json.loads((pathlib.Path(project) / info["replay"]).read_text())["_original_trace"]
        for line in (pathlib.Path(project) / trace).read_text().splitlines():
            e = json.loads(line)
            if e["event"] == "response":
                recorded[e["sha256"]] = e["at"]
        for sid, lab in v["sources"].items():
            if lab.get("watcher") == wid and lab.get("run") == pathlib.Path(run_dir).name and lab["kind"] == "list":
                if recorded.get(lab["sha256"]) != lab["observed_at"]:
                    out.append(f"{sid}: SEEDED observed_at {lab['observed_at']} is not the original trace's "
                               f"{recorded.get(lab['sha256'])}")
    return out


ALL = {"E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7, "E8": E8, "E9": E9}
