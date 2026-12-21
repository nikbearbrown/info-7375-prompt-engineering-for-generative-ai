"""Deploys and the deploy log, offline, on a made-up docker (tests/fake_docker.py): what a deploy changes, what
the log keeps, and what it refuses to trust."""

import json
import threading
from pathlib import Path

import pytest

from klaxon.patient import deploys
from klaxon.patient.deploys import SERVICES, Deploy, DeployError, DeployLog, check_settings, settings_of
from tests.fake_docker import GOOD, NAIVE, PASSWORD, RETRYING, FakeDocker


def test_a_deploy_recreates_one_service_on_this_mac_and_logs_what_it_made_and_what_it_replaced():
    docker = FakeDocker()
    old = docker.containers["ledger-consumer"][0]
    record = docker.deployer().deploy("ledger-consumer", NAIVE, by="klaxon.faults")
    assert docker.local_checks == 1  # docker is checked to point at this Mac before anything is read or changed
    assert docker.ups() == [(("up", "--detach", "--no-deps", "--wait", "ledger-consumer"), NAIVE)]
    assert docker.settings("ledger-consumer") == NAIVE
    assert (record.seq, record.service, record.by) == (1, "ledger-consumer", "klaxon.faults")
    assert record.container == docker.containers["ledger-consumer"][0] != old
    assert (record.settings, record.replaced_container, record.replaced_settings) == (
        NAIVE,
        old,
        GOOD["ledger-consumer"],
    )
    assert record.at == "2026-10-19T08:53:20Z"
    assert DeployLog().records() == [record]  # the log this test was given (conftest), read back


def test_the_log_keeps_the_behavior_settings_and_never_a_containers_environment():
    docker = FakeDocker()
    docker.deployer().deploy("ledger-consumer", NAIVE, by="klaxon.faults")
    text = DeployLog().path.read_text()
    assert PASSWORD not in text and "DATABASE_URL" not in text
    assert set(json.loads(text)) == {
        "seq",
        "at",
        "service",
        "by",
        "container",
        "settings",
        "replaced_container",
        "replaced_settings",
    }


def test_a_deploy_of_the_settings_a_service_already_runs_does_nothing_and_logs_nothing():
    docker = FakeDocker()
    assert docker.deployer().deploy("ledger-consumer", GOOD["ledger-consumer"], by="klaxon.faults") is None
    assert docker.ups() == [] and DeployLog().records() == []


@pytest.mark.parametrize(
    ("service", "settings", "problem"),
    [
        ("redis", {}, "no settings are known for the service 'redis'"),
        ("ledger-consumer", {"LEDGER_HANDLER": "naive"}, "sets exactly LEDGER_BAD_EVENTS, LEDGER_HANDLER"),
        ("ledger-consumer", NAIVE | {"DATABASE_URL": "x"}, "sets exactly"),
        (
            "ledger-consumer",
            NAIVE | {"LEDGER_HANDLER": "naive; rm -rf /"},
            "LEDGER_HANDLER must be one of idempotent, naive",
        ),
        ("ledger-consumer", GOOD["payment-confirmer"], "sets exactly"),
        ("ledger-consumer", ["LEDGER_HANDLER"], "sets exactly"),
        # Week 4, item 4: the payments API's settings (its log level since 2026-12-04, for the held-out fault 2's
        # decoy), and the receiver's secret version (never a secret).
        (
            "payments-api",
            {"PROVIDER_BREAKER": "on"},
            "sets exactly API_LOG_LEVEL, CHARGE_AMOUNT_UNIT, PROVIDER_BREAKER, REFUND_CONNECTION",
        ),
        ("payments-api", GOOD["payments-api"] | {"API_LOG_LEVEL": "DEBUG"}, "must be one of info, debug"),
        ("payments-api", GOOD["payments-api"] | {"CHARGE_AMOUNT_UNIT": "euros"}, "must be one of cents, dollars"),
        ("payments-api", GOOD["payments-api"] | {"REFUND_CONNECTION": "leaky"}, "must be one of returned, kept"),
        ("webhook-receiver", {"WEBHOOK_SECRET_VERSION": "v1,v2"}, "must be one of v1, v2"),
        ("webhook-receiver", {"WEBHOOK_SECRET_V1": "a-secret"}, "sets exactly WEBHOOK_SECRET_VERSION"),
    ],
)
def test_a_deploy_sets_exactly_its_services_settings_each_to_a_value_it_may_take(service, settings, problem):
    docker = FakeDocker()
    with pytest.raises(DeployError, match=problem.replace(";", ".")):
        docker.deployer().deploy(service, settings, by="test")
    assert docker.ups() == [] and docker.local_checks == 0  # refused before docker is touched


