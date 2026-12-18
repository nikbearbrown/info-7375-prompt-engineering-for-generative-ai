"""Klaxon's write actions, offline, on a made-up docker (tests/fake_docker.py): the catalog, how a rollback is
planned from the deploy log and the running container, what makes it refuse, and the check again before it runs.
Nothing here is approved by a person: these call plan() and run() directly. The gate's tests show who may."""

import json
from pathlib import Path

import pytest

from klaxon.agent import actions, catalog
from klaxon.agent.actions import ActionRefused
from klaxon.agent.contract import ANNOTATIONS, KEYWORDS
from klaxon.agent.tools import HOME
from klaxon.faults import FAULTS, LocalStack
from klaxon.patient import deploys
from klaxon.patient.deploys import SERVICES, DeployLog
from klaxon.patient.stack import StackError
from tests.fake_docker import GOOD, NAIVE, RETRYING, FakeDocker

LEDGER = "ledger-consumer"


def after_a_bad_deploy(settings=NAIVE):
    docker = FakeDocker()
    deployer = docker.deployer()
    deployer.deploy(LEDGER, settings, by="klaxon.faults")
    return docker, deployer


def test_the_catalog_holds_one_action_and_each_has_a_planner():
    assert list(catalog.CATALOG) == ["rollback_deploy"]  # Aravind's choice, 2026-10-19
    assert set(actions.PLANNERS) == set(catalog.CATALOG)


def test_the_services_a_rollback_may_name_are_those_the_deploy_log_knows():
    # Week 4, item 4: the payments API and the webhook receiver too, since faults 4 to 6 are bad deploys of theirs.
    assert set(catalog.ROLLBACK_SERVICES) == set(SERVICES)
    schema = catalog.ROLLBACK_DEPLOY.input_schema
    assert schema["properties"]["service"]["enum"] == list(catalog.ROLLBACK_SERVICES)
    # As the gated runs of item 2 were offered it, for a replay of theirs: only the two consumers. A frozen copy (the
    # review's finding 8): a change to today's action never changes it; the strict replay test pins it to those runs.
    first = catalog.FIRST_OFFERED["rollback_deploy"]
    assert first.input_schema["properties"]["service"]["enum"] == ["ledger-consumer", "payment-confirmer"]
    assert first.name == catalog.ROLLBACK_DEPLOY.name and set(catalog.FIRST_OFFERED) == set(catalog.CATALOG)
    assert "def _rollback_deploy" not in Path(catalog.__file__).read_text()  # no shared builder: written out, frozen


API_GOOD = {
    "PROVIDER_BREAKER": "on",
    "CHARGE_AMOUNT_UNIT": "cents",
    "REFUND_CONNECTION": "returned",
    "API_LOG_LEVEL": "info",
}


@pytest.mark.parametrize(
    "fault, service, change, undo",
    [
        (
            "money-unit",
            "payments-api",
            "redeploy payments-api: PROVIDER_BREAKER on (unchanged), CHARGE_AMOUNT_UNIT dollars -> cents,"
            " REFUND_CONNECTION returned (unchanged), API_LOG_LEVEL info (unchanged)",
            "CHARGE_AMOUNT_UNIT=dollars",
        ),
        (
            "secret-rotation",
            "webhook-receiver",
            "redeploy webhook-receiver: WEBHOOK_SECRET_VERSION v2 -> v1",
            "WEBHOOK_SECRET_VERSION=v2",
        ),
        (
            "pool-exhaustion",
            "payments-api",
            "redeploy payments-api: PROVIDER_BREAKER on (unchanged), CHARGE_AMOUNT_UNIT cents (unchanged),"
            " REFUND_CONNECTION kept -> returned, API_LOG_LEVEL info (unchanged)",
            "REFUND_CONNECTION=kept",
        ),
    ],
)
def test_a_rollback_of_each_of_faults_4_to_6_goes_back_to_the_good_setting_and_undoing_it_is_a_persons_call(
    fault, service, change, undo
):
    docker = FakeDocker()
    deployer = docker.deployer()
    FAULTS[fault].inject(LocalStack(deployer=deployer))
    plan = actions.plan("rollback_deploy", {"service": service}, deployer)
    assert (plan.change, plan.undoes["by"]) == (change, "klaxon.faults")
    assert plan.undo == f"going back to {undo} would deploy a known-bad setting: Klaxon will not; a person can, by hand"
    actions.run(plan, deployer, by="Klaxon, approved request r-test")
    assert docker.settings(service) == (API_GOOD if service == "payments-api" else {"WEBHOOK_SECRET_VERSION": "v1"})
    assert deployer.log.latest(service).by == "Klaxon, approved request r-test"


