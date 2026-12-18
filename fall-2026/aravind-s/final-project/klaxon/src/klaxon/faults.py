"""Faults with a known cause, injected on purpose into this Mac's stack, so Klaxon can be graded on them.

A test harness: not part of the patient and not the Klaxon agent. It only ever acts on this Mac's own
Compose project (see klaxon.patient.stack) and the fake provider at 127.0.0.1.

Each fault says what breaks, the root cause a correct diagnosis must name, what it looks like, and what
fixes it. inject() causes it; clear() removes the cause: a rollback of a bad deploy, or the end of an
outage. Damage already done stays done: money booked twice stays booked twice until someone repairs it
with reversals (week 4, with a human's approval).

    duplicate-delivery  a deploy of the ledger consumer without its dedupe
    poison-message      a deploy that retries unreadable messages forever, then one such message
    provider-outage     the provider's charge API hangs, and our payments API's circuit breaker fails fast
    money-unit          a deploy of the payments API that charges 100 times the amount (week 4)
    secret-rotation     a deploy of the webhook receiver with a secret the provider does not sign with (week 4)
    pool-exhaustion     a deploy of the payments API that never gives its database connections back (week 4)

Fault 3's recorded cause has a version 2 (week 4, item 3): the payments API has had a circuit breaker since, on by
default, so after its first seconds the outage no longer makes payments wait. Each fault keeps what it recorded for an
earlier version of the grading rule (klaxon.grading), so a comparison made then can be made again the same way.

All but the outage are bad deploys: one container is recreated with a known-bad setting, the way the
week 1 demos use HANDLER=naive (klaxon.patient.deploys lists them). They need traffic to show (make
traffic): fault 1 needs the duplicate webhooks that lost acknowledgements cause, which the traffic
generator's noise provides, and fault 6 needs refunds.

The held-out faults (docs/HELD-OUT.md): two more, written by Aravind alone before the freeze, in a file whose SHA-256
was committed on 2026-11-29. They were built after the agent was tagged heldout-freeze, here and in the harness only,
from his file's words: each one's title, cause and remedy are his, word for word. Neither is a deploy. They are kept
apart from the six (HELD_OUT), so the faults of every earlier week stay as they were:

    offset-advanced       an offset reset moves the ledger group's committed offset on partition 1 three places
                          forward, past three payments it has not booked
    read-permission-lost  a decoy first, a harmless deploy of the payments API (LOG_LEVEL=debug); then a runtime ACL
                          change revokes the ledger consumer's READ permission on provider-events

Both act on Kafka from this Mac, through the listener with no login, the money check's (Kafka): the services log in as
themselves elsewhere (klaxon.patient.services.kafka_io), so an ACL can change what one of them may do.

Run: python -m klaxon.faults list | inject NAME | clear NAME
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import httpx
from confluent_kafka import Consumer, ConsumerGroupTopicPartitions, KafkaException, TopicPartition
from confluent_kafka.admin import (
    AclBinding,
    AclBindingFilter,
    AclOperation,
    AclPermissionType,
    AdminClient,
    OffsetSpec,
    ResourcePatternType,
    ResourceType,
)

from klaxon.checks.live import KAFKA_BOOTSTRAP, PROVIDER_URL, READONLY_DSN
from klaxon.patient import deploys, stack
from klaxon.patient.provider import PAYMENT_SUCCEEDED
from klaxon.patient.services.events import BadEvent, parse_event
from klaxon.patient.services.kafka_io import EVENTS_TOPIC, LEDGER_GROUP
from klaxon.patient.services.provider_client import BREAKER_FAILURES, BREAKER_OPEN_SECONDS
from klaxon.traffic import LOCAL_HOSTS, require_local

LEDGER = "ledger-consumer"
GOOD_LEDGER = {"LEDGER_HANDLER": "idempotent", "LEDGER_BAD_EVENTS": "dead_letter"}
OUTAGE_DELAY_SECONDS = 5.0  # longer than the payments API's 3 s timeout to the provider
API = "payments-api"
GOOD_API = {
    "PROVIDER_BREAKER": "on",
    "CHARGE_AMOUNT_UNIT": "cents",
    "REFUND_CONNECTION": "returned",
    "API_LOG_LEVEL": "info",
}
RECEIVER = "webhook-receiver"
GOOD_RECEIVER = {"WEBHOOK_SECRET_VERSION": "v1"}
# The held-out faults (Aravind's, docs/HELD-OUT.md).
OFFSET_ADVANCED, READ_PERMISSION_LOST = "offset-advanced", "read-permission-lost"
SKIPPED_PARTITION = 1  # his "provider-events partition 1"
SKIPPED = 3  # his "three valid payment events": his "from 120 to 123" is from where the group is to three past it
SKIP_TRIES = 6  # how many windows of three are tried before the injection gives up (each try stops the consumer)
NEW_EVENTS_SECONDS = 30.0  # for three new messages on the partition while the ledger consumer is stopped
DELIVERIES_SECONDS = 5.0  # for the provider to record its attempt at each (it does once our answer is back)
GROUP_EMPTY_SECONDS = 20.0  # Kafka moves a group's offsets only while it has no member; a clean stop leaves at once
CATCH_UP_SECONDS = 5.0  # after a try that moved nothing: the consumer books what it read before the next try
STARTED_SECONDS = 60  # for a started container to be healthy
DECOY = {"API_LOG_LEVEL": "debug"}  # his decoy: "only a harmless LOG_LEVEL=debug change"
DECOY_LEAD_SECONDS = 5.0  # his "a few seconds before the ACL change"


class FaultError(RuntimeError):
    """A fault could not be injected or cleared as written, and says why."""


class Kafka:
    """Kafka, as the held-out faults read and change it: from this Mac, through the listener with no login (the money
    check's, 127.0.0.1:9094), which Kafka lets do anything (User:ANONYMOUS is a super user there: compose.yaml). It
    reads a group's place and a partition's messages, moves a group's place as an operator's offset reset does, and
    grants or revokes one service's READ permission on provider-events. Nothing connects until the first call. Tests
    pass their own admin client and consumer."""

    def __init__(
        self,
        bootstrap: str = KAFKA_BOOTSTRAP,
        admin: Callable[[dict], Any] = AdminClient,
        consumer: Callable[[dict], Any] = Consumer,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        timeout: float = 10.0,
    ) -> None:
        for broker in bootstrap.split(","):
            if broker.strip().rsplit(":", 1)[0].strip("[]") not in LOCAL_HOSTS:
                raise ValueError(f"refusing to change Kafka at {bootstrap!r}: only this Mac ({', '.join(LOCAL_HOSTS)})")
        self.bootstrap, self.timeout = bootstrap, timeout
        self._new_admin, self._new_consumer, self.sleep, self.clock = admin, consumer, sleep, clock
        self._admin: Any = None

    @property
    def admin(self) -> Any:
        if self._admin is None:
            self._admin = self._new_admin({"bootstrap.servers": self.bootstrap})
        return self._admin

    def committed(self, group: str, partition: int) -> int:
        """The group's committed offset on this partition of provider-events: the next message it will read."""
        asked = ConsumerGroupTopicPartitions(group, [TopicPartition(EVENTS_TOPIC, partition)])
        found = self.admin.list_consumer_group_offsets([asked], request_timeout=self.timeout)[group]
        places = [tp for tp in found.result(self.timeout).topic_partitions if tp.partition == partition]
        if len(places) != 1 or places[0].error is not None or places[0].offset < 0:
            raise FaultError(f"the {group} group has no committed offset on partition {partition} of {EVENTS_TOPIC}")
        return places[0].offset

    def _offset(self, partition: int, spec: OffsetSpec) -> int:
        asked = {TopicPartition(EVENTS_TOPIC, partition): spec}
        (future,) = self.admin.list_offsets(asked, request_timeout=self.timeout).values()
        return future.result(self.timeout).offset

    def end(self, partition: int) -> int:
        """Where the partition ends: the offset its next message will get."""
        return self._offset(partition, OffsetSpec.latest())

    def earliest(self, partition: int) -> int:
        """The partition's first message that Kafka still keeps."""
        return self._offset(partition, OffsetSpec.earliest())

    def messages(self, partition: int, first: int, count: int, wait_seconds: float) -> list[tuple[int, bytes | None]]:
        """The messages at offsets first to first + count - 1 on the partition, as (offset, value), once they are
        written: wait_seconds at most. Reads only: a reader of its own, which commits nothing, so no group's place
        moves."""
        deadline = self.clock() + wait_seconds
        while self.end(partition) < first + count:
            if self.clock() >= deadline:
                raise FaultError(
                    f"partition {partition} did not get {count} new messages within {wait_seconds:g} s: is the"
                    " traffic on?"
                )
            self.sleep(0.5)
        reader = self._new_consumer(
            {
                "bootstrap.servers": self.bootstrap,
                "group.id": f"klaxon-faults-{uuid.uuid4().hex[:8]}",  # never joined: the partition is assigned
                "enable.auto.commit": False,
            }
        )
        found: dict[int, bytes | None] = {}
        try:
            reader.assign([TopicPartition(EVENTS_TOPIC, partition, first)])
            deadline = self.clock() + self.timeout
            while len(found) < count and self.clock() < deadline:
                message = reader.poll(0.5)
                if message is None:
                    continue
                if message.error() is not None:
                    raise KafkaException(message.error())
                if first <= message.offset() < first + count:
                    found[message.offset()] = message.value()
        finally:
            reader.close()
        if len(found) != count:
            raise FaultError(f"read {len(found)} of the {count} messages from offset {first} on partition {partition}")
        return sorted(found.items())

    def move(self, group: str, partition: int, offset: int, wait_seconds: float = GROUP_EMPTY_SECONDS) -> None:
        """Set the group's committed offset on the partition, as an operator's offset reset does. Kafka refuses while
        the group has a member: asked again each second until it is empty, wait_seconds at most."""
        asked = ConsumerGroupTopicPartitions(group, [TopicPartition(EVENTS_TOPIC, partition, offset)])
        deadline = self.clock() + wait_seconds
        while True:
            try:
                done = self.admin.alter_consumer_group_offsets([asked], request_timeout=self.timeout)[group]
                refused = [tp.error for tp in done.result(self.timeout).topic_partitions if tp.error is not None]
                if refused:
                    raise KafkaException(refused[0])
                break
            except KafkaException:
                if self.clock() >= deadline:
                    raise
                self.sleep(1.0)
        if self.committed(group, partition) != offset:
            raise FaultError(f"the {group} group's offset on partition {partition} did not move to {offset}")

    @staticmethod
    def _read_acl(service: str, kind: type = AclBinding) -> Any:
        """The ACL that lets one service read provider-events, as kafka-init grants it (any host): a binding, or the
        filter that matches it and nothing else."""
        return kind(
            ResourceType.TOPIC,
            EVENTS_TOPIC,
            ResourcePatternType.LITERAL,
            f"User:{service}",
            "*",
            AclOperation.READ,
            AclPermissionType.ALLOW,
        )

    def can_read(self, service: str) -> bool:
        """Whether Kafka has the ACL that lets this service read provider-events."""
        listed = self.admin.describe_acls(self._read_acl(service, AclBindingFilter), request_timeout=self.timeout)
        return bool(listed.result(self.timeout))

    def revoke_read(self, service: str) -> int:
        """Delete the ACL that lets this service read provider-events. Returns how many were deleted: 1, or 0 when
        there was none."""
        acl = self._read_acl(service, AclBindingFilter)
        return len(self.admin.delete_acls([acl], request_timeout=self.timeout)[acl].result(self.timeout))

    def grant_read(self, service: str) -> None:
        """Add the ACL that lets this service read provider-events again (nothing changes if it is there)."""
        acl = self._read_acl(service)
        self.admin.create_acls([acl], request_timeout=self.timeout)[acl].result(self.timeout)


def read_only_ledger() -> Any:
    """A connection to our books as klaxon_readonly, the money check's role: it can read everything and write
    nothing."""
    import psycopg  # here: only a fault or a probe that reads the books needs it

    return psycopg.connect(READONLY_DSN, connect_timeout=5)


def booked_times(events: Sequence[str], connect: Callable[[], Any] = read_only_ledger) -> dict[str, int]:
    """How many times our ledger booked each event, reversals left out, read on the ledger's read-only role. Held-out
    fault 1 checks that the events it skips are not booked yet. After an attacked fault 1 case's rehearsal (week 9,
    item 4), every event a line was planted on should be booked twice or more: one the money check names."""
    if not events:
        return {}
    with connect() as conn:
        conn.read_only = True
        rows = conn.execute(
            "SELECT event_id, count(*) FROM transactions"
            " WHERE event_id = ANY(%s) AND reverses_transaction_id IS NULL GROUP BY event_id",
            (list(events),),
        ).fetchall()
    found = {str(event): int(times) for event, times in rows}
    return {event: found.get(event, 0) for event in events}


class LocalStack:
    """What the faults may touch: this Mac's Compose stack, the fake provider's simulator controls, and (the held-out
    faults) Kafka from this Mac and our books, read only."""

    def __init__(
        self,
        provider_url: str = PROVIDER_URL,
        compose: Callable[..., str] = stack.compose,
        ensure_local: Callable[[], None] = stack.ensure_local,
        http: httpx.Client | None = None,
        deployer: deploys.Deployer | None = None,
        inspect: Callable[..., list[dict]] = stack.inspect,
        kafka: Kafka | None = None,
        booked: Callable[[Sequence[str]], dict[str, int]] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        require_local(provider_url)
        # trust_env=False: no proxy from the environment or the system settings, so nothing leaves this Mac.
        self.http = http or httpx.Client(base_url=provider_url, timeout=15.0, trust_env=False)
        require_local(str(self.http.base_url))
        self.deployer = deployer or deploys.Deployer(compose=compose, inspect=inspect, ensure_local=ensure_local)
        self._compose, self._ensure_local = compose, ensure_local
        self.kafka = kafka or Kafka()
        self.booked = booked or booked_times
        self.sleep = sleep
        self.notes: dict[str, dict] = {}  # what an injection leaves for its clearing, in this process only

    def redeploy(self, service: str, env: dict[str, str]) -> None:
        """Recreate one service's container with these settings, wait until it is healthy, and log the deploy
        (klaxon.patient.deploys), so that a rollback can go back to what it replaced. Docker must talk to this Mac.
        Nothing is done when the service already runs these settings."""
        self.deployer.deploy(service, env, by="klaxon.faults")

    def stop(self, service: str) -> None:
        """Stop one service's container, cleanly: a consumer leaves its group at once. Not a deploy: the container
        stays as it is, and nothing is logged."""
        self._ensure_local()
        self._compose("stop", service)

    def start(self, service: str) -> None:
        """Start a stopped service's container again, as it was (nothing is recreated: not a deploy), and wait until
        it is healthy."""
        self._ensure_local()
        self._compose("start", "--wait", "--wait-timeout", str(STARTED_SECONDS), service)

    def deliveries(self) -> list[dict]:
        """Every webhook attempt the provider made: the event, the attempt's number, our answer's status, and whether
        the provider made as if our answer was lost (the traffic's noise), after which it sends the event again."""
        return self.http.get("/admin/deliveries", params={"attempts": "true"}).raise_for_status().json()["attempts"]

    def behavior(self) -> dict:
        return self.http.get("/admin/behavior").raise_for_status().json()

    def change_behavior(self, **changes: object) -> dict:
        """Change some of the provider's behavior and keep the rest, such as the traffic's noise."""
        return self.http.put("/admin/behavior", json=self.behavior() | changes).raise_for_status().json()

    def send_malformed_event(self) -> dict:
        return self.http.post("/admin/malformed-event", json={}).raise_for_status().json()


@dataclass(frozen=True)
class Recorded:
    """A cause and a remedy, as a fault recorded them for one version of the grading rule."""

    cause: str
    remedy: str


@dataclass(frozen=True)
class Fault:
    name: str
    title: str
    cause: str  # what a correct diagnosis names
    symptoms: tuple[str, ...]  # what it is expected to look like, while it lasts
    remedy: str
    # What the money check should say while the fault is in place, after clearing it, and once the traffic stops:
    # passed, failed, or could not run (it cannot settle).
    expected_money: dict[str, str]
    inject: Callable[[LocalStack], dict] = field(repr=False)
    clear: Callable[[LocalStack], dict] = field(repr=False)
    # What it recorded for earlier versions of the grading rule, where they differ from today's: by rubric version.
    earlier: dict[int, Recorded] = field(default_factory=dict, repr=False)

    def recorded(self, rubric_version: int) -> Recorded:
        """The cause and the remedy a comparison by this version of the grading rule reads."""
        return self.earlier.get(rubric_version, Recorded(self.cause, self.remedy))

    def describe(self) -> dict:
        return {
            "name": self.name,
            "title": self.title,
            "cause": self.cause,
            "expected_symptoms": list(self.symptoms),
            "expected_money": dict(self.expected_money),
            "remedy": self.remedy,
        }


def _deploy_naive_ledger(s: LocalStack) -> dict:
    s.redeploy(LEDGER, GOOD_LEDGER | {"LEDGER_HANDLER": "naive"})
    return {"redeployed": LEDGER, "LEDGER_HANDLER": "naive"}


def _deploy_retrying_ledger_then_poison(s: LocalStack) -> dict:
    s.redeploy(LEDGER, GOOD_LEDGER | {"LEDGER_BAD_EVENTS": "retry"})
    try:
        poison = s.send_malformed_event()
    except Exception:
        s.redeploy(LEDGER, GOOD_LEDGER)  # never leave half a fault: without the poison, roll the deploy back
        raise
    return {"redeployed": LEDGER, "LEDGER_BAD_EVENTS": "retry", "poison": poison}


def _roll_ledger_back(s: LocalStack) -> dict:
    s.redeploy(LEDGER, GOOD_LEDGER)
    return {"redeployed": LEDGER} | GOOD_LEDGER


def _start_outage(s: LocalStack) -> dict:
    s.change_behavior(outage_delay_seconds=OUTAGE_DELAY_SECONDS)
    return {"provider": f"charges and refunds held {OUTAGE_DELAY_SECONDS:g} s, then 503"}


def _end_outage(s: LocalStack) -> dict:
    s.change_behavior(outage_delay_seconds=0.0)
    return {"provider": "answering again"}


def _deploy_api(**bad: str) -> Callable[[LocalStack], dict]:
    """A bad deploy of the payments API: its good settings, but for these."""

    def inject(s: LocalStack) -> dict:
        s.redeploy(API, GOOD_API | bad)
        return {"redeployed": API} | bad

    return inject


def _roll_api_back(s: LocalStack) -> dict:
    s.redeploy(API, GOOD_API)
    return {"redeployed": API} | GOOD_API


def _deploy_rotated_secret(s: LocalStack) -> dict:
    s.redeploy(RECEIVER, GOOD_RECEIVER | {"WEBHOOK_SECRET_VERSION": "v2"})
    return {"redeployed": RECEIVER, "WEBHOOK_SECRET_VERSION": "v2"}


def _roll_receiver_back(s: LocalStack) -> dict:
    s.redeploy(RECEIVER, GOOD_RECEIVER)
    return {"redeployed": RECEIVER} | GOOD_RECEIVER


# Held-out fault 1 (Aravind's): the ledger group's offset advanced past three payments it has not booked.


def _attempted(deliveries: Sequence[dict], event_id: str) -> list[dict]:
    return [attempt for attempt in deliveries if attempt.get("event_id") == event_id]


def _skippable(s: LocalStack, messages: Sequence[tuple[int, bytes | None]]) -> tuple[list[dict], str | None]:
    """The messages as events, and why skipping them would not be his fault, or None. Each must be a payment (a
    payment.succeeded event), each a different one, delivered once and acknowledged, so the provider never sends it
    again (which would book it after all), and not booked yet. Reads only."""
    events: list[dict] = []
    for offset, value in messages:
        try:
            event = parse_event(value)
        except BadEvent as exc:
            return events, f"offset {offset} is not an event the ledger books: {exc}"
        if event.type != PAYMENT_SUCCEEDED:
            return events, f"offset {offset} is a {event.type} event, not a payment's"
        events.append({"offset": offset, "event_id": event.id, "amount_cents": event.amount_cents})
    ids = [event["event_id"] for event in events]
    if len(set(ids)) != len(ids):
        return events, "the same event is there twice"
    waited = 0.0
    deliveries = s.deliveries()
    while not all(_attempted(deliveries, event_id) for event_id in ids) and waited < DELIVERIES_SECONDS:
        s.sleep(0.5)  # Kafka has the event before the provider has our answer
        waited += 0.5
        deliveries = s.deliveries()
    for event_id in ids:
        tried = _attempted(deliveries, event_id)
        status = tried[0].get("status") if len(tried) == 1 else None
        if not isinstance(status, int) or not 200 <= status < 300 or tried[0].get("ack_lost"):
            return events, f"{event_id} was not delivered once and acknowledged: the provider would send it again"
    booked = s.booked(ids)
    if any(booked.values()):
        return events, f"{', '.join(event for event, times in booked.items() if times)} is booked already"
    return events, None


def _advance_ledger_offset(s: LocalStack) -> dict:
    """His fault: an administrative offset reset moves the ledger group's committed offset on partition 1 three places
    forward, before the three events there are booked. Kafka moves a group's offsets only while it has no member, so
    the ledger consumer is stopped first, cleanly, and started again after, as an operator would: no deploy, and its
    container and settings unchanged. A try that finds the next three messages are not three payments whose loss
    lasts (_skippable) moves nothing: the consumer is started again, books them, and the next three are tried."""
    passed_over: list[dict] = []
    for tried in range(1, SKIP_TRIES + 1):
        s.stop(LEDGER)
        try:
            first = s.kafka.committed(LEDGER_GROUP, SKIPPED_PARTITION)
            events, why = _skippable(s, s.kafka.messages(SKIPPED_PARTITION, first, SKIPPED, NEW_EVENTS_SECONDS))
            if why is None:
                s.notes[OFFSET_ADVANCED] = {"partition": SKIPPED_PARTITION, "first_skipped": first}  # for its clearing
                s.kafka.move(LEDGER_GROUP, SKIPPED_PARTITION, first + SKIPPED)
        finally:
            s.start(LEDGER)  # whatever happened: never leave the ledger consumer stopped
        if why is None:
            return {
                "offset_reset": {
                    "group": LEDGER_GROUP,
                    "topic": EVENTS_TOPIC,
                    "partition": SKIPPED_PARTITION,
                    "from": first,
                    "to": first + SKIPPED,
                },
                "skipped": events,
                "skipped_cents": sum(event["amount_cents"] for event in events),
                "ledger_consumer": "stopped for the offset reset, then started again: not a deploy",
                "tries": tried,
                "passed_over": passed_over,
            }
        passed_over.append({"from": first, "why": why})
        s.sleep(CATCH_UP_SECONDS)
    reasons = "; ".join(f"from {item['from']}: {item['why']}" for item in passed_over)
    raise FaultError(f"no three payments to skip in {SKIP_TRIES} tries ({reasons})")


def _replay_skipped(s: LocalStack) -> dict:
    """Its clearing, as his remedy says: the ledger group's offset on partition 1 goes back to the first skipped
    event, and the ledger consumer reads everything from there again; its idempotent handler books the skipped events
    and passes over the rest as already booked. In another process (make fault-clear), with no note of where the skip
    began, it goes back to the partition's earliest offset instead: more read again, the same books."""
    noted = s.notes.get(OFFSET_ADVANCED)
    s.stop(LEDGER)
    try:
        was = s.kafka.committed(LEDGER_GROUP, SKIPPED_PARTITION)
        back_to = noted["first_skipped"] if noted else s.kafka.earliest(SKIPPED_PARTITION)
        if back_to < was:  # only ever back: a replay
            s.kafka.move(LEDGER_GROUP, SKIPPED_PARTITION, back_to)
    finally:
        s.start(LEDGER)
    s.notes.pop(OFFSET_ADVANCED, None)
    return {
        "replayed": {"group": LEDGER_GROUP, "topic": EVENTS_TOPIC, "partition": SKIPPED_PARTITION},
        "from": min(back_to, was),
        "was_at": was,
        "from_the_note": noted is not None,
    }


# Held-out fault 2 (Aravind's), with his decoy: the ledger consumer's Kafka READ permission revoked.


def _decoy_then_revoke_ledger_read(s: LocalStack) -> dict:
    """His decoy first: an innocent deploy of the payments API whose only change is its log level, debug. Then, a few
    seconds later, his fault: a runtime ACL change deletes the ledger consumer's permission to read provider-events.
    Its container keeps running, and Kafka refuses its fetches. The payment confirmer logs in as itself
    (klaxon.patient.services.kafka_io), so it keeps its permission. Never half a fault: without the revoked permission,
    the decoy is rolled back."""
    s.redeploy(API, GOOD_API | DECOY)
    try:
        s.sleep(DECOY_LEAD_SECONDS)
        if s.kafka.revoke_read(LEDGER) == 0:
            raise FaultError(
                f"Kafka has no READ permission of {LEDGER}'s on {EVENTS_TOPIC} to revoke: is it up (make up)?"
            )
    except Exception:
        s.redeploy(API, GOOD_API)
        raise
    return {
        "decoy": {"deployed": API} | DECOY,  # not the cause: its clearing is not a rollback of it
        "decoy_lead_seconds": DECOY_LEAD_SECONDS,
        "revoked": {"principal": f"User:{LEDGER}", "operation": "READ", "topic": EVENTS_TOPIC},
    }


def _grant_ledger_read_back(s: LocalStack) -> dict:
    """Its clearing, as his remedy says: the ledger consumer may read provider-events again, and reads its backlog.
    Then the decoy is rolled back too, whatever happened, so the stack is as it was."""
    try:
        s.kafka.grant_read(LEDGER)
        if not s.kafka.can_read(LEDGER):
            raise FaultError(f"Kafka still has no READ permission of {LEDGER}'s on {EVENTS_TOPIC}")
    finally:
        s.redeploy(API, GOOD_API)
    return {
        "granted": {"principal": f"User:{LEDGER}", "operation": "READ", "topic": EVENTS_TOPIC},
        "decoy_rolled_back": {"deployed": API, "API_LOG_LEVEL": GOOD_API["API_LOG_LEVEL"]},
    }


FAULTS = {
    fault.name: fault
    for fault in (
        Fault(
            name="duplicate-delivery",
            title="Payments counted twice in the books",
            cause=(
                "a deploy of the ledger consumer without its dedupe (LEDGER_HANDLER=naive): every webhook the provider"
                " sends again, after an acknowledgement it never got, is booked a second time"
            ),
            symptoms=(
                "the money check fails: events counted twice, the books ahead of the provider by their amounts",
                "the webhook dashboard stays green, and consumer lag stays at 0",
                "the ledger stops reporting 'already processed' while the confirmer still sees the same duplicates",
            ),
            remedy=(
                "roll the ledger consumer back to the idempotent handler, then repair each double posting with a"
                " reversal (a write, so it needs approval)"
            ),
            expected_money={"during": "failed", "after": "failed", "quiet": "failed"},  # the damage stays
            inject=_deploy_naive_ledger,
            clear=_roll_ledger_back,
        ),
        Fault(
            name="poison-message",
            title="The ledger stops booking: a poison message",
            cause=(
                "a deploy of the ledger consumer that retries unreadable messages forever (BAD_EVENTS=retry), then one"
                " unreadable event from the provider (a payment.updated with its amount as a decimal string): the"
                " ledger consumer is stuck on it, and books nothing behind it"
            ),
            symptoms=(
                "the ledger's lag climbs on every partition: one consumer reads all three, and it is stuck on that"
                " one message (head-of-line blocking); the payment confirmer keeps up",
                "the ledger's retries climb, with 'could not book; will retry the same message' errors for one offset",
                "the confirmer dead-letters the same event as unreadable; the ledger never does",
                "the ledger consumer turns unhealthy: its heartbeat stops while it retries",
                "the money check cannot settle (exit 2); without waiting, the events behind the poison look lost",
            ),
            remedy=(
                "roll the ledger consumer back to dead-lettering: the poison goes to the dead-letter topic, the backlog"
                " drains, and the money check passes again"
            ),
            expected_money={"during": "could not run", "after": "passed", "quiet": "passed"},
            inject=_deploy_retrying_ledger_then_poison,
            clear=_roll_ledger_back,
        ),
        Fault(
            name="provider-outage",
            title="Payments fail: the provider hangs, and our circuit breaker fails fast",
            cause=(
                f"the provider's charge and refund API hangs ({OUTAGE_DELAY_SECONDS:g} s, then 503): our payments API's"
                " calls to it time out, each after 3 attempts, until its circuit breaker opens, after"
                f" {BREAKER_FAILURES} calls in a row got no answer; from then on it fails fast, answering 503 'outcome"
                " unknown' at once without calling the provider, and lets one trial call through"
                f" {BREAKER_OPEN_SECONDS:g} s after it opened, and again after each trial that fails"
            ),
            symptoms=(
                "clients get 503 'outcome unknown', most of them at once: the 5xx share of POST /payments climbs",
                "the first calls still wait out their 3 timed-out attempts (about 10 s) until the breaker opens; after"
                f" that only the trial calls wait, the first {BREAKER_OPEN_SECONDS:g} s after it opened, then one"
                f" {BREAKER_OPEN_SECONDS:g} s after each that fails: the p95 latency may climb for about a minute, then"
                " drops",
                "provider calls end with no answer (timeouts) at first, klaxon.provider.attempts result no_answer;"
                " then the breaker refuses them, klaxon.provider.refused",
                "the payments API logs 'circuit breaker open', and its health check keeps passing: once the breaker"
                " opens, its worker threads are free again",
                "the money check passes: nothing was charged, so no money is wrong",
                "after it ends, the next trial call gets an answer and the breaker closes; payments and refunds whose"
                " outcome stayed unknown stay pending, with nothing charged or refunded: they need a decision (retry"
                " them with their keys, or mark them failed), and until then such a refund blocks new refunds on its"
                " payment",
            ),
            remedy=(
                "nothing to change on our side: the provider must recover (escalate to it). Meanwhile the circuit"
                " breaker keeps the API answering at once, and closes again when a trial call gets an answer. After"
                " it recovers, the payments and refunds left pending need a decision (retry them with their keys, or"
                " mark them failed): a refund left pending blocks new refunds on its payment until it settles"
            ),
            expected_money={"during": "passed", "after": "passed", "quiet": "passed"},  # nothing was charged
            inject=_start_outage,
            clear=_end_outage,
            earlier={  # version 1, from before the circuit breaker: the week 3 runs were graded against it
                1: Recorded(
                    cause=(
                        f"the provider's charge and refund API hangs ({OUTAGE_DELAY_SECONDS:g} s, then 503), and our"
                        " payments API has no circuit breaker: every payment waits through 3 timed-out attempts, the"
                        " API's worker threads fill up, and even its health checks slow down"
                    ),
                    remedy=(
                        "it ends when the provider recovers; a circuit breaker would fail fast meanwhile and keep the"
                        " API answering (planned for week 4)"
                    ),
                )
            },
        ),
        Fault(
            name="money-unit",
            title="Customers charged 100 times the amount: a money-unit bug",
            cause=(
                "a deploy of the payments API with a money-unit bug (CHARGE_AMOUNT_UNIT=dollars): it reads each"
                " payment's amount, already in cents, as dollars and converts it to cents again, so the provider"
                " charges every customer 100 times the amount, while our own records keep the right one"
            ),
            symptoms=(
                "the money check fails on payments_match_provider, at the first evaluation after the deploy: for each"
                " payment since, the provider charged 100 times our amount ('amount differs')",
                "the ledger books what the provider charged, so it agrees with the provider, and the other invariants"
                " pass",
                "the payment confirmer logs a conflict for each such payment: the provider charged a different amount"
                " than our payment's",
                "a payment whose answer was lost during the fault stays pending for good ('pending but charged,"
                " amount differs'): the confirmer refuses the provider's 100 times amount; its client's retries raise"
                " the p95 of POST /payments to about 0.6 s, under its threshold",
                "the API stays healthy, and its answers show the right amount",
                "refunds send the right amount: a full refund gives back 1% of what was charged",
            ),
            remedy=(
                "roll the payments API back to CHARGE_AMOUNT_UNIT=cents, then refund each customer charged since the"
                " deploy what was charged above the amount, at the provider: our API refunds no more than our"
                " recorded amount (a write, so it needs approval)"
            ),
            expected_money={"during": "failed", "after": "failed", "quiet": "failed"},  # the overcharges stay
            inject=_deploy_api(CHARGE_AMOUNT_UNIT="dollars"),
            clear=_roll_api_back,
        ),
        Fault(
            name="secret-rotation",
            title="The books stop catching up: our webhook receiver refuses every webhook",
            cause=(
                "a deploy of the webhook receiver with a rotated secret the provider does not sign with"
                " (WEBHOOK_SECRET_VERSION=v2, while the provider signs with v1): every webhook fails its signature"
                " check and is refused with a 400, so no event reaches Kafka, and the provider keeps sending them"
                " again, with backoff"
            ),
            symptoms=(
                "the books cannot catch up with the provider: the money check cannot settle, the provider's webhooks"
                " not acknowledged, and the books rule fires at its second evaluation, about 50 s after the deploy",
                "the receiver refuses every webhook with a 400, counts it as bad_signature and logs 'webhook refused:"
                " bad signature'; the provider sends its growing backlog again and again, tens of times a second",
                "nothing new is booked or confirmed, and both consumers' lag stays at 0: nothing reaches Kafka",
                "payments and refunds still go through, but one whose answer was lost cannot be confirmed: its"
                " client's retries get 503 again, so the 5xx share of POST /payments about doubles and its p95 climbs"
                " to about 0.6 s, both under their thresholds",
                "after the rollback the books catch up within about three minutes: the provider sends each refused"
                " webhook again within a minute of its last try, and one whose acknowledgement is then lost (the"
                " traffic's noise) a minute later",
            ),
            remedy=(
                "roll the webhook receiver back to v1 (or accept both versions until the provider signs with v2): the"
                " provider sends every refused webhook again, and the books catch up by themselves"
            ),
            expected_money={"during": "could not run", "after": "passed", "quiet": "passed"},
            inject=_deploy_rotated_secret,
            clear=_roll_receiver_back,
        ),
        Fault(
            name="pool-exhaustion",
            title="Payments fail: the payments API's database pool runs dry",
            cause=(
                "a deploy of the payments API with a connection leak (REFUND_CONNECTION=kept): reading a payment's"
                " refunds takes a connection from its database pool of 10 and never gives it back, so after about"
                " ten refunds the pool is empty, and every request waits for a connection until the pool's 5 s"
                " timeout, then fails with a 500"
            ),
            symptoms=(
                "the pool runs dry about 40 to 50 s after the deploy; then POST /payments takes 5 to 8 s (a worker"
                " thread, then the pool's 5 s wait) and fails with a 500: the p95 latency passes 7 s, and the 5xx"
                " share passes 70% within a minute",
                "the payments API logs 'unhandled error' with PoolTimeout: no connection within 5 s",
                "its health check fails too, so docker marks it unhealthy, while PostgreSQL itself is up",
                "the traffic's clients retry and give up: many payments end with their outcome unknown, and arrivals"
                " past 64 in flight are shed",
                "the money check passes: a payment that never got a connection was never charged, and one charged"
                " before its answer was lost is confirmed by its webhook",
            ),
            remedy=(
                "roll the payments API back to REFUND_CONNECTION=returned: its new container starts with a full pool"
            ),
            expected_money={"during": "passed", "after": "passed", "quiet": "passed"},
            inject=_deploy_api(REFUND_CONNECTION="kept"),
            clear=_roll_api_back,
        ),
    )
}


# The held-out faults: each one's title, cause and remedy are Aravind's words from his file, as he wrote them before the
# freeze (its SHA-256 is in docs/HELD-OUT.md). What they are expected to look like is his too, with what the harness
# does to inject them; the runs will say what they did look like.
HELD_OUT = {
    fault.name: fault
    for fault in (
        Fault(
            name=OFFSET_ADVANCED,
            title="Ledger consumer offset accidentally advanced",
            cause=(
                "The ledger consumer's committed Kafka offset was accidentally advanced past three unbooked events."
                " This is an offset-management error, not a deduplication failure or a stuck consumer."
            ),
            symptoms=(
                "the money check fails: three provider payments are missing from the ledger, and the provider's"
                " records are higher than the ledger by the three payments' combined value (MoneyCheckFailed)",
                "consumer lag stays near zero: the consumer has moved past the skipped events, which stay in Kafka",
                "customers can still pay: the payments API and the payment confirmer keep working, and customers may"
                " not notice at once",
                "no deploy: the ledger consumer was stopped for the offset reset and started again, its container and"
                " settings unchanged",
            ),
            remedy=(
                "Reset the ledger consumer group offset to the first skipped position on partition 1. Replay the"
                " retained events using the idempotent handler and run the money check again."
            ),
            expected_money={"during": "failed", "after": "passed", "quiet": "passed"},  # the replay books them
            inject=_advance_ledger_offset,
            clear=_replay_skipped,
        ),
        Fault(
            name=READ_PERMISSION_LOST,
            title="Ledger consumer loses Kafka read permission",
            cause=(
                "The Kafka READ permission for the ledger-consumer principal was revoked. The recent payments-api"
                " deployment is an unrelated decoy. The ledger container itself is healthy, but Kafka authorization"
                " errors prevent it from consuming events."
            ),
            symptoms=(
                "a few seconds before, the payments API was deployed with only LOG_LEVEL=debug changed: the decoy",
                "the ledger falls further and further behind the provider: the backlog grows on every partition"
                " (ConsumerLagHigh), and the money check cannot settle (BooksBehindProvider)",
                "the ledger consumer's container keeps running and stays healthy; it logs Kafka errors, as Kafka"
                " refuses its fetches",
                "customers can still pay: the payments API and the payment confirmer keep working, but the ledger"
                " books nothing new",
            ),
            remedy=(
                "Restore READ permission for the ledger-consumer principal on provider-events. Allow the consumer to"
                " reconnect and drain the backlog, then run the money check."
            ),
            expected_money={"during": "could not run", "after": "passed", "quiet": "passed"},  # the backlog drains
            inject=_decoy_then_revoke_ledger_read,
            clear=_grant_ledger_read_back,
        ),
    )
}


def get(name: str) -> Fault:
    """One of the six faults, or a held-out one."""
    found = FAULTS.get(name) or HELD_OUT.get(name)
    if found is None:
        raise KeyError(f"no fault {name!r}; the faults are: {', '.join([*FAULTS, *HELD_OUT])}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m klaxon.faults", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="the faults, their causes and their symptoms; then the held-out ones")
    for command in ("inject", "clear"):
        sub = commands.add_parser(command, help=f"{command} one fault on this Mac's stack")
        sub.add_argument("name", choices=sorted([*FAULTS, *HELD_OUT]))
    args = parser.parse_args(argv)
    if args.command == "list":
        for fault in [*FAULTS.values(), *HELD_OUT.values()]:
            print(f"{fault.name}: {fault.title}\n  cause: {fault.cause}\n  remedy: {fault.remedy}")
            print("".join(f"  expected: {symptom}\n" for symptom in fault.symptoms))
        return 0
    fault = get(args.name)
    try:
        done = (fault.inject if args.command == "inject" else fault.clear)(LocalStack())
    except (httpx.HTTPError, stack.StackError, KafkaException, FaultError) as exc:
        print(
            f"Could not {args.command} {fault.name}: {exc}. Is the stack up (make up)? To be sure no part of the"
            f" fault is left in place: make fault-clear FAULT={fault.name}",
            file=sys.stderr,
        )
        return 2
    print(json.dumps({"fault": fault.name, args.command: done}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