def test_settings_are_read_back_from_the_names_they_have_inside_the_container():
    assert settings_of("ledger-consumer", {"LEDGER_HANDLER": "naive", "BAD_EVENTS": "retry"}) == {
        "LEDGER_HANDLER": "naive",
        "LEDGER_BAD_EVENTS": "retry",
    }
    assert settings_of("ledger-consumer", {"LEDGER_HANDLER": "naive"}) is None  # one missing: not known
    assert settings_of("ledger-consumer", {"LEDGER_HANDLER": "other", "BAD_EVENTS": "retry"}) is None
    assert check_settings("payment-confirmer", GOOD["payment-confirmer"]) == GOOD["payment-confirmer"]


def test_a_service_must_have_exactly_one_running_container_that_docker_can_describe():
    docker = FakeDocker()
    deployer = docker.deployer()
    del docker.containers["ledger-consumer"]
    with pytest.raises(DeployError, match="has 0 running containers, not one"):
        deployer.running("ledger-consumer")
    docker.compose = lambda *args, env=None: "aaaaaaaaaaaa\nbbbbbbbbbbbb\n"
    with pytest.raises(DeployError, match="has 2 running containers"):
        docker.deployer().running("ledger-consumer")
    docker.compose = lambda *args, env=None: "--format=x\n"
    with pytest.raises(DeployError, match="not one"):
        docker.deployer().running("ledger-consumer")
    docker.compose = lambda *args, env=None: "aaaaaaaaaaaa\n"
    docker.inspect = lambda *ids: [{"Id": "not-an-id"}]
    with pytest.raises(DeployError, match="could not describe"):
        docker.deployer().running("ledger-consumer")
    with pytest.raises(DeployError, match="no settings are known"):
        deployer.running("postgres")


def test_a_deploy_that_does_not_take_is_logged_as_it_happened_then_said():
    docker = FakeDocker()
    docker.takes = False
    with pytest.raises(DeployError, match="does not run the settings asked for"):
        docker.deployer().deploy("ledger-consumer", NAIVE, by="klaxon.faults")
    (record,) = DeployLog().records()
    assert record.settings == GOOD["ledger-consumer"] and record.replaced_settings == GOOD["ledger-consumer"]


def test_a_deploy_that_fails_logs_nothing():
    docker = FakeDocker()
    docker.up_fails = deploys.stack.StackError("docker compose up failed")
    with pytest.raises(deploys.stack.StackError):
        docker.deployer().deploy("ledger-consumer", NAIVE, by="klaxon.faults")
    assert DeployLog().records() == []


def test_the_latest_deploy_is_the_last_one_of_that_service():
    docker = FakeDocker()
    deployer = docker.deployer()
    first = deployer.deploy("ledger-consumer", NAIVE, by="one")
    other = deployer.deploy(
        "payment-confirmer", GOOD["payment-confirmer"] | {"CONFIRMER_HANDLER": "by_provider_id"}, by="two"
    )
    second = deployer.deploy("ledger-consumer", RETRYING, by="three")
    assert [r.seq for r in DeployLog().records()] == [1, 2, 3]
    assert DeployLog().latest("ledger-consumer") == second and second.replaced_container == first.container
    assert DeployLog().latest("payment-confirmer") == other
    assert DeployLog(Path("/nonexistent/klaxon/deploys.jsonl")).latest("ledger-consumer") is None


