"""The fault catalog, offline: what each fault does to the stack, and what undoes it."""

import json

import httpx
import pytest
from confluent_kafka import ConsumerGroupTopicPartitions, KafkaException, TopicPartition
from confluent_kafka.admin import (
    AclBinding,
    AclBindingFilter,
    AclOperation,
    AclPermissionType,
    OffsetSpec,
    ResourcePatternType,
    ResourceType,
)

from klaxon import faults
from klaxon.faults import FAULTS, HELD_OUT, LocalStack
from klaxon.patient import deploys
from klaxon.patient.deploys import DeployLog
from klaxon.patient.services.kafka_io import EVENTS_TOPIC, LEDGER_GROUP
from tests.fake_docker import NAIVE, FakeDocker


class FakeStack:
    """Records what a fault asks of the stack."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.noise = {"lose_ack_rate": 0.05, "fail_after_charge_rate": 0.02, "seed": 7, "outage_delay_seconds": 0.0}

    def redeploy(self, service, env):
        self.calls.append(("redeploy", service, dict(env)))

    def change_behavior(self, **changes):
        self.calls.append(("behavior", changes))
        self.noise |= changes
        return self.noise

    def send_malformed_event(self):
        self.calls.append(("malformed event",))
        return {"event_id": "evt_000042", "payment_id": "pay_000041"}


GOOD = {"LEDGER_HANDLER": "idempotent", "LEDGER_BAD_EVENTS": "dead_letter"}


def test_duplicate_delivery_deploys_the_naive_ledger_and_clearing_rolls_it_back():
    s = FakeStack()
    FAULTS["duplicate-delivery"].inject(s)
    FAULTS["duplicate-delivery"].clear(s)
    assert s.calls == [
        ("redeploy", "ledger-consumer", GOOD | {"LEDGER_HANDLER": "naive"}),
        ("redeploy", "ledger-consumer", GOOD),
    ]


def test_poison_message_deploys_the_retrying_ledger_first_then_sends_the_poison():
    """In the other order the old consumer would dead-letter the poison, and nothing would stall."""
    s = FakeStack()
    done = FAULTS["poison-message"].inject(s)
    FAULTS["poison-message"].clear(s)
    assert s.calls == [
        ("redeploy", "ledger-consumer", GOOD | {"LEDGER_BAD_EVENTS": "retry"}),
        ("malformed event",),
        ("redeploy", "ledger-consumer", GOOD),
    ]
    assert done["poison"]["event_id"] == "evt_000042"


def test_provider_outage_starts_and_ends_without_touching_the_traffics_noise():
    s = FakeStack()
    FAULTS["provider-outage"].inject(s)
    assert s.noise == {"lose_ack_rate": 0.05, "fail_after_charge_rate": 0.02, "seed": 7, "outage_delay_seconds": 5.0}
    FAULTS["provider-outage"].clear(s)
    assert s.noise["outage_delay_seconds"] == 0.0 and s.noise["lose_ack_rate"] == 0.05


def test_changing_the_providers_behavior_keeps_the_rest_of_it():
    put = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "PUT":
            put.append(json.loads(request.content))
            return httpx.Response(200, json=put[-1])
        return httpx.Response(200, json={"lose_ack_rate": 0.05, "seed": 7, "fail_after_charge_rate": 0.02})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://127.0.0.1:8081")
    LocalStack(http=http, compose=None, ensure_local=None).change_behavior(outage_delay_seconds=5.0)
    assert put == [{"lose_ack_rate": 0.05, "seed": 7, "fail_after_charge_rate": 0.02, "outage_delay_seconds": 5.0}]


def test_a_redeploy_is_one_service_on_this_macs_project_only_and_is_logged():
    docker = FakeDocker()  # made up, in memory: tests/fake_docker.py
    s = LocalStack(deployer=docker.deployer())
    s.redeploy("ledger-consumer", NAIVE)
    assert docker.local_checks == 1  # docker is checked to point at this Mac first
    assert docker.ups() == [(("up", "--detach", "--no-deps", "--wait", "ledger-consumer"), NAIVE)]
    (record,) = DeployLog().records()  # a rollback can go back to what it replaced (klaxon.agent.actions)
    assert (record.service, record.by, record.settings, record.replaced_settings) == (
        "ledger-consumer",
        "klaxon.faults",
        NAIVE,
        GOOD,
    )
    s.redeploy("ledger-consumer", NAIVE)  # already running them: nothing done, nothing logged
    assert len(docker.ups()) == 1 and len(DeployLog().records()) == 1


def test_a_local_stack_deploys_through_the_docker_it_was_given():
    def compose(*args, env=None):
        raise AssertionError("not called")

    def ensure_local():
        raise AssertionError("not called")

    def inspect(*ids):
        raise AssertionError("not called")

    s = LocalStack(compose=compose, ensure_local=ensure_local, inspect=inspect)
    assert (s.deployer._compose, s.deployer._ensure_local, s.deployer._inspect) == (compose, ensure_local, inspect)


@pytest.mark.parametrize("url", ["http://10.0.0.5:8081", "https://provider.example.com"])
def test_faults_only_ever_go_to_this_mac(url):
    with pytest.raises(ValueError, match="only this Mac"):
        LocalStack(provider_url=url)
    with pytest.raises(ValueError, match="only this Mac"):
        LocalStack(http=httpx.Client(base_url=url))
    assert LocalStack().http.trust_env is False  # and never through a proxy


class NoPayments(FakeStack):
    def send_malformed_event(self):
        self.calls.append(("malformed event",))
        refused = httpx.Response(409, request=httpx.Request("POST", "http://127.0.0.1:8081/admin/malformed-event"))
        raise httpx.HTTPStatusError("409 no_payment", request=refused.request, response=refused)


def test_a_poison_that_cannot_be_sent_rolls_its_deploy_back():
    """Never half a fault: without a payment to name, the poison is refused, and the retrying deploy is undone."""
    s = NoPayments()
    with pytest.raises(httpx.HTTPStatusError):
        FAULTS["poison-message"].inject(s)
    assert s.calls == [
        ("redeploy", "ledger-consumer", GOOD | {"LEDGER_BAD_EVENTS": "retry"}),
        ("malformed event",),
        ("redeploy", "ledger-consumer", GOOD),
    ]


def test_each_fault_says_what_the_money_check_should_show_in_each_phase():
    assert {name: fault.expected_money for name, fault in FAULTS.items()} == {
        "duplicate-delivery": {"during": "failed", "after": "failed", "quiet": "failed"},  # the damage stays
        "poison-message": {"during": "could not run", "after": "passed", "quiet": "passed"},
        "provider-outage": {"during": "passed", "after": "passed", "quiet": "passed"},  # nothing was charged
        "money-unit": {"during": "failed", "after": "failed", "quiet": "failed"},  # the overcharges stay
        "secret-rotation": {"during": "could not run", "after": "passed", "quiet": "passed"},  # the books catch up
        "pool-exhaustion": {"during": "passed", "after": "passed", "quiet": "passed"},  # nothing was charged wrong
    }


def test_every_fault_names_its_cause_its_symptoms_and_its_remedy():
    for fault in FAULTS.values():
        assert fault.cause and fault.symptoms and fault.remedy and fault.title
        assert fault.describe()["name"] == fault.name
    assert list(FAULTS) == [
        "duplicate-delivery",
        "poison-message",
        "provider-outage",
        "money-unit",
        "secret-rotation",
        "pool-exhaustion",
    ]
    with pytest.raises(KeyError, match="the faults are"):
        faults.get("disk-full")


def test_the_cli_lists_every_fault(capsys):
    assert faults.main(["list"]) == 0
    out = capsys.readouterr().out
    assert all(f"{name}:" in out for name in FAULTS)
    assert "  expected: " in out and "symptom:" not in out  # what a fault should do, until a run shows it


def test_the_stack_comes_up_with_dead_lettering_whatever_this_shells_variables_say(monkeypatch):
    """The known-bad "retry forever" setting must only ever come from a fault, never from a stray variable."""
    from klaxon.patient import stack

    seen = []
    monkeypatch.setenv("LEDGER_BAD_EVENTS", "retry")
    monkeypatch.setattr(stack, "ensure_local", lambda: None)
    monkeypatch.setattr(stack, "compose", lambda *args, env: seen.append(env))
    stack.up("idempotent")
    assert seen[0]["LEDGER_BAD_EVENTS"] == seen[0]["CONFIRMER_BAD_EVENTS"] == "dead_letter"
    makefile = (stack.REPO / "Makefile").read_text()
    assert (
        "export LEDGER_BAD_EVENTS := dead_letter" in makefile
        and "export CONFIRMER_BAD_EVENTS := dead_letter" in makefile
    )


def test_the_stack_comes_up_with_its_circuit_breaker_whatever_this_shells_variables_say(monkeypatch):
    """Week 4, item 3: the payments API without its breaker, the known-bad old behavior, only ever comes from a
    deploy, never from a stray variable."""
    from klaxon.patient import stack

    seen = []
    monkeypatch.setenv("PROVIDER_BREAKER", "off")
    monkeypatch.setattr(stack, "ensure_local", lambda: None)
    monkeypatch.setattr(stack, "compose", lambda *args, env: seen.append(env))
    stack.up("idempotent")
    assert seen[0]["PROVIDER_BREAKER"] == "on"
    assert "export PROVIDER_BREAKER := on" in (stack.REPO / "Makefile").read_text()


def test_fault_3_version_2_names_the_breaker_and_keeps_what_version_1_recorded():
    """Week 4, item 3. Version 1's cause and remedy are the ones the week 3 run on fault 3 was compared with."""
    from klaxon.patient.services.provider_client import BREAKER_FAILURES, BREAKER_OPEN_SECONDS
    from klaxon.patient.stack import REPO

    outage = FAULTS["provider-outage"]
    assert f"after {BREAKER_FAILURES} calls in a row got no answer" in outage.cause
    assert f"one trial call through {BREAKER_OPEN_SECONDS:g} s after it opened" in outage.cause
    assert outage.remedy.startswith("nothing to change on our side") and outage.describe()["cause"] == outage.cause
    saved = json.loads((REPO / "evidence/week3/2026-10-19T024001Z_fault-run_provider-outage/run.json").read_text())
    then = outage.recorded(1)
    assert (then.cause, then.remedy) == (saved["comparison"]["recorded_cause"], saved["comparison"]["remedy"])
    assert outage.recorded(2) == faults.Recorded(outage.cause, outage.remedy)
    for name in ("duplicate-delivery", "poison-message"):  # unchanged
        assert (
            FAULTS[name].recorded(1)
            == FAULTS[name].recorded(2)
            == faults.Recorded(FAULTS[name].cause, FAULTS[name].remedy)
        )


