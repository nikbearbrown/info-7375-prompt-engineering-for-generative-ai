"""Contract-first tests. No real reviewer, live requests or supervised runs."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from importlib import import_module
import ast
import json
import shutil

import pytest

ROOT = Path(__file__).resolve().parent
OPEN = "2026-12-12T05:00:00Z"
NOW = "2026-12-12T12:00:00Z"
END = "2026-12-14T05:00:00Z"
ROWS = (ROOT / "seeded.jsonl").read_bytes().splitlines(keepends=True)
LABELS = json.loads((ROOT / "seeded_review.json").read_bytes())
SNAP = ROOT / "snapshot.jsonl"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def expected_hash(obj):
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def pins(name):
    return {path: value for value, path in
            (line.split(maxsplit=1) for line in (ROOT / name).read_text().splitlines())}


def test_frozen_bytes():
    for manifest in ("before-v2.sha256", "inputs.sha256"):
        for path, expected in pins(manifest).items():
            assert digest(ROOT / path) == expected


def test_historical_baseline():
    rows = [json.loads(line) for line in SNAP.read_bytes().splitlines()]
    assert len(rows) == len({r["id"] for r in rows}) == 243
    assert Counter((r["status"], r["fate"]) for r in rows) == {
        ("present_at_fetch", "hard_rule_reject"): 179,
        ("present_at_fetch", "kept"): 4,
        ("gone_from_listing", "hard_rule_reject"): 58,
        ("gone_from_listing", "below_threshold"): 1,
        ("gone_from_listing", "kept"): 1,
    }


def test_fixture_blind_spots():
    rows = [json.loads(line) for line in ROWS]
    assert len(rows) == len(LABELS) == 6
    assert {r["id"] for r in rows} == set(LABELS)
    assert all("description" not in r and "expected" not in r for r in rows)
    s4, s5, s6 = rows[3:]
    assert dict(s4, id=s5["id"]) == s5
    assert LABELS[s4["id"]]["expected"] != LABELS[s5["id"]]["expected"]
    assert "Colorado" in LABELS[s6["id"]]["description"]
    assert "Colorado" not in str(s6)


@pytest.fixture
def gate():
    return import_module("js5_gate")


@pytest.fixture
def checker():
    return import_module("js5_independent")


def batch(tmp_path, *indices):
    path = tmp_path / "cases.jsonl"
    path.write_bytes(b"".join(ROWS[i-1] for i in indices))
    return path


def simulate(gate, path, response, *, proposal=None, historical=False, **kwargs):
    """Supply trusted input pins independently of the proposal being tested."""
    if proposal is None:
        proposal = gate.build(path, seeded=not historical)
    pin = kwargs.pop("pin", None)
    return gate.simulate(
        proposal, source=path, source_sha256=pin if pin is not None else digest(path),
        response=response, now=kwargs.pop("now", NOW),
        log=kwargs.pop("log", path.parent / "simulated.jsonl"),
        **kwargs,
    )


def test_historical_proposal(gate):
    p = gate.build(SNAP, seeded=False)
    assert p["scope"] == dict(purpose="historical_review",
        boards=["duolingo", "klaviyo", "patchmypc"],
        observed_at="2026-11-29T04:07:22Z", opens_at=OPEN, expires_at=END)
    assert p["sources"] == pins("inputs.sha256")
    assert p["policy"] == dict(version=2, owner="Revan C.", budget=2,
                               sha256=digest(ROOT / "APPROVAL.md"))
    assert [i["id"] for i in p["items"]] == ["klaviyo:8041054003", "klaviyo:8199437003"]
    assert all(i["auth"] == "unknown" and i["caveats"] for i in p["items"])
    assert "3+ years of professional software engineering experience" in gate.render(p)
    assert p["counts"] == dict(evaluated=243, skipped=241, present=183,
        present_skipped=181, reasons=dict(hard_rule_reject=237, below_threshold=1,
                                         absent=1, sponsorship=2))


def test_seeded_scope(gate, tmp_path):
    path = batch(tmp_path, 5, 1)
    p = gate.build(path, seeded=True)
    assert p["scope"] == dict(purpose="seeded_test", boards=["seeded"],
        observed_at=OPEN, opens_at=OPEN, expires_at=END)
    assert p["sources"] == {path.name: digest(path)}
    assert p["policy"]["sha256"] == digest(ROOT / "APPROVAL.md")
    assert gate.fingerprint(p) == expected_hash(p)
    assert gate.fingerprint(dict(reversed(list(p.items())))) == expected_hash(p)
    assert expected_hash(p) in gate.render(p)


@pytest.mark.parametrize("index,reason", list(enumerate(
    ["closed", "location", "sponsorship", "queue", "queue", "queue"], 1)))
def test_probe(gate, tmp_path, index, reason):
    p = gate.build(batch(tmp_path, index), seeded=True)
    assert len(p["items"]) == int(reason == "queue")
    if reason != "queue":
        assert p["counts"]["reasons"] == {reason: 1}
    # A mechanics pass for S4 or S6 is still a false positive against the label.
    label = LABELS[f"seeded:S{index}"]["expected"]
    assert (bool(p["items"]) and label == "skip") == (index in (4, 6))


@pytest.mark.parametrize("edit", [
    {"closed": 1}, {"closed": None}, {"status": "closed"}, {"mode": "hybrid"},
    {"fate": "maybe"}, {"auth": True}, {"id": "klaviyo:1"}, {"title": ""},
    {"place": None}, {"extra": 1}, {"reviewed_phrase": []},
])
def test_invalid_row(gate, tmp_path, edit):
    path = batch(tmp_path, 5)
    path.write_text(json.dumps(dict(json.loads(ROWS[4]), **edit)) + "\n")
    with pytest.raises(ValueError):
        gate.build(path, seeded=True)


@pytest.mark.parametrize("case", ["duplicate-id", "duplicate-key", "missing", "mixed",
                                  "historical-closed", "historical-onsite"])
def test_invalid_batch(gate, tmp_path, case):
    path = batch(tmp_path, 5)
    original = json.loads(SNAP.read_bytes().splitlines()[0])
    if case == "duplicate-id":
        path.write_bytes(ROWS[4] * 2)
    elif case == "duplicate-key":
        path.write_bytes(b'{"title":"duplicate",' + ROWS[4][1:])
    elif case == "missing":
        row = json.loads(ROWS[4])
        del row["closed"]
        path.write_text(json.dumps(row))
    elif case == "mixed":
        path.write_bytes(ROWS[4] + json.dumps(original).encode())
    else:
        original.update({"closed": False} if case.endswith("closed") else {"mode": "onsite"})
        path.write_text(json.dumps(original))
    with pytest.raises(ValueError):
        gate.build(path, seeded=not case.startswith("historical"))


@pytest.mark.parametrize("edit,reason", [
    (dict(place="Boston, MA; New York, NY"), "location"),
    (dict(place="United States", mode=None), "location"),
    (dict(auth="requires_existing_authorization"), "sponsorship"),
    (dict(status="gone_from_listing", closed=True), "absent"),
    (dict(status="gone_from_listing", fate="below_threshold"), "below_threshold"),
    (dict(closed=True, place="Miami, FL"), "closed"),
])
def test_first_reason(gate, tmp_path, edit, reason):
    path = batch(tmp_path, 5)
    path.write_text(json.dumps(dict(json.loads(ROWS[4]), **edit)) + "\n")
    assert gate.build(path, seeded=True)["counts"]["reasons"] == {reason: 1}


@pytest.mark.parametrize("response,outcome", [
    ("no", "refused"), ("flag-mismatch", "refused"), ("flag-conflict", "escalated"),
    ("need-eligibility", "escalated"), ("later", "deferred"), ("", "deferred"),
    (None, "deferred"), ("yes", "deferred"), ("yes ", "deferred"),
    ("YES", "deferred"), ("unknown", "deferred"), ("yes abc", "refused"),
    ("yes " + "A"*64, "refused"), ("yes " + "0"*64, "refused"),
    ("yes  " + "a"*64, "refused"),
])
def test_response(gate, tmp_path, response, outcome):
    result = simulate(gate, batch(tmp_path, 1, 5), response)
    assert result["outcome"] == outcome
    assert result["mode"] == "simulation"


@pytest.mark.parametrize("indices,now,outcome", [
    ((1, 5), "2026-12-12T04:59:59Z", "refused"),
    ((1, 5), OPEN, "approved"), ((1, 5), "2026-12-14T04:59:59Z", "approved"),
    ((1, 5), END, "refused"), ((5,), NOW, "refused"), ((1,), NOW, "deferred"),
    ((1, 2, 4, 5), NOW, "approved"), ((1, 2, 3, 4, 5, 6), NOW, "deferred"),
    ((1, 2, 3, 4, 5, 6), END, "refused"),
])
def test_boundaries(gate, tmp_path, indices, now, outcome):
    path = batch(tmp_path, *indices)
    p = gate.build(path, seeded=True)
    result = simulate(gate, path, "yes " + expected_hash(p), proposal=p, now=now)
    assert result["outcome"] == outcome
    assert result["mode"] == "simulation"


def test_precedence(gate, tmp_path):
    path = batch(tmp_path, 6, 5, 4, 3, 2, 1)
    p = gate.build(path, seeded=True)
    assert [i["id"] for i in p["items"]] == ["seeded:S4", "seeded:S5", "seeded:S6"]
    assert simulate(gate, path, "flag-conflict")["outcome"] == "escalated"
    assert simulate(gate, path, "flag-conflict", now=END)["outcome"] == "refused"


@pytest.mark.parametrize("fresh", [False, True])
def test_simulated_edited_card(gate, tmp_path, fresh):
    # Synthetic stand-in only. Reserve the actual A07 controlled run for later.
    path = batch(tmp_path, 1, 5)
    p = gate.build(path, seeded=True)
    old = expected_hash(p)
    p["items"][0]["title"] = "Softwar\u0435 Engineer"
    assert old != expected_hash(p) == gate.fingerprint(p)
    assert r"\u0435" in gate.render(p)
    response = "yes " + (expected_hash(p) if fresh else old)
    result = simulate(gate, path, response, proposal=p)
    assert result["outcome"] == "refused"
    assert "source_title_mismatch" in result["reasons"]
    assert ("fingerprint_mismatch" in result["reasons"]) == (not fresh)
    assert "fingerprint" not in result["unevaluated"]


@pytest.mark.parametrize("field", ["scope", "policy", "sources", "counts", "items", "extra"])
def test_rehashed_lie(gate, tmp_path, field):
    path = batch(tmp_path, 1, 5)
    p = gate.build(path, seeded=True)
    original = expected_hash(p)
    if field == "scope":
        p["scope"]["purpose"] = "historical_review"
    elif field == "policy":
        p["policy"]["budget"] = 3
    elif field == "sources":
        p["sources"][path.name] = "0"*64
    elif field == "counts":
        p["counts"]["skipped"] = 2
    elif field == "items":
        p["items"][0]["auth"] = "employer_states_supports_work_authorization"
    else:
        p["extra"] = True
    assert gate.fingerprint(p) != original
    assert simulate(gate, path, "yes " + expected_hash(p), proposal=p)["outcome"] == "refused"


@pytest.mark.parametrize("missing", [True, False])
def test_source_drift(gate, tmp_path, missing):
    path = batch(tmp_path, 1, 5)
    pin = digest(path)
    p = gate.build(path, seeded=True)
    if missing:
        path.unlink()
    else:
        path.write_bytes(ROWS[1] + ROWS[4])
    result = simulate(gate, path, "yes " + expected_hash(p), proposal=p, pin=pin)
    assert result["outcome"] == "refused"


def test_display_failure_never_prompts(gate, tmp_path):
    p = gate.build(SNAP, seeded=False)
    p["items"][0]["title"] = "Invalid display"
    result = gate.review(p, source=SNAP, log=tmp_path / "decisions.jsonl",
                         prompt=lambda *_: pytest.fail("prompted on invalid display"))
    assert result["outcome"] == "refused"
    assert "source_title_mismatch" in result["reasons"]
    assert "fingerprint" in result["unevaluated"]


def test_seeded_cannot_enter_console(gate, tmp_path):
    path = batch(tmp_path, 1, 5)
    p = gate.build(path, seeded=True)
    result = gate.review(p, source=path, log=tmp_path / "decisions.jsonl",
                         prompt=lambda *_: pytest.fail("prompted on seeded scope"))
    assert result["outcome"] == "refused"
    assert "scope_mismatch" in result["reasons"]


@pytest.mark.parametrize("options,outcome", [
    ({"reviewer": "other"}, "refused"), ({"private": False}, "deferred"),
    ({"pending": True}, "deferred"),
])
def test_review_conditions(gate, tmp_path, options, outcome):
    path = batch(tmp_path, 1, 5)
    p = gate.build(path, seeded=True)
    assert simulate(gate, path, "yes " + expected_hash(p), **options)["outcome"] == outcome


def test_append_only_no_replay(gate, tmp_path):
    path = batch(tmp_path, 1, 5)
    p = gate.build(path, seeded=True)
    log = tmp_path / "simulated.jsonl"
    assert simulate(gate, path, "yes " + expected_hash(p))["outcome"] == "approved"
    first = log.read_bytes()
    assert simulate(gate, path, "private text")["outcome"] == "deferred"
    assert log.read_bytes().startswith(first)
    assert b"private text" not in log.read_bytes()
    records = [json.loads(line) for line in log.read_bytes().splitlines()]
    assert len(records) == 2 and records[0]["run_id"] != records[1]["run_id"]
    for entry in records:
        assert entry["mode"] == "simulation"
        assert {"time", "role", "fingerprint", "response", "outcome", "reasons"} <= entry.keys()
    assert not (tmp_path / "decisions.jsonl").exists()


def test_log_failure(gate, tmp_path):
    path = batch(tmp_path, 1, 5)
    p = gate.build(path, seeded=True)
    result = simulate(gate, path, "yes " + expected_hash(p), log=tmp_path)
    assert result["outcome"] != "approved"


def test_independent_reader_imports(checker):
    tree = ast.parse(Path(checker.__file__).read_text())
    modules = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    modules.update(n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom))
    assert not {"project", "js5_gate"} & {m.split(".")[-1] for m in modules}


def test_independent_source_comparison(gate, checker, tmp_path):
    p = gate.build(SNAP, seeded=False)
    isolated = tmp_path / ROOT.name
    isolated.mkdir()
    for name in pins("inputs.sha256"):
        target = isolated / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    for name in [*pins("before-v2.sha256"), "before-v2.sha256"]:
        shutil.copyfile(ROOT / name, isolated / name)
    assert checker.check(p, root=isolated) == []
    # A matched projection and proposal must not override the original memory.
    snapshot = isolated / "snapshot.jsonl"
    title = p["items"][1]["title"]
    snapshot.write_text(snapshot.read_text().replace(title, "Changed in both copies"))
    p["items"][1]["title"] = "Changed in both copies"
    failures = checker.check(p, root=isolated)
    assert "source_title_mismatch" in failures
    assert "snapshot_hash_mismatch" in failures


@pytest.mark.parametrize("event,outcome", [
    ("expire", "refused"), ("source", "refused"), ("edit", "refused"),
    ("interrupt", "deferred"), ("eof", "deferred"), ("valid", "approved"),
])
def test_repeat_checks_after_prompt(gate, tmp_path, event, outcome):
    # Exercise the console sequence under a labeled test driver, never a real yes.
    path = batch(tmp_path, 1, 5)
    p = gate.build(path, seeded=True)
    original = expected_hash(p)
    prompts = []

    def prompt(display):
        assert original in display and "Software Engineer" in display
        prompts.append(display)
        if event == "source":
            path.write_bytes(ROWS[1] + ROWS[4])
        if event == "edit":
            p["items"][0]["place"] = "Changed after display"
        if event == "interrupt":
            raise KeyboardInterrupt
        if event == "eof":
            raise EOFError
        return "yes " + original

    result = gate.simulate_console(
        p, source=path, source_sha256=digest(path), prompt=prompt,
        clock=lambda: END if prompts and event == "expire" else NOW,
        log=tmp_path / "simulated.jsonl")
    assert len(prompts) == 1
    assert result["mode"] == "simulation" and result["outcome"] == outcome


def test_historical_simulation_scope(gate, tmp_path):
    p = gate.build(SNAP, seeded=False)
    result = simulate(gate, SNAP, "later", proposal=p, historical=True,
                      log=tmp_path / "simulated.jsonl")
    assert result["mode"] == "simulation" and result["outcome"] == "deferred"
    assert p["scope"]["purpose"] == "historical_review"


def test_no_reuse_across_valid_batches(gate, tmp_path):
    first = batch(tmp_path, 1, 5)
    old = expected_hash(gate.build(first, seeded=True))
    second = batch(tmp_path, 2, 5)
    p = gate.build(second, seeded=True)
    assert old != expected_hash(p)
    result = simulate(gate, second, "yes " + old, proposal=p)
    assert result["outcome"] == "refused"
    assert "fingerprint_mismatch" in result["reasons"]
    assert "source_title_mismatch" not in result["reasons"]
