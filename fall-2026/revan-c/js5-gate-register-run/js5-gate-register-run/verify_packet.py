"""Check the saved JS5 evidence offline without importing the gate or reading owner logs."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
F1 = ROOT / "runs/f1/2026-12-13T03-58-09Z"
PROBES = ROOT / "runs/probes/2026-12-13T04-04-47Z"


def require(ok, name):
    if not ok:
        raise SystemExit("FAILED " + name)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(obj):
    return sha(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def main():
    for line in (ROOT / "before-v2.sha256").read_text().splitlines():
        pin, name = line.split(maxsplit=1)
        require(sha((ROOT / name).read_bytes()) == pin, name)
    pins = {name: pin for pin, name in (line.split(maxsplit=1) for line in
            (ROOT / "inputs.sha256").read_text().splitlines())}
    snapshot = ROOT / "snapshot.jsonl"
    require(sha(snapshot.read_bytes()) == pins[snapshot.name], "snapshot")
    rows = lines(snapshot)
    require(len({r["id"] for r in rows}) == len(rows) == 243, "unique IDs")
    present = [r for r in rows if r["status"] == "present_at_fetch"]
    kept = [r for r in present if r["fate"] == "kept"]
    queue = [r for r in kept if r["auth"] != "not_eligible_for_sponsorship"]
    require((len(present), len(kept), len(queue)) == (183, 4, 2), "present counts")
    require(sum(r["fate"] != "kept" for r in rows) == 238, "inherited rejects")
    report = json.loads((PROBES / "report.json").read_bytes())
    history = report["historical"]
    require(history["counts"] == dict(evaluated=243, present=183, skipped=241,
            present_skipped=181, reasons=dict(absent=1, below_threshold=1,
            hard_rule_reject=237, sponsorship=2)), "reported counts")
    print("C1-C2 | 179 inherited + 2 sponsorship = 181/183 present. All rows 241/243.")
    labels = json.loads((ROOT / "seeded_review.json").read_bytes())
    fixtures = lines(ROOT / "seeded.jsonl")
    probes = report["probes"]
    require([p["screened_row"] for p in probes] == fixtures == lines(PROBES / "all_six.jsonl"),
            "fixture agreement")
    misses = []
    for p in probes:
        key = p["id"]
        require(labels[key]["description"] == p["description_hidden_from_screening"],
                "description " + key)
        if (p["observed"] == "queue") != (labels[key]["expected"] == "queue"):
            misses.append(key)
    require(misses == ["seeded:S4", "seeded:S6"] and len(probes) == 6, "seeded misses")
    require(sum(p["observed"] == "queue" for p in probes) == 3, "seeded queue")
    print("C3 | 3/6 skipped. 4/6 labels matched. S4 and S6 falsely queued.")
    clean = (F1 / "clean_proposal.json").read_bytes()
    require(clean == (F1 / "rebuilt_proposal.json").read_bytes(), "rebuild bytes")
    proposal = json.loads(clean)
    earlier = json.loads((F1.parent / "2026-12-13T03-18-30Z/rebuilt_proposal.json").read_bytes())
    old_hash = earlier["policy"]["sha256"]
    earlier["policy"]["sha256"] = proposal["policy"]["sha256"]
    require(earlier == proposal and old_hash != proposal["policy"]["sha256"], "earlier policy")
    require(proposal["sources"] == pins and proposal["counts"] == history["counts"], "pins and counts")
    require(proposal["policy"]["sha256"] == sha((ROOT / "APPROVAL.md").read_bytes()), "policy")
    cards = proposal["items"]
    require([card["id"] for card in cards] == sorted(r["id"] for r in queue), "card IDs")
    for card in cards:
        row = next(r for r in queue if r["id"] == card["id"])
        require(all(card[k] == v for k, v in row.items()), "card " + card["id"])
    stored = json.loads((F1 / "report.json").read_bytes())
    fp = fingerprint(proposal)
    require(fp == report["historical_fingerprint"] == stored["fingerprints"]["rebuilt"]
            == stored["fingerprints"]["clean"], "fingerprint")
    require(fp in (F1 / "RECOVERY_REVIEW.md").read_text() and fp in
            (ROOT / "ARTIFACT.md").read_text(), "reported digest")
    altered = json.loads((F1 / "altered_proposal.json").read_bytes())
    changed = fingerprint(altered)
    require(changed != fp and changed == stored["fingerprints"]["altered"], "altered digest")
    require(altered["items"][0]["title"] == "Senior Software Engineer", "planted title")
    altered["items"][0]["title"] = cards[0]["title"]
    require(altered == proposal, "single edit")
    trials = lines(F1 / "simulated.jsonl")
    require(len(trials) == 4 and all(t["mode"] == "simulation" for t in trials), "simulation labels")
    for t, supplied, reasons in zip(trials[2:], [fp, changed],
            [{"source_title_mismatch", "fingerprint_mismatch"}, {"source_title_mismatch"}]):
        require(t["fingerprint"] == changed and t["supplied_digest"] == supplied and
                t["outcome"] == "refused" and set(t["reasons"]) == reasons, "F1 refusal")
    print("C4-C6 | Two cards match the snapshot. F1 refusals and rebuild agree.")
    print("SHA-256", fp)
    with (ROOT / "CLAIMS.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["status"] == "unsupported":
                require(row["disposition"] == "removed", row["id"])
                continue
            require(row["record"] and all((ROOT / name).is_file()
                    for name in row["record"].split("|")), row["id"])
    print("Claim targets exist. Original JS4 sources and private owner action are outside this check.")


if __name__ == "__main__":
    main()