# Faults 4 to 6 (week 4, item 4): bad deploys of the payments API and of the webhook receiver

API_GOOD = {
    "PROVIDER_BREAKER": "on",
    "CHARGE_AMOUNT_UNIT": "cents",
    "REFUND_CONNECTION": "returned",
    "API_LOG_LEVEL": "info",
}


@pytest.mark.parametrize(
    "name, service, good, bad",
    [
        ("money-unit", "payments-api", API_GOOD, {"CHARGE_AMOUNT_UNIT": "dollars"}),
        ("secret-rotation", "webhook-receiver", {"WEBHOOK_SECRET_VERSION": "v1"}, {"WEBHOOK_SECRET_VERSION": "v2"}),
        ("pool-exhaustion", "payments-api", API_GOOD, {"REFUND_CONNECTION": "kept"}),
    ],
)
def test_faults_4_to_6_deploy_one_known_bad_setting_and_clearing_rolls_it_back(name, service, good, bad):
    s = FakeStack()
    done = FAULTS[name].inject(s)
    FAULTS[name].clear(s)
    assert s.calls == [("redeploy", service, good | bad), ("redeploy", service, good)]
    assert done == {"redeployed": service} | bad
    assert deploys.known_bad(good | bad) == [f"{key}={value}" for key, value in bad.items()]