def test_the_payments_apis_breaker_turned_off_by_a_deploy_can_be_rolled_back_now():
    """Week 4, item 3 logged the breaker's deploys and kept the payments API out of rollback_deploy; item 4 offers it.
    Off is known-bad: a rollback may turn the breaker back on, and never off."""
    docker = FakeDocker()
    deployer = docker.deployer()
    record = deployer.deploy("payments-api", API_GOOD | {"PROVIDER_BREAKER": "off"}, by="a test")
    assert (record.settings, record.replaced_settings) == (API_GOOD | {"PROVIDER_BREAKER": "off"}, API_GOOD)
    assert deploys.known_bad(record.settings) == ["PROVIDER_BREAKER=off"]
    ups = len(docker.ups())
    plan = actions.plan("rollback_deploy", {"service": "payments-api"}, deployer)
    assert len(docker.ups()) == ups  # planning only reads
    assert plan.change.startswith("redeploy payments-api: PROVIDER_BREAKER off -> on,")
    assert "PROVIDER_BREAKER=off would deploy a known-bad setting" in plan.undo


def test_the_catalog_is_data_its_schemas_use_only_what_the_validator_reads():
    def keywords(schema):
        found = set(schema)
        for value in schema.get("properties", {}).values():
            found |= keywords(value)
        return found

    for spec in catalog.CATALOG.values():
        assert keywords(spec.input_schema) <= KEYWORDS | ANNOTATIONS
        assert json.loads(json.dumps(spec.input_schema)) == spec.input_schema


def test_a_rollback_plans_the_exact_change_back_to_what_the_latest_deploy_replaced():
    docker, deployer = after_a_bad_deploy()
    ups = len(docker.ups())
    plan = actions.plan("rollback_deploy", {"service": LEDGER}, deployer)
    assert len(docker.ups()) == ups  # planning only reads
    assert plan.change == (
        "redeploy ledger-consumer: LEDGER_HANDLER naive -> idempotent, LEDGER_BAD_EVENTS dead_letter (unchanged)"
    )
    assert plan.undo == (
        "going back to LEDGER_HANDLER=naive would deploy a known-bad setting: Klaxon will not; a person can, by hand"
    )
    assert (plan.from_settings, plan.to_settings) == (NAIVE, GOOD[LEDGER])
    assert plan.container == docker.containers[LEDGER][0]
    assert plan.undoes == {
        "seq": 1,
        "at": "2026-10-19T08:53:20Z",
        "by": "klaxon.faults",
        "container": plan.container[:12],
    }


def test_a_rollback_of_the_poison_deploy_goes_back_to_dead_lettering():
    _, deployer = after_a_bad_deploy(RETRYING)
    plan = actions.plan("rollback_deploy", {"service": LEDGER}, deployer)
    assert "LEDGER_BAD_EVENTS retry -> dead_letter" in plan.change and plan.to_settings == GOOD[LEDGER]


@pytest.mark.parametrize(
    ("name", "arguments", "problem"),
    [
        ("restart_service", {"service": LEDGER}, "restart_service is not an action in the catalog"),
        (None, {}, "None is not an action in the catalog"),
        ("rollback_deploy", {}, "arguments.service: is required"),
        ("rollback_deploy", {"service": "postgres"}, "arguments.service: must be one of"),
        ("rollback_deploy", {"service": LEDGER, "to": "naive"}, "arguments.to: is not a field here"),
        ("rollback_deploy", [LEDGER], "arguments: must be a JSON object"),
    ],
)
def test_an_action_off_the_catalog_or_with_bad_arguments_is_refused(name, arguments, problem):
    docker, deployer = after_a_bad_deploy()
    with pytest.raises(ActionRefused, match=problem):
        actions.plan(name, arguments, deployer)


def test_with_no_deploy_logged_there_is_nothing_to_roll_back_to():
    docker = FakeDocker()
    with pytest.raises(ActionRefused, match="the deploy log has no deploy of ledger-consumer"):
        actions.plan("rollback_deploy", {"service": LEDGER}, docker.deployer())


def test_a_container_recreated_outside_the_log_is_never_rolled_back():
    """make reset and make up, say: the log then describes containers that are gone."""
    docker, deployer = after_a_bad_deploy()
    docker.start(LEDGER, NAIVE)  # the same settings, but not the container the logged deploy made
    with pytest.raises(ActionRefused, match="not the one its latest logged deploy made"):
        actions.plan("rollback_deploy", {"service": LEDGER}, deployer)


