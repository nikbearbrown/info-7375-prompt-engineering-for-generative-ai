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