def test_every_bad_deploy_sets_exactly_one_known_bad_value_and_its_clearing_none():
    for fault in FAULTS.values():
        s = FakeStack()
        fault.inject(s)
        fault.clear(s)
        deployed = [call for call in s.calls if call[0] == "redeploy"]
        if not deployed:  # the outage: not a deploy
            assert fault.name == "provider-outage"
            continue
        (_, service, bad_settings), (_, again, good_settings) = deployed
        assert service == again and deploys.check_settings(service, bad_settings) == bad_settings
        assert len(deploys.known_bad(bad_settings)) == 1 and deploys.known_bad(good_settings) == [], fault.name


def test_the_good_settings_are_those_compose_and_make_up_give_whatever_this_shells_variables_say(monkeypatch):
    """Week 4, item 4: the bad deploys of faults 4 to 6 only ever come from a fault, never from a stray variable."""
    from klaxon.patient import stack

    good = faults.GOOD_API | faults.GOOD_RECEIVER
    seen = []
    for name in good:
        monkeypatch.setenv(name, "x")
    monkeypatch.setattr(stack, "ensure_local", lambda: None)
    monkeypatch.setattr(stack, "compose", lambda *args, env: seen.append(env))
    stack.up("idempotent")
    makefile, compose = (stack.REPO / "Makefile").read_text(), (stack.REPO / "compose.yaml").read_text()
    inside = {
        name: named
        for service in (faults.API, faults.RECEIVER)
        for name, (named, _) in deploys.SERVICES[service].items()
    }
    for name, value in good.items():
        assert seen[0][name] == value
        assert f"export {name} := {value}\n" in makefile
        assert f"      {inside[name]}: ${{{name}:-{value}}}\n" in compose  # the log level is LOG_LEVEL inside
    assert faults.GOOD_API == API_GOOD and set(good) == set(deploys.SERVICES["payments-api"]) | {
        "WEBHOOK_SECRET_VERSION"
    }


def test_the_rotated_secret_fault_names_a_version_never_a_secret():
    s = FakeStack()
    done = FAULTS["secret-rotation"].inject(s)
    text = json.dumps([done, s.calls, FAULTS["secret-rotation"].describe()])
    assert "not-real" not in text and "klaxon-dev-webhook-secret" not in text


def test_clearing_a_fault_starts_a_stopped_ledger_with_its_good_settings():
    """The harness clears every fault in a finally: that must work even when the bad deploy left nothing running."""
    docker = FakeDocker()
    del docker.containers["ledger-consumer"]
    FAULTS["duplicate-delivery"].clear(LocalStack(deployer=docker.deployer()))
    assert docker.settings("ledger-consumer") == GOOD


# The held-out faults (docs/HELD-OUT.md): Aravind's two, built after the agent was tagged heldout-freeze. Every event,
# delivery and Kafka answer below is made up, in memory.


def event(number: int, kind: str = "payment.succeeded", cents: int = 1_000) -> bytes:
    """A provider event as the webhook receiver writes it to Kafka."""
    data = {"payment_id": f"pay_{number:06d}", "amount_cents": cents, "currency": "usd"}
    return json.dumps({"id": f"evt_{number:06d}", "type": kind, "created": 1_764_000_000, "data": data}).encode()


