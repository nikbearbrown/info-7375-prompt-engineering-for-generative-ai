"""Permission policy (CONTRACT.md section 5)."""
import pytest
from citeline.policy import safe_write, read_incident_file, model_command, PolicyError


def test_write_inside_results_works(tmp_path):
    root = tmp_path / "results"
    safe_write(root / "run1" / "trace.jsonl", "x\n", root)
    assert (root / "run1" / "trace.jsonl").read_text() == "x\n"


@pytest.mark.parametrize("rel", ["../escape.txt", "run1/../../escape.txt"])
def test_write_outside_results_is_refused(tmp_path, rel):
    root = tmp_path / "results"
    root.mkdir()
    with pytest.raises(PolicyError):
        safe_write(root / rel, "x", root)
    assert not (tmp_path / "escape.txt").exists()


def test_absolute_path_outside_results_is_refused(tmp_path):
    with pytest.raises(PolicyError):
        safe_write(tmp_path / "elsewhere.txt", "x", tmp_path / "results")


def test_read_outside_incidents_is_refused(tmp_path):
    inc = tmp_path / "incidents"
    (inc / "i1").mkdir(parents=True)
    (inc / "i1" / "log.txt").write_text("line\n")
    (tmp_path / "secret.txt").write_text("no")
    assert read_incident_file(inc / "i1" / "log.txt", inc) == "line\n"
    with pytest.raises(PolicyError):
        read_incident_file(inc / ".." / "secret.txt", inc)


def test_model_command_turns_tools_off():
    cmd = model_command("PROMPT")
    assert cmd[0] == "claude" and "-p" in cmd
    i = cmd.index("--tools")
    assert cmd[i + 1] == ""                  # no built-in tools at all
    assert "--dangerously-skip-permissions" not in cmd