def _line(**changes):
    record = {
        "seq": 1,
        "at": "2026-10-19T02:30:50Z",
        "service": "ledger-consumer",
        "by": "klaxon.faults",
        "container": "a" * 64,
        "settings": NAIVE,
        "replaced_container": "b" * 64,
        "replaced_settings": GOOD["ledger-consumer"],
    }
    return json.dumps(record | changes)


@pytest.mark.parametrize(
    "line",
    [
        "{not json",
        "[1, 2]",
        _line(seq=True),
        _line(seq=0),
        _line(service="postgres"),
        _line(container="a" * 12),
        _line(container="A" * 64),
        _line(replaced_container="x"),
        _line(settings={"LEDGER_HANDLER": "naive"}),
        _line(replaced_settings=NAIVE | {"LEDGER_BAD_EVENTS": "drop"}),
        _line(by=""),
        _line(extra="field"),
        json.dumps({key: value for key, value in json.loads(_line()).items() if key != "by"}),
        # A setting that came later is filled in on its own service only, and nothing else is.
        _line(settings=NAIVE | {"API_LOG_LEVEL": "info"}),
        _line(
            service="payments-api",
            settings={"PROVIDER_BREAKER": "on", "REFUND_CONNECTION": "returned"},
            replaced_settings=GOOD["payments-api"],
        ),
    ],
)
def test_a_line_that_was_edited_by_hand_makes_the_whole_log_untrusted(line):
    log = DeployLog()
    log.path.write_text(_line() + "\n" + line + "\n")
    with pytest.raises(DeployError, match=r"the deploy log has a line it cannot read \(line 2\)"):
        log.latest("ledger-consumer")


def test_a_payments_api_line_from_before_its_log_level_was_a_setting_reads_as_it_ran_at_info():
    """The held-out fault 2's decoy made the payments API's log level a deploy setting (2026-12-04). The lines logged
    before never name it, and those deploys ran at info: read so, never as lines that make the whole log untrusted.
    A line that names it keeps what it names."""
    before = {name: value for name, value in GOOD["payments-api"].items() if name != "API_LOG_LEVEL"}
    log = DeployLog()
    old = _line(service="payments-api", settings=before | {"PROVIDER_BREAKER": "off"}, replaced_settings=before)
    new = _line(
        seq=2,
        service="payments-api",
        settings=GOOD["payments-api"] | {"API_LOG_LEVEL": "debug"},
        replaced_settings=GOOD["payments-api"] | {"PROVIDER_BREAKER": "off"},
    )
    log.path.write_text(old + "\n" + new + "\n")
    first, second = log.records()
    assert first.settings == GOOD["payments-api"] | {"PROVIDER_BREAKER": "off"}  # API_LOG_LEVEL: info
    assert first.replaced_settings == GOOD["payments-api"]
    assert second.settings["API_LOG_LEVEL"] == "debug" and log.latest("payments-api") == second


def test_a_bad_line_never_stops_a_deploy_from_being_logged():
    log = DeployLog()
    log.path.write_text("{not json\n\n")
    docker = FakeDocker()
    record = docker.deployer(log).deploy("ledger-consumer", NAIVE, by="klaxon.faults")
    assert record.seq == 2  # numbered after the lines there, read or not
    assert Deploy.read(log.path.read_text().splitlines()[-1]) == record


def test_unknown_settings_in_a_running_container_are_logged_as_unknown_never_guessed():
    docker = FakeDocker()
    docker.containers["ledger-consumer"][1]["BAD_EVENTS"] = "something-else"
    record = docker.deployer().deploy("ledger-consumer", NAIVE, by="klaxon.faults")
    assert record.replaced_settings is None and record.settings == NAIVE