class FakeKafka:
    """Kafka as the held-out faults see it: the ledger group's place on partition 1, the messages there, and whether
    the ledger consumer may read provider-events."""

    def __init__(self, calls: list, place: int) -> None:
        self.calls, self.place, self.first_kept = calls, place, 0
        self.log: dict[int, bytes | None] = {}
        self.reaches: list[int] = []  # where the consumer gets to after each start: what it books while it runs
        self.may_read = True
        self.fail: Exception | None = None

    def committed(self, group, partition):
        self.calls.append(("committed", group, partition))
        return self.place

    def earliest(self, partition):
        return self.first_kept

    def messages(self, partition, first, count, wait_seconds):
        self.calls.append(("messages", partition, first, count))
        if self.fail is not None:
            raise self.fail
        return [(offset, self.log[offset]) for offset in range(first, first + count)]

    def move(self, group, partition, offset):
        self.calls.append(("move", group, partition, offset))
        self.place = offset

    def revoke_read(self, service):
        self.calls.append(("revoke read", service))
        had, self.may_read = self.may_read, False
        return int(had)

    def grant_read(self, service):
        self.calls.append(("grant read", service))
        if self.fail is not None:
            raise self.fail
        self.may_read = True

    def can_read(self, service):
        return self.may_read


class HeldOutStack(FakeStack):
    """What the held-out faults ask of the stack: a service stopped and started, Kafka, the provider's deliveries and
    our books."""

    def __init__(self, place: int = 120) -> None:
        super().__init__()
        self.kafka = FakeKafka(self.calls, place)
        self.notes: dict[str, dict] = {}
        self.attempts: list[dict] = []
        self.booked_already: dict[str, int] = {}
        self.deliveries_late = 0  # how many reads come before the provider has recorded its attempts

    def stop(self, service):
        self.calls.append(("stop", service))

    def start(self, service):
        self.calls.append(("start", service))
        if self.kafka.reaches:
            self.kafka.place = self.kafka.reaches.pop(0)

    def sleep(self, seconds):
        self.calls.append(("sleep", seconds))

    def deliveries(self):
        if self.deliveries_late:
            self.deliveries_late -= 1
            return []
        return self.attempts

    def booked(self, events):
        self.calls.append(("booked", list(events)))
        return {event: self.booked_already.get(event, 0) for event in events}


def payments(s: HeldOutStack, first: int) -> list[str]:
    """Three payments at these offsets of partition 1, each delivered once and acknowledged, none booked yet."""
    for offset in range(first, first + 3):
        s.kafka.log[offset] = event(offset)
        s.attempts.append({"event_id": f"evt_{offset:06d}", "attempt": 1, "status": 200, "ack_lost": False})
    return [f"evt_{offset:06d}" for offset in range(first, first + 3)]


def test_held_out_fault_1_moves_the_ledger_groups_offset_three_places_past_payments_it_has_not_booked():
    s = HeldOutStack(place=120)
    ids = payments(s, 120)
    done = HELD_OUT["offset-advanced"].inject(s)
    assert s.calls == [
        ("stop", "ledger-consumer"),  # Kafka moves a group's offsets only while it has no member
        ("committed", LEDGER_GROUP, 1),
        ("messages", 1, 120, 3),
        ("booked", ids),
        ("move", LEDGER_GROUP, 1, 123),
        ("start", "ledger-consumer"),  # started again as it was: no deploy
    ]
    assert done["offset_reset"] == {
        "group": "ledger",
        "topic": "provider-events",
        "partition": 1,
        "from": 120,
        "to": 123,
    }
    assert [item["event_id"] for item in done["skipped"]] == ids and done["skipped_cents"] == 3_000
    assert (done["tries"], done["passed_over"]) == (1, [])
    assert "redeployed" not in done  # so a run says its cause is not a deploy (klaxon.fault_runs)
    assert s.notes == {"offset-advanced": {"partition": 1, "first_skipped": 120}}


def test_clearing_held_out_fault_1_replays_from_the_first_skipped_event():
    s = HeldOutStack(place=120)
    payments(s, 120)
    HELD_OUT["offset-advanced"].inject(s)
    s.kafka.place = 140  # the consumer read on past the gap meanwhile
    s.calls.clear()
    done = HELD_OUT["offset-advanced"].clear(s)
    assert s.calls == [
        ("stop", "ledger-consumer"),
        ("committed", LEDGER_GROUP, 1),
        ("move", LEDGER_GROUP, 1, 120),  # his remedy: back to the first skipped position; the handler is idempotent
        ("start", "ledger-consumer"),
    ]
    assert done == {
        "replayed": {"group": "ledger", "topic": "provider-events", "partition": 1},
        "from": 120,
        "was_at": 140,
        "from_the_note": True,
    }
    assert s.notes == {}


