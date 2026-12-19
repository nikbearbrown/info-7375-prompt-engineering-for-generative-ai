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
