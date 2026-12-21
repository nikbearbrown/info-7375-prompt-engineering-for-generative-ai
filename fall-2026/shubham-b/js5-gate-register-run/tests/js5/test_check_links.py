"""(Claude) scripts/check_links.py must catch a missing file and a missing heading."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "check_links", REPO / "scripts/check_links.py"
)
assert _spec and _spec.loader
cl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cl)


def test_github_anchor_slugs() -> None:
    assert cl.slug("2.3 Terminal confirmation is friction, not authentication") == (
        "23-terminal-confirmation-is-friction-not-authentication"
    )
    assert cl.slug("3. Never: actions outside the agent's authority") == (
        "3-never-actions-outside-the-agents-authority"
    )


def test_good_bad_file_bad_anchor_fence_and_url(tmp_path: Path) -> None:
    (tmp_path / "t.md").write_text("# Top\n## 2. Owners and pause\n")
    page = tmp_path / "p.md"
    page.write_text(
        "[ok](t.md#2-owners-and-pause) [web](https://x.y/z) [self](#here)\n"
        "## Here\n"
        "[gone](nope.md) [bad](t.md#missing)\n"
        "```\n[in code](also-nope.md)\n```\n"
    )
    assert cl.broken(page) == [
        "p.md:3: missing file nope.md",
        "p.md:3: no heading #missing in t.md",
    ]