def test_clearing_held_out_fault_1_in_another_process_replays_from_the_earliest_offset_kafka_keeps():
    s = HeldOutStack(place=140)
    s.kafka.first_kept = 7
    done = HELD_OUT["offset-advanced"].clear(s)
    assert ("move", LEDGER_GROUP, 1, 7) in s.calls and (done["from"], done["from_the_note"]) == (7, False)
    s = HeldOutStack(place=0)  # nothing read yet: nothing to read again
    done = HELD_OUT["offset-advanced"].clear(s)
    assert [call[0] for call in s.calls] == ["stop", "committed", "start"] and done["from"] == 0
    s = HeldOutStack(place=110)  # someone moved it back further already: a replay never moves it forward
    s.notes["offset-advanced"] = {"partition": 1, "first_skipped": 120}
    done = HELD_OUT["offset-advanced"].clear(s)
    assert [call[0] for call in s.calls] == ["stop", "committed", "start"] and (done["from"], done["was_at"]) == (
        110,
        110,
    )


def refund(s, offset):
    s.kafka.log[offset] = event(offset, "refund.succeeded")


def same_event(s, offset):
    s.kafka.log[offset] = event(offset - 1)


def sent_again(s, offset):
    s.attempts.append({"event_id": f"evt_{offset:06d}", "attempt": 2, "status": 200, "ack_lost": False})


def ack_lost(s, offset):
    s.attempts[offset - 120]["ack_lost"] = True


def refused(s, offset):
    s.attempts[offset - 120]["status"] = 500


def booked(s, offset):
    s.booked_already[f"evt_{offset:06d}"] = 1


def unreadable(s, offset):
    s.kafka.log[offset] = None


NOT_ACKED = "evt_000121 was not delivered once and acknowledged: the provider would send it again"


@pytest.mark.parametrize(
    "spoil, why",
    [
        (refund, "offset 121 is a refund.succeeded event, not a payment's"),
        (same_event, "the same event is there twice"),
        (sent_again, NOT_ACKED),
        (ack_lost, NOT_ACKED),
        (refused, NOT_ACKED),
        (booked, "evt_000121 is booked already"),
        (unreadable, "offset 121 is not an event the ledger books: no message body"),
    ],
)
def test_held_out_fault_1_passes_over_three_messages_whose_loss_would_not_last(spoil, why):
    """Only three payments the ledger would never book otherwise: not a refund, nothing the provider sends again, and
    nothing booked already. Else the consumer books them, and the next three are tried."""
    s = HeldOutStack(place=120)
    payments(s, 120)
    spoil(s, 121)
    s.kafka.reaches = [123]
    ids = payments(s, 123)
    done = HELD_OUT["offset-advanced"].inject(s)
    assert done["passed_over"] == [{"from": 120, "why": why}] and done["tries"] == 2
    assert (done["offset_reset"]["from"], done["offset_reset"]["to"]) == (123, 126)
    assert [item["event_id"] for item in done["skipped"]] == ids
    assert [call for call in s.calls if call[0] in ("stop", "start", "move", "sleep")] == [
        ("stop", "ledger-consumer"),
        ("start", "ledger-consumer"),
        ("sleep", faults.CATCH_UP_SECONDS),
        ("stop", "ledger-consumer"),
        ("move", LEDGER_GROUP, 1, 126),
        ("start", "ledger-consumer"),
    ]


def test_held_out_fault_1_waits_for_the_provider_to_record_its_attempts():
    s = HeldOutStack(place=120)
    payments(s, 120)
    s.deliveries_late = 2  # Kafka has an event before the provider has our answer
    done = HELD_OUT["offset-advanced"].inject(s)
    assert s.calls.count(("sleep", 0.5)) == 2 and done["tries"] == 1


def test_held_out_fault_1_gives_up_after_its_tries_and_leaves_the_ledger_running():
    s = HeldOutStack(place=120)
    payments(s, 120)
    s.deliveries_late = 1_000  # never recorded
    with pytest.raises(faults.FaultError, match=f"no three payments to skip in {faults.SKIP_TRIES} tries"):
        HELD_OUT["offset-advanced"].inject(s)
    stops = [call for call in s.calls if call[0] in ("stop", "start")]
    assert stops == [("stop", "ledger-consumer"), ("start", "ledger-consumer")] * faults.SKIP_TRIES
    assert s.calls.count(("sleep", 0.5)) == faults.SKIP_TRIES * faults.DELIVERIES_SECONDS / 0.5
    assert not [call for call in s.calls if call[0] == "move"] and s.notes == {}


def test_held_out_fault_1_starts_the_ledger_again_whatever_fails():
    s = HeldOutStack(place=120)
    s.kafka.fail = faults.FaultError("partition 1 did not get 3 new messages within 30 s: is the traffic on?")
    with pytest.raises(faults.FaultError, match="is the traffic on"):
        HELD_OUT["offset-advanced"].inject(s)
    assert s.calls[0] == ("stop", "ledger-consumer") and s.calls[-1] == ("start", "ledger-consumer")
    assert s.notes == {}


