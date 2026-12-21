"""The controlled failure (packet/06-premortem.md): a suggester proposes a name the
project does not define. The verifier, not the suggester, decides; the fix is dropped
and the rejection is recorded."""
from stringwatch.loop import Agent
from tests.conftest import add_script


def test_invented_fix_is_caught_by_the_verifier(project, tmp_path):
    add_script(project, 'animator.SetTrigger("Hut");')
    replay = {"Hut": "Hurting"}          # plausible, and not in Player.controller
    state = Agent(project, tmp_path / "out", "replay", replay=replay).run()
    f = state.findings[0]
    assert f["fix"] is None and f["suggested_by"] is None
    assert f["rejected_suggestion"]["fix"] == "Hurting"


def test_a_real_name_from_the_replay_is_accepted(project, tmp_path):
    add_script(project, 'animator.SetTrigger("Hut");')
    state = Agent(project, tmp_path / "out", "replay", replay={"Hut": "Hurt"}).run()
    assert state.findings[0]["fix"] == "Hurt"


def test_an_unexpected_error_still_ends_with_a_trace_and_a_report(project, tmp_path):
    # review finding 10: a malformed definition file used to end in a bare traceback
    (project / "Assets" / "Input" / "PlayerControls.inputactions").write_text(
        "{ not json", encoding="utf-8")
    out = tmp_path / "out"
    state = Agent(project, out).run()
    assert state.exit == "error"
    assert "JSONDecodeError" in state.exit_detail
    assert (out / "report.json").exists() and (out / "trace.jsonl").exists()
