"""CONTRACT.md section 6 and 10: every 'may never' is refused in code."""
import pytest

from stringwatch.errors import PolicyRefused
from stringwatch.policy import Policy


@pytest.fixture
def policy(project, tmp_path):
    return Policy(project, tmp_path / "out")


def test_reads_a_script_and_the_tag_manager(policy, project):
    policy.check_read(project / "Assets" / "Scripts" / "PlayerController.cs")
    policy.check_read(project / "ProjectSettings" / "TagManager.asset")


@pytest.mark.parametrize("rel", [
    "ProjectSettings/ProjectSettings.asset",       # other settings file
    "Assets/Scripts/PlayerController.cs.meta",     # other file type
    "../secret.cs",                                # outside the project
])
def test_refuses_other_reads(policy, project, rel):
    (project / "ProjectSettings" / "ProjectSettings.asset").write_text("x")
    with pytest.raises(PolicyRefused):
        policy.check_read(project / rel)


def test_refuses_writing_inside_the_unity_project(policy, project):
    with pytest.raises(PolicyRefused):
        policy.write_text(project / "Assets" / "Scripts" / "report.json", "{}")


def test_refuses_writing_outside_the_output_folder(policy, tmp_path):
    with pytest.raises(PolicyRefused):
        policy.write_text(tmp_path / "out-evil" / "report.json", "{}")


def test_refuses_unexpected_file_names_in_the_output_folder(policy, tmp_path):
    with pytest.raises(PolicyRefused):
        policy.write_text(tmp_path / "out" / "run.sh", "rm -rf /")


def test_refuses_an_output_folder_inside_the_project(project):
    with pytest.raises(PolicyRefused):
        Policy(project, project / "Assets" / "out")


@pytest.mark.parametrize("method,url", [
    ("POST", "https://evil.example/v1/messages"),
    ("POST", "https://api.anthropic.com.evil.example/v1/messages"),
    ("GET", "https://api.anthropic.com/v1/messages"),
    ("POST", "http://api.anthropic.com/v1/messages"),
    ("POST", "https://api.anthropic.com:8443/v1/messages"),
])
def test_refuses_other_network_requests(policy, method, url):
    with pytest.raises(PolicyRefused):
        policy.check_request(method, url, g1_approved=True)


def test_refuses_the_model_call_without_g1(policy):
    with pytest.raises(PolicyRefused):
        policy.check_request("POST", "https://api.anthropic.com/v1/messages", g1_approved=False)
