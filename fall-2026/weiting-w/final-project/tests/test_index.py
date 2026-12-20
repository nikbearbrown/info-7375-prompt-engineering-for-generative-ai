"""CONTRACT.md section 2: names are read from the project's own files."""
from pathlib import Path

from stringwatch.index import parse_shadergraph, parse_tag_manager

DEMO = Path(__file__).resolve().parents[1] / "fixtures" / "demo_project"


def test_shadergraph_uses_override_name_else_default_and_ignores_keywords():
    text = (DEMO / "Assets" / "Shaders" / "SwordGlow.shadergraph").read_text()
    assert parse_shadergraph(text) == {"_GlowActive", "_Glow_Color"}


def test_tag_manager_skips_empty_layer_slots():
    tags, layers = parse_tag_manager("TagManager:\n  tags:\n  - A\n  layers:\n  - \n  - L\n")
    assert tags == {"A"} and layers == {"L"}


def test_a_git_lfs_pointer_makes_names_unverifiable_not_errors(project, tmp_path):
    from stringwatch.loop import Agent
    from tests.conftest import add_script
    (project / "ProjectSettings" / "TagManager.asset").write_text(
        "version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 840\n")
    add_script(project, 'if (other.CompareTag("Enemy")) { }')
    state = Agent(project, tmp_path / "out").run()
    f = [f for f in state.findings if f["name"] == "Enemy"][0]
    assert f["verdict"] == "unverifiable" and "LFS" in f["why"]


def test_input_action_names_are_compared_without_case_like_unity():
    # review finding 12; Unity: "name comparisons are case-insensitive"
    from stringwatch.index import Index
    idx = Index(names={"input_action": {"Jump"}, "tag": {"Player"}, "animator_param": set(),
                       "shader_prop": set(), "layer": set()})
    assert idx.defines("input_action", "jump")
    assert not idx.defines("tag", "player")