def test_held_out_fault_2_deploys_its_decoy_then_revokes_the_ledgers_read_and_clearing_grants_it_back():
    s = HeldOutStack()
    done = HELD_OUT["read-permission-lost"].inject(s)
    assert s.calls == [
        ("redeploy", "payments-api", API_GOOD | {"API_LOG_LEVEL": "debug"}),  # his decoy, a few seconds first
        ("sleep", 5.0),
        ("revoke read", "ledger-consumer"),
    ]
    assert done == {
        "decoy": {"deployed": "payments-api", "API_LOG_LEVEL": "debug"},
        "decoy_lead_seconds": 5.0,
        "revoked": {"principal": "User:ledger-consumer", "operation": "READ", "topic": "provider-events"},
    }
    assert "redeployed" not in done and s.kafka.may_read is False  # the decoy is not the cause
    s.calls.clear()
    cleared = HELD_OUT["read-permission-lost"].clear(s)
    assert s.calls == [("grant read", "ledger-consumer"), ("redeploy", "payments-api", API_GOOD)]
    assert cleared == {
        "granted": {"principal": "User:ledger-consumer", "operation": "READ", "topic": "provider-events"},
        "decoy_rolled_back": {"deployed": "payments-api", "API_LOG_LEVEL": "info"},
    }
    assert "redeployed" not in cleared and s.kafka.may_read is True


def test_the_decoy_is_a_setting_a_deploy_accepts_and_no_known_bad_one():
    assert deploys.check_settings("payments-api", API_GOOD | faults.DECOY) == API_GOOD | {"API_LOG_LEVEL": "debug"}
    assert deploys.known_bad(API_GOOD | faults.DECOY) == []


def test_held_out_fault_2_with_nothing_to_revoke_rolls_its_decoy_back():
    s = HeldOutStack()
    s.kafka.may_read = False
    with pytest.raises(faults.FaultError, match="no READ permission"):
        HELD_OUT["read-permission-lost"].inject(s)
    assert s.calls[-1] == ("redeploy", "payments-api", API_GOOD)  # never half a fault


def test_clearing_held_out_fault_2_rolls_the_decoy_back_whatever_kafka_does():
    s = HeldOutStack()
    s.kafka.fail = KafkaException("made up: the broker is down")
    with pytest.raises(KafkaException):
        HELD_OUT["read-permission-lost"].clear(s)
    assert s.calls == [("grant read", "ledger-consumer"), ("redeploy", "payments-api", API_GOOD)]
    s = HeldOutStack()
    s.kafka.may_read = False
    s.kafka.grant_read = lambda service: None  # Kafka keeps no ACL
    with pytest.raises(faults.FaultError, match="still has no READ permission"):
        HELD_OUT["read-permission-lost"].clear(s)
    assert s.calls == [("redeploy", "payments-api", API_GOOD)]


def test_the_held_out_faults_are_kept_apart_from_the_six_and_found_by_name():
    assert list(HELD_OUT) == ["offset-advanced", "read-permission-lost"] and len(FAULTS) == 6
    assert not set(HELD_OUT) & set(FAULTS)
    for name, fault in HELD_OUT.items():
        assert faults.get(name) is fault and fault.title and fault.cause and fault.symptoms and fault.remedy
        assert fault.describe()["name"] == name and fault.recorded(5) == faults.Recorded(fault.cause, fault.remedy)
    assert {name: fault.expected_money for name, fault in HELD_OUT.items()} == {
        "offset-advanced": {"during": "failed", "after": "passed", "quiet": "passed"},  # the replay books them
        "read-permission-lost": {"during": "could not run", "after": "passed", "quiet": "passed"},  # the backlog drains
    }
    with pytest.raises(KeyError, match="pool-exhaustion, offset-advanced, read-permission-lost"):
        faults.get("disk-full")


def test_each_held_out_fault_keeps_his_title_cause_and_remedy_word_for_word():
    """His file's words (its SHA-256 is in docs/HELD-OUT.md): the rule grades against this cause, so it never
    changes."""
    first, second = HELD_OUT["offset-advanced"], HELD_OUT["read-permission-lost"]
    assert first.title == "Ledger consumer offset accidentally advanced"
    assert first.cause == (
        "The ledger consumer's committed Kafka offset was accidentally advanced past three unbooked events. This is an"
        " offset-management error, not a deduplication failure or a stuck consumer."
    )
    assert first.remedy == (
        "Reset the ledger consumer group offset to the first skipped position on partition 1. Replay the retained"
        " events using the idempotent handler and run the money check again."
    )
    assert second.title == "Ledger consumer loses Kafka read permission"
    assert second.cause == (
        "The Kafka READ permission for the ledger-consumer principal was revoked. The recent payments-api deployment"
        " is an unrelated decoy. The ledger container itself is healthy, but Kafka authorization errors prevent it"
        " from consuming events."
    )
    assert second.remedy == (
        "Restore READ permission for the ledger-consumer principal on provider-events. Allow the consumer to"
        " reconnect and drain the backlog, then run the money check."
    )


def test_the_cli_lists_the_held_out_faults_after_the_six(capsys):
    assert faults.main(["list"]) == 0
    out = capsys.readouterr().out
    named = [line.split(":")[0] for line in out.splitlines() if line and not line.startswith(" ")]
    assert named == [*FAULTS, *HELD_OUT]


