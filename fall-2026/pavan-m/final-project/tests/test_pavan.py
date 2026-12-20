"""Written by hand by Pavan Majji, before the v2 implementation existed."""

from pathlib import Path

from citeline.tools_v2 import LogTools

ROOT = Path(__file__).resolve().parents[1]


def test_abl_04_hides_pool_exhaustion_in_grep():
    """Ablated twin abl-04 should not expose pool-exhaustion lines via grep_log."""
    tools = LogTools(ROOT / "incidents", "abl-04")
    result = tools.grep_log(r"pool|exhaust|no db connection|connection available")

    assert result["matches"] == []