def test_who_made_a_deploy_is_one_short_line():
    docker = FakeDocker()
    record = docker.deployer().deploy("ledger-consumer", NAIVE, by="a\nb " + "c" * 500)
    assert "\n" not in record.by and len(record.by) == deploys.MAX_BY


def test_two_processes_deploying_at_once_never_share_a_number():
    log = DeployLog()
    fields = json.loads(_line())
    del fields["seq"]

    def append_many():
        for _ in range(25):
            log.append(**fields)

    threads = [threading.Thread(target=append_many) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(r.seq for r in log.records()) == list(range(1, 101))


def test_the_log_lives_where_klaxon_deploy_log_says_else_in_the_home_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("KLAXON_DEPLOY_LOG", str(tmp_path / "x.jsonl"))
    assert DeployLog().path == tmp_path / "x.jsonl"
    monkeypatch.delenv("KLAXON_DEPLOY_LOG")
    assert deploys.default_log_path() == Path.home() / ".klaxon" / "deploys.jsonl"


def test_the_settings_known_are_those_compose_yaml_lets_a_deploy_set():
    compose = (deploys.stack.COMPOSE_FILE).read_text()
    for service, variables in SERVICES.items():
        for name, (inside, values) in variables.items():
            assert f"{inside}: ${{{name}:-{values[0]}}}" in compose, (service, name)


def test_a_stopped_service_is_deployed_all_the_same_and_what_it_replaced_is_not_known():
    """A fault's clearing must not depend on the service running: before item 1, `compose up` started it too."""
    docker = FakeDocker()
    del docker.containers["ledger-consumer"]  # stopped, or gone
    record = docker.deployer().deploy("ledger-consumer", GOOD["ledger-consumer"], by="klaxon.faults")
    assert docker.settings("ledger-consumer") == GOOD["ledger-consumer"] and len(docker.ups()) == 1
    assert (record.replaced_container, record.replaced_settings) == (None, None)


def test_the_known_bad_values_are_the_faults_and_the_demos_and_each_is_a_value_a_deploy_may_set():
    from klaxon import faults

    for name, values in deploys.KNOWN_BAD.items():
        allowed = next(choices for variables in SERVICES.values() for n, (_, choices) in variables.items() if n == name)
        assert set(values) <= set(allowed) and allowed[0] not in values  # the default (compose.yaml's) is good
    assert deploys.known_bad(NAIVE) == ["LEDGER_HANDLER=naive"] and deploys.known_bad(GOOD["ledger-consumer"]) == []
    bad_deploys = faults.GOOD_LEDGER | {"LEDGER_HANDLER": "naive"}, faults.GOOD_LEDGER | {"LEDGER_BAD_EVENTS": "retry"}
    assert all(deploys.known_bad(settings) for settings in bad_deploys)
    # Week 4, item 4: the bad deploys of faults 4 to 6, each one value of the payments API's or the receiver's.
    assert deploys.known_bad(GOOD["payments-api"]) == deploys.known_bad(GOOD["webhook-receiver"]) == []
    assert deploys.known_bad(GOOD["payments-api"] | {"CHARGE_AMOUNT_UNIT": "dollars"}) == ["CHARGE_AMOUNT_UNIT=dollars"]
    assert deploys.known_bad(GOOD["payments-api"] | {"REFUND_CONNECTION": "kept"}) == ["REFUND_CONNECTION=kept"]
    assert deploys.known_bad({"WEBHOOK_SECRET_VERSION": "v2"}) == ["WEBHOOK_SECRET_VERSION=v2"]
    # Each setting has a known-bad value but the payments API's log level: debug is harmless (the held-out fault 2's
    # decoy, 2026-12-04), so a rollback may deploy either.
    assert deploys.known_bad(GOOD["payments-api"] | {"API_LOG_LEVEL": "debug"}) == []
    every = {name for variables in SERVICES.values() for name in variables}
    assert set(deploys.KNOWN_BAD) == every - {"API_LOG_LEVEL"}


def test_the_new_services_settings_are_read_back_from_their_containers_and_never_a_secret():
    environment = {
        "PROVIDER_BREAKER": "on",
        "CHARGE_AMOUNT_UNIT": "dollars",
        "REFUND_CONNECTION": "returned",
        "LOG_LEVEL": "debug",
        "DATABASE_URL": "postgresql://payments_api:a-password@postgres:5432/klaxon",
    }
    assert settings_of("payments-api", environment) == {
        "PROVIDER_BREAKER": "on",
        "CHARGE_AMOUNT_UNIT": "dollars",
        "REFUND_CONNECTION": "returned",
        "API_LOG_LEVEL": "debug",
    }
    receiver = {"WEBHOOK_SECRET_VERSION": "v2", "WEBHOOK_SECRET_V1": "s1", "WEBHOOK_SECRET_V2": "s2"}
    assert settings_of("webhook-receiver", receiver) == {"WEBHOOK_SECRET_VERSION": "v2"}
    assert settings_of("webhook-receiver", receiver | {"WEBHOOK_SECRET_VERSION": "v1,v2"}) is None  # not a known value


def test_a_deploy_that_expects_what_runs_is_not_made_when_something_else_runs():
    docker = FakeDocker()
    deployer = docker.deployer()
    first = deployer.deploy("ledger-consumer", NAIVE, by="klaxon.faults")
    expect = deploys.Expect(first.container, NAIVE, first.seq)
    for change in ("container", "settings", "log"):
        docker2 = FakeDocker()
        deployer2 = docker2.deployer(DeployLog(DeployLog().path.with_name(f"{change}.jsonl")))
        made = deployer2.deploy("ledger-consumer", NAIVE, by="klaxon.faults")
        wrong = {
            "container": deploys.Expect("f" * 64, NAIVE, made.seq),
            "settings": deploys.Expect(made.container, GOOD["ledger-consumer"], made.seq),
            "log": deploys.Expect(made.container, NAIVE, made.seq + 1),
        }[change]
        ups = len(docker2.ups())
        with pytest.raises(deploys.DeployChanged, match="changed since it was looked at: nothing was deployed"):
            deployer2.deploy("ledger-consumer", GOOD["ledger-consumer"], by="Klaxon", expect=wrong)
        assert len(docker2.ups()) == ups and len(deployer2.log.records()) == 1
    assert deployer.deploy("ledger-consumer", GOOD["ledger-consumer"], by="Klaxon", expect=expect).seq == 2


def test_one_deploy_at_a_time_from_its_last_look_to_its_line_in_the_log():
    import time

    docker = FakeDocker()
    order = []
    real = docker.compose

    def slow(*args, env=None):
        if args[0] == "up":
            order.append(f"up {args[4]}")
            time.sleep(0.3)
            order.append(f"done {args[4]}")
        return real(*args, env=env)

    docker.compose = slow
    first = threading.Thread(target=lambda: docker.deployer().deploy("ledger-consumer", NAIVE, by="one"))
    second = threading.Thread(
        target=lambda: docker.deployer().deploy(
            "payment-confirmer", GOOD["payment-confirmer"] | {"CONFIRMER_HANDLER": "by_provider_id"}, by="two"
        )
    )
    first.start()
    time.sleep(0.1)
    second.start()
    first.join()
    second.join()
    assert order == ["up ledger-consumer", "done ledger-consumer", "up payment-confirmer", "done payment-confirmer"]


def test_a_log_made_before_its_file_was_named_writes_where_it_is_named_when_used(monkeypatch, tmp_path):
    """make e2e builds its stack before a test names the log: the deploys must still land in the test's log."""
    early = DeployLog()
    monkeypatch.setenv("KLAXON_DEPLOY_LOG", str(tmp_path / "named-later.jsonl"))
    FakeDocker().deployer(early).deploy("ledger-consumer", NAIVE, by="klaxon.faults")
    assert len(DeployLog(tmp_path / "named-later.jsonl").records()) == 1