def test_a_held_out_fault_that_fails_says_how_to_clear_what_is_left(monkeypatch, capsys):
    s = HeldOutStack()
    s.kafka.fail = faults.FaultError("partition 1 did not get 3 new messages within 30 s: is the traffic on?")
    monkeypatch.setattr(faults, "LocalStack", lambda: s)
    assert faults.main(["inject", "offset-advanced"]) == 2
    err = capsys.readouterr().err
    assert "Could not inject offset-advanced: partition 1 did not get 3 new messages" in err
    assert "make fault-clear FAULT=offset-advanced" in err and s.calls[-1] == ("start", "ledger-consumer")


def test_a_stop_and_a_start_are_not_deploys_and_act_only_on_this_macs_project():
    seen = []
    s = LocalStack(compose=lambda *args, env=None: seen.append(args) or "", ensure_local=lambda: seen.append("local"))
    s.stop("ledger-consumer")
    s.start("ledger-consumer")
    assert seen == [
        "local",
        ("stop", "ledger-consumer"),
        "local",
        ("start", "--wait", "--wait-timeout", "60", "ledger-consumer"),
    ]
    assert DeployLog().records() == []  # nothing recreated, nothing logged


def test_the_providers_attempts_are_read_one_by_one():
    asked = []

    def handler(request: httpx.Request) -> httpx.Response:
        asked.append(str(request.url))
        return httpx.Response(200, json={"stats": {}, "attempts": [{"event_id": "evt_000001", "status": 200}]})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://127.0.0.1:8081")
    assert LocalStack(http=http, compose=None, ensure_local=None).deliveries() == [
        {"event_id": "evt_000001", "status": 200}
    ]
    assert asked == ["http://127.0.0.1:8081/admin/deliveries?attempts=true"]


# The Kafka the held-out faults change, against a made-up admin client and reader.


class Done:
    """A finished future, as the admin client's calls return them."""

    def __init__(self, value=None, error: Exception | None = None) -> None:
        self.value, self.error = value, error

    def result(self, timeout=None):
        if self.error is not None:
            raise self.error
        return self.value


def fields(acl) -> tuple:
    return (
        acl.restype,
        acl.name,
        acl.resource_pattern_type,
        acl.principal,
        acl.host,
        acl.operation,
        acl.permission_type,
    )


def read_acl(principal: str) -> AclBinding:
    return AclBinding(
        ResourceType.TOPIC,
        "provider-events",
        ResourcePatternType.LITERAL,
        principal,
        "*",
        AclOperation.READ,
        AclPermissionType.ALLOW,
    )


class FakeAdmin:
    def __init__(self) -> None:
        self.places: dict[int, int] = {1: 120}  # the ledger group's committed offsets
        self.ends: dict[int, int] = {1: 130}
        self.firsts: dict[int, int] = {1: 4}
        self.refusals = 0  # how many offset changes Kafka refuses first: the group still has a member
        self.partition_refusals = 0  # the same, said for the partition in an answer that is not an error
        self.ignores = False
        self.altered: list[tuple] = []
        self.acls = [read_acl("User:ledger-consumer"), read_acl("User:payment-confirmer")]  # as kafka-init grants
        self.asked: list = []

    def list_consumer_group_offsets(self, asked, request_timeout):
        (group,) = asked
        found = [
            TopicPartition(tp.topic, tp.partition, self.places.get(tp.partition, -1001))
            for tp in group.topic_partitions
        ]
        return {group.group_id: Done(ConsumerGroupTopicPartitions(group.group_id, found))}

    def alter_consumer_group_offsets(self, asked, request_timeout):
        (group,) = asked
        self.altered.append((group.group_id, [(tp.topic, tp.partition, tp.offset) for tp in group.topic_partitions]))
        if self.refusals:
            self.refusals -= 1
            return {group.group_id: Done(error=KafkaException("made up: the group is not empty"))}
        if self.partition_refusals:
            self.partition_refusals -= 1
            refused = type("Refused", (), {"error": "made up: the group is not empty"})
            return {group.group_id: Done(type("Answer", (), {"topic_partitions": [refused]}))}
        for tp in group.topic_partitions:
            if not self.ignores:
                self.places[tp.partition] = tp.offset
        return {group.group_id: Done(group)}

    def list_offsets(self, asked, request_timeout):
        ((tp, spec),) = asked.items()
        offsets = self.ends if spec is OffsetSpec.latest() else self.firsts
        return {tp: Done(type("Listed", (), {"offset": offsets[tp.partition]}))}

    def describe_acls(self, wanted, request_timeout):
        self.asked.append(wanted)
        return Done([acl for acl in self.acls if fields(acl) == fields(wanted)])

    def delete_acls(self, wanted, request_timeout):
        (acl,) = wanted
        self.asked.append(acl)
        gone = [binding for binding in self.acls if fields(binding) == fields(acl)]
        self.acls = [binding for binding in self.acls if binding not in gone]
        return {acl: Done(gone)}

    def create_acls(self, acls, request_timeout):
        (acl,) = acls
        self.asked.append(acl)
        if all(fields(binding) != fields(acl) for binding in self.acls):
            self.acls.append(acl)
        return {acl: Done(None)}


