"""CONTRACT_V2 section 5: loop hooks for v2; v1 behavior is unchanged by default (the v1 tests cover that)."""
import json
from pathlib import Path

from citeline.data import load_incidents
from citeline.loop import run_loop

ROOT = Path(__file__).resolve().parents[1]


class Budget:
    def exhausted(self):
        return None

    def spend(self):
        pass


def dev02():
    inc = next(iter(load_incidents(ROOT / "incidents", ids=["dev-02"])))
    if not inc.get("key"):
        inc["key"] = json.loads((ROOT / "incidents" / "dev-02" / "answer.json").read_text())
    return inc


def ans(cause, lines):
    return json.dumps({"cause": cause, "cited_lines": lines, "reason": "r"})


def run_one(tmp_path, inc, reply, **kw):
    return run_loop([inc], None, Budget(), tmp_path, runs_per_incident=1,
                    prompt_fn=kw.pop("prompt_fn", lambda i: "V2 PROMPT"),
                    bind_model=kw.pop("bind_model", lambda i: (lambda p: reply)), **kw)


def test_prompt_fn_and_bind_model_are_used(tmp_path):
    inc, seen_prompts, bound = dev02(), [], []
    d = inc["key"]["decisive_lines"][0]

    def bind(i):
        bound.append(i["id"])
        return lambda p: (seen_prompts.append(p) or (ans("db_slow", [d]), {d}))

    run_loop([inc], None, Budget(), tmp_path, runs_per_incident=2, prompt_fn=lambda i: "V2:" + i["id"], bind_model=bind)
    assert bound == ["dev-02"] and seen_prompts == ["V2:dev-02", "V2:dev-02"]


def test_seen_lines_that_cover_the_citation_pass(tmp_path):
    inc = dev02()
    d = inc["key"]["decisive_lines"][0]
    out = run_one(tmp_path, inc, (ans("db_slow", [d]), {d - 1, d, d + 1}))
    run = out["incidents"]["dev-02"][0]
    assert run["check"]["seen"] is True and run["check"]["passed"] is True
    assert out["review"]["dev-02"] == []


def test_citing_a_line_never_seen_fails_the_checker_and_goes_to_the_gate(tmp_path):
    inc = dev02()
    d = inc["key"]["decisive_lines"][0]
    out = run_one(tmp_path, inc, (ans("db_slow", [d]), set()))
    run = out["incidents"]["dev-02"][0]
    assert run["check"]["seen"] is False and run["check"]["passed"] is False
    assert "the checker failed a run" in out["review"]["dev-02"]


def test_seen_check_applies_even_without_an_answer_key(tmp_path):
    inc = dict(dev02())
    inc["key"] = None
    out = run_one(tmp_path, inc, (ans("db_slow", [5]), {6}))
    run = out["incidents"]["dev-02"][0]
    assert run["check"] == {"seen": False, "passed": False}
    assert "the checker failed a run" in out["review"]["dev-02"]


def test_seen_lines_are_recorded_in_the_trace(tmp_path):
    inc = dev02()
    d = inc["key"]["decisive_lines"][0]
    run_one(tmp_path, inc, (ans("db_slow", [d]), {d, d + 2}))
    rec = json.loads((tmp_path / "trace.jsonl").read_text().splitlines()[0])
    assert rec["seen"] == [d, d + 2]


def test_prompt_meta_is_recorded(tmp_path):
    inc = dev02()
    d = inc["key"]["decisive_lines"][0]
    out = run_one(tmp_path, inc, (ans("db_slow", [d]), {d}), prompt_meta={"version": "v2", "sha256": "x" * 64})
    assert out["prompt_version"] == "v2" and out["prompt_sha256"] == "x" * 64


def test_plain_string_replies_still_work_with_hooks(tmp_path):
    inc = dev02()
    d = inc["key"]["decisive_lines"][0]
    out = run_one(tmp_path, inc, ans("db_slow", [d]))
    run = out["incidents"]["dev-02"][0]
    assert "seen" not in run["check"] and run["check"]["passed"] is True
