"""Packet link validator (Phase G)."""
from js5 import check_links as cl
from tests.conftest import REPO


def test_repository_links_all_resolve():
    problems, count, external = cl.check(cl.default_files())
    assert problems == [] and count > 50


def test_all_ten_packet_documents_exist_and_cross_reference():
    assert cl.packet_problems() == []
    assert len(cl.PACKET_DOCS) == 10


def test_slug_rule_matches_github_style():
    assert cl.slug("2.3 What makes an approval invalid") == "23-what-makes-an-approval-invalid"
    assert cl.slug("8.1 Definition (the author's decision)") == "81-definition-the-authors-decision"
    assert cl.slug("Approval rules 0-15") == "approval-rules-0-15"
    assert cl.slug("`code` *Heading*") == "code-heading"


def test_broken_file_heading_and_outside_links_are_caught(tmp_path):
    (tmp_path / "a.md").write_text("# Top\n\n## Same\n\n## Same\n", encoding="utf-8")
    (tmp_path / "b.md").write_text(
        "[ok](a.md#top) [dup](a.md#same-1) [self](#here)\n# Here\n"
        "[missing](nope.md) [badhead](a.md#nothere) [notmd](c.txt#x)\n"
        "`[in code](nope2.md)`\n```\n[in fence](nope3.md)\n```\n[web](https://example.org)\n", encoding="utf-8")
    (tmp_path / "c.txt").write_text("x")
    problems, count, external = cl.check([tmp_path / "b.md"], root=tmp_path)
    assert len(problems) == 3 and count == 7 and external == ["b.md:8 https://example.org"]
    assert any("nope.md" in p for p in problems) and any("nothere" in p for p in problems)
    assert not any("nope2" in p or "nope3" in p for p in problems)


def test_packet_doc_without_cross_links_is_reported(tmp_path):
    pk = tmp_path / "packet"
    pk.mkdir()
    for d in cl.PACKET_DOCS:
        (pk / d).write_text("[a](brief.md) [b](gates.md) [c](plan.md)\n", encoding="utf-8")
    (pk / "plan.md").write_text("no links\n", encoding="utf-8")
    assert cl.packet_problems(tmp_path) == ["packet/plan.md links to 0 other packet documents (need >= 2)"]
    (pk / "evidence.md").unlink()
    assert "packet/evidence.md missing" in cl.packet_problems(tmp_path)