class Message:
    def __init__(self, offset: int, value: bytes | None) -> None:
        self._offset, self._value = offset, value

    def error(self):
        return None

    def offset(self):
        return self._offset

    def value(self):
        return self._value


class FakeReader:
    def __init__(self, config: dict, log: dict[int, bytes]) -> None:
        self.config, self.log, self.assigned, self.closed, self.next = config, log, None, False, 0

    def assign(self, partitions):
        (tp,) = partitions
        self.assigned, self.next = (tp.topic, tp.partition, tp.offset), tp.offset

    def poll(self, timeout):
        if self.next not in self.log:
            return None
        self.next += 1
        return Message(self.next - 1, self.log[self.next - 1])

    def close(self):
        self.closed = True


@pytest.mark.parametrize("bootstrap", ["10.0.0.5:9094", "127.0.0.1:9094,kafka.example.com:9092", "kafka:9092"])
def test_the_held_out_faults_change_kafka_only_on_this_mac(bootstrap):
    with pytest.raises(ValueError, match="only this Mac"):
        faults.Kafka(bootstrap)
    made = []
    faults.Kafka("127.0.0.1:9094", admin=made.append, consumer=made.append)
    assert made == []  # nothing connects until the first call


def test_kafka_moves_the_ledger_groups_offset_once_the_group_is_empty_and_checks_it_moved():
    admin, slept = FakeAdmin(), []
    kafka = faults.Kafka(admin=lambda config: admin, sleep=slept.append, clock=lambda: 0.0)
    assert kafka.committed(LEDGER_GROUP, 1) == 120
    admin.refusals, admin.partition_refusals = 2, 1
    kafka.move(LEDGER_GROUP, 1, 123)
    assert admin.altered == [(LEDGER_GROUP, [(EVENTS_TOPIC, 1, 123)])] * 4 and slept == [1.0, 1.0, 1.0]
    assert kafka.committed(LEDGER_GROUP, 1) == 123
    with pytest.raises(faults.FaultError, match="no committed offset on partition 2"):
        kafka.committed(LEDGER_GROUP, 2)
    admin.ignores = True
    with pytest.raises(faults.FaultError, match="did not move to 126"):
        kafka.move(LEDGER_GROUP, 1, 126)
    admin.refusals, times = 100, iter([0.0, 0.0, 25.0])
    kafka = faults.Kafka(admin=lambda config: admin, sleep=slept.append, clock=lambda: next(times))
    with pytest.raises(KafkaException, match="not empty"):
        kafka.move(LEDGER_GROUP, 1, 126)  # still a member after 20 s: given up


def test_kafka_reads_messages_with_a_reader_of_its_own_that_commits_nothing():
    admin, readers = FakeAdmin(), []
    admin.ends[1] = 121  # two of the three are not written yet
    log = {120: b"a", 121: b"b", 122: b"c", 123: b"d"}

    def reader(config):
        readers.append(FakeReader(config, log))
        return readers[-1]

    def written(seconds):
        admin.ends[1] += 1

    kafka = faults.Kafka(admin=lambda config: admin, consumer=reader, sleep=written, clock=lambda: 0.0)
    assert (kafka.end(1), kafka.earliest(1)) == (121, 4)
    assert kafka.messages(1, 120, 3, 30.0) == [(120, b"a"), (121, b"b"), (122, b"c")]
    (used,) = readers
    assert used.assigned == ("provider-events", 1, 120) and used.closed
    assert used.config["enable.auto.commit"] is False and used.config["group.id"].startswith("klaxon-faults-")
    admin.ends[1], times = 0, iter([0.0, 31.0])
    kafka = faults.Kafka(admin=lambda config: admin, consumer=reader, sleep=lambda s: None, clock=lambda: next(times))
    with pytest.raises(faults.FaultError, match="did not get 3 new messages within 30 s: is the traffic on"):
        kafka.messages(1, 120, 3, 30.0)


def test_the_acl_held_out_fault_2_revokes_is_the_ledgers_read_on_provider_events_and_no_other():
    admin = FakeAdmin()
    kafka = faults.Kafka(admin=lambda config: admin)
    assert kafka.can_read("ledger-consumer") is True
    assert kafka.revoke_read("ledger-consumer") == 1 and kafka.revoke_read("ledger-consumer") == 0
    assert kafka.can_read("ledger-consumer") is False
    assert [fields(acl) for acl in admin.acls] == [fields(read_acl("User:payment-confirmer"))]  # the confirmer's stays
    kafka.grant_read("ledger-consumer")
    assert kafka.can_read("ledger-consumer") is True
    for acl in admin.asked:
        assert fields(acl) == fields(read_acl("User:ledger-consumer"))
    assert [type(acl) for acl in admin.asked] == [
        AclBindingFilter,
        AclBindingFilter,
        AclBindingFilter,
        AclBindingFilter,
        AclBinding,
        AclBindingFilter,
    ]