def test_a_service_whose_settings_changed_since_its_logged_deploy_is_refused():
    docker, deployer = after_a_bad_deploy()
    docker.containers[LEDGER][1]["LEDGER_HANDLER"] = "idempotent"  # changed in place, outside the log
    with pytest.raises(ActionRefused, match="no longer runs the settings its latest logged deploy gave it"):
        actions.plan("rollback_deploy", {"service": LEDGER}, deployer)


def test_settings_before_the_deploy_that_are_not_known_are_never_guessed():
    docker = FakeDocker()
    docker.containers[LEDGER][1]["BAD_EVENTS"] = "something-else"
    deployer = docker.deployer()
    deployer.deploy(LEDGER, NAIVE, by="klaxon.faults")
    with pytest.raises(ActionRefused, match="does not know the settings ledger-consumer ran before"):
        actions.plan("rollback_deploy", {"service": LEDGER}, deployer)


def test_a_logged_deploy_that_changed_nothing_has_nothing_to_roll_back():
    docker = FakeDocker()
    container = docker.containers[LEDGER][0]
    DeployLog().append(
        at="2026-10-19T08:53:20Z",
        service=LEDGER,
        by="by hand",
        container=container,
        settings=GOOD[LEDGER],
        replaced_container=container,
        replaced_settings=GOOD[LEDGER],
    )
    with pytest.raises(ActionRefused, match="changed none of its settings"):
        actions.plan("rollback_deploy", {"service": LEDGER}, docker.deployer())


def test_a_stack_that_cannot_be_read_is_refused_without_its_paths():
    docker, deployer = after_a_bad_deploy()

    def broken(*args, env=None):
        raise StackError(f"docker compose --file {HOME}/klaxon/compose.yaml failed")

    docker.compose = broken
    with pytest.raises(ActionRefused, match=r"the stack could not be read: docker compose --file ~/klaxon"):
        actions.plan("rollback_deploy", {"service": LEDGER}, docker.deployer())


def test_a_log_that_cannot_be_trusted_is_refused():
    docker, deployer = after_a_bad_deploy()
    with open(DeployLog().path, "a") as handle:
        handle.write("{edited by hand\n")
    with pytest.raises(ActionRefused, match="a line it cannot read"):
        actions.plan("rollback_deploy", {"service": LEDGER}, deployer)


def test_an_approved_rollback_deploys_and_is_logged_with_its_approval_and_undoing_it_is_a_persons_call():
    docker, deployer = after_a_bad_deploy()
    plan = actions.plan("rollback_deploy", {"service": LEDGER}, deployer)
    record = actions.run(plan, deployer, by="Klaxon, approved request r-0a1b")
    assert docker.settings(LEDGER) == GOOD[LEDGER]
    assert (record.by, record.settings, record.replaced_settings) == (
        "Klaxon, approved request r-0a1b",
        GOOD[LEDGER],
        NAIVE,
    )
    # Undoing it would deploy the naive handler again: a known-bad setting, which Klaxon never deploys.
    with pytest.raises(ActionRefused, match=r"would deploy a known-bad setting \(LEDGER_HANDLER=naive\)"):
        actions.plan("rollback_deploy", {"service": LEDGER}, deployer)


@pytest.mark.parametrize("change", ["container", "settings", "a new deploy", "a new line in the log"])
def test_what_changed_while_the_request_waited_is_never_rolled_back_over(change):
    docker, deployer = after_a_bad_deploy()
    plan = actions.plan("rollback_deploy", {"service": LEDGER}, deployer)
    if change == "container":
        docker.start(LEDGER, NAIVE)
    elif change == "settings":
        docker.containers[LEDGER][1]["LEDGER_HANDLER"] = "idempotent"
    elif change == "a new deploy":
        deployer.deploy(LEDGER, RETRYING | {"LEDGER_HANDLER": "naive"}, by="someone else")
    else:  # the same container and settings, but the log moved on: what the plan undoes is no longer the latest
        latest = DeployLog().latest(LEDGER)
        DeployLog().append(
            at=latest.at,
            service=LEDGER,
            by="by hand",
            container=latest.container,
            settings=latest.settings,
            replaced_container=latest.container,
            replaced_settings=GOOD[LEDGER],
        )
    ups = len(docker.ups())
    with pytest.raises(ActionRefused, match="changed since the request was made: nothing was done"):
        actions.run(plan, deployer, by="Klaxon, approved request r-0a1b")
    assert len(docker.ups()) == ups


