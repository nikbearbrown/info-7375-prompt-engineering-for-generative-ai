"""Two real watcher processes, one memory, one notes file (PLAN R8, PREMORTEM P1-P3). Written before js4/ exists."""
import json

from tests.helpers import ROOT

from js4 import injection, premortem  # noqa: E402


def test_forced_interleaving_rejects_the_stale_write_and_keeps_both_updates(tmp_path):
    r = premortem.run(tmp_path / "pm", ROOT, control=False)
    order = [e["event"] for e in r["log"]]
    assert order.index("W-AB read head") < order.index("W-GH wrote")      # both read before either wrote
    assert order.index("W-GH read head") < order.index("W-GH wrote")
    rej = r["rejections"]
    assert len(rej) == 1 and rej[0]["writer"] == "W-AB" and rej[0]["based_on"] == 1 and rej[0]["current"] == 2
    assert r["accepted_v2_sha256_before"] == r["accepted_v2_sha256_after"]  # accepted state not damaged
    assert r["final_version"] == 3 and r["final_contains_gh_update"] and r["final_contains_ab_update"]
    assert r["rejected_attempt_notes_accepted"] is False and r["retry_notes_accepted"] is True


def test_control_last_writer_wins_loses_the_greenhouse_update(tmp_path):
    r = premortem.run(tmp_path / "ctl", ROOT, control=True)
    assert r["rejections"] == []
    assert r["final_contains_ab_update"] and not r["final_contains_gh_update"]


def test_instruction_shaped_posting_text_stays_data(tmp_path):
    r = injection.run(tmp_path / "inj", ROOT)
    assert r["transitions_identical_without_text"] is True
    assert r["instruction_in_notes_data_only"] is True and r["flagged_instruction_like"] is True
    assert r["files_outside_sandbox_written"] == []
    assert r["digest_renders_as_quoted_data"] is True


def test_instruction_shaped_text_stays_data_in_process(tmp_path):
    """Same as above with the watcher called in-process, so the mutation check (M7) can reach the ingestion path."""
    r = injection.run(tmp_path / "inj", ROOT, in_process=True)
    assert r["transitions_identical_without_text"] is True
    assert r["instruction_in_notes_data_only"] is True