def test_a_rollback_that_fails_in_docker_says_so_and_logs_no_deploy():
    docker, deployer = after_a_bad_deploy()
    plan = actions.plan("rollback_deploy", {"service": LEDGER}, deployer)
    docker.up_fails = StackError("the container did not turn healthy")
    with pytest.raises(StackError):
        actions.run(plan, deployer, by="Klaxon, approved request r-0a1b")
    assert len(DeployLog().records()) == 1


@pytest.mark.parametrize("breaks", ["docker", "log"])
def test_what_fails_before_anything_changes_is_said_as_nothing_done(breaks):
    """Docker no longer this Mac's, or the deploy log gone bad, while the request waited: nothing is deployed, and
    the action says so ("not run" at the gate), never "failed"."""
    docker, deployer = after_a_bad_deploy()
    plan = actions.plan("rollback_deploy", {"service": LEDGER}, deployer)
    if breaks == "docker":

        def elsewhere():
            raise StackError("refusing: docker points at 'tcp://10.0.0.5:2376', not this machine")

        docker.ensure_local = elsewhere
        deployer = docker.deployer()
    else:
        with open(DeployLog().path, "a") as handle:
            handle.write("{edited by hand\n")
    ups = len(docker.ups())
    with pytest.raises(ActionRefused, match="nothing was done"):
        actions.run(plan, deployer, by="Klaxon, approved request r-0a1b")
    assert len(docker.ups()) == ups


def test_a_deploy_of_a_stopped_service_is_never_rolled_back_to_a_guess():
    docker = FakeDocker()
    del docker.containers[LEDGER]
    deployer = docker.deployer()
    deployer.deploy(LEDGER, NAIVE, by="klaxon.faults")
    with pytest.raises(ActionRefused, match="does not know the settings ledger-consumer ran before"):
        actions.plan("rollback_deploy", {"service": LEDGER}, deployer)


def test_after_a_fault_was_cleared_a_rollback_never_deploys_its_bad_setting_again():
    """The review's case: the clearing is the latest deploy, and what it replaced is the fault's bad setting."""
    from klaxon import faults

    docker = FakeDocker()
    stack = faults.LocalStack(deployer=docker.deployer())
    faults.FAULTS["duplicate-delivery"].inject(stack)
    faults.FAULTS["duplicate-delivery"].clear(stack)
    with pytest.raises(ActionRefused, match=r"known-bad setting \(LEDGER_HANDLER=naive\).*a person can, by hand"):
        actions.plan("rollback_deploy", {"service": LEDGER}, docker.deployer())


def test_a_line_written_by_hand_cannot_steer_a_rollback_to_a_known_bad_setting():
    docker = FakeDocker()
    container = docker.containers[LEDGER][0]
    DeployLog().append(
        at="2026-10-19T08:53:20Z",
        service=LEDGER,
        by="by hand",
        container=container,
        settings=GOOD[LEDGER],
        replaced_container="c" * 64,
        replaced_settings=RETRYING,
    )
    with pytest.raises(ActionRefused, match=r"known-bad setting \(LEDGER_BAD_EVENTS=retry\)"):
        actions.plan("rollback_deploy", {"service": LEDGER}, docker.deployer())


def test_planning_checks_that_docker_points_at_this_mac_before_reading_it():
    docker, deployer = after_a_bad_deploy()
    checks = docker.local_checks
    actions.plan("rollback_deploy", {"service": LEDGER}, deployer)
    assert docker.local_checks == checks + 1


def test_a_rollback_that_removes_one_bad_value_and_leaves_another_as_it_runs_is_allowed():
    """The re-check's case: running naive and retry, the latest deploy changed only to retry. Rolling it back sets
    no bad value: naive stays as it runs. Undoing it would set retry again: a person's call."""
    docker = FakeDocker()
    deployer = docker.deployer()
    deployer.deploy(LEDGER, NAIVE, by="klaxon.faults")
    deployer.deploy(LEDGER, NAIVE | {"LEDGER_BAD_EVENTS": "retry"}, by="klaxon.faults")
    plan = actions.plan("rollback_deploy", {"service": LEDGER}, deployer)
    assert plan.change == (
        "redeploy ledger-consumer: LEDGER_HANDLER naive (unchanged), LEDGER_BAD_EVENTS retry -> dead_letter"
    )
    assert plan.undo.startswith("going back to LEDGER_BAD_EVENTS=retry would deploy a known-bad setting")
