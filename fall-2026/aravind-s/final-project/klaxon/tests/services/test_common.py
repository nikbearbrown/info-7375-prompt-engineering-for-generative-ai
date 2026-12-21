import json
import logging
import threading

import pytest

from klaxon.patient.services import kafka_io
from klaxon.patient.services.common import MAX_LOGGED_CHARS, JsonFormatter, configure_logging


def test_log_lines_are_json_and_long_strings_are_cut():
    record = logging.LogRecord("klaxon.test", logging.INFO, __file__, 1, "x" * 1000, None, None)
    record.fields = {"reason": "y" * 1000, "attempt": 3}
    line = json.loads(JsonFormatter("test").format(record))
    assert line["service"] == "test" and line["attempt"] == 3
    assert len(line["msg"]) < MAX_LOGGED_CHARS + 50 and line["msg"].endswith("more characters cut]")
    assert len(line["reason"]) < MAX_LOGGED_CHARS + 50


class FakeProducer:
    made: list["FakeProducer"] = []

    def __init__(self, config):
        self.config = config
        self.sent = []
        FakeProducer.made.append(self)

    def produce(self, topic, key, value, headers, on_delivery):
        self.sent.append(value)

        class Msg:
            def partition(self):
                return 0

            def offset(self):
                return len(self_sent) - 1

        self_sent = self.sent
        on_delivery(None, Msg())

    def poll(self, timeout):
        threading.Event().wait(0.01)

    def list_topics(self, timeout):
        return {}

    def flush(self, timeout):
        return 0


class FatalError:
    def fatal(self):
        return True

    def __str__(self):
        return "Fatal error: idempotent producer sequence out of order"


def test_a_producer_with_a_fatal_error_reports_unhealthy_and_is_replaced(monkeypatch):
    monkeypatch.setattr(kafka_io, "Producer", FakeProducer)
    FakeProducer.made.clear()
    publisher = kafka_io.KafkaPublisher("unused:9092", client_id="test")
    try:
        assert publisher.healthy()
        publisher._on_error(FatalError())  # what librdkafka calls when the producer can never send again
        assert not publisher.healthy()
        assert publisher.publish("t", "k", b"v") == (0, 0)
        assert len(FakeProducer.made) == 2 and FakeProducer.made[1].sent == [b"v"]
        assert publisher.healthy()
    finally:
        publisher.close()


def test_the_log_level_is_a_levels_name_in_any_case(monkeypatch):
    """LOG_LEVEL=debug is DEBUG: the held-out fault 2's decoy deploys the payments API with it (2026-12-04). As before,
    an empty or unknown name stops the service."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    try:
        for setting, wanted in (("debug", logging.DEBUG), ("Warning", logging.WARNING), ("INFO", logging.INFO)):
            monkeypatch.setenv("LOG_LEVEL", setting)
            configure_logging("test")
            assert root.level == wanted
        monkeypatch.delenv("LOG_LEVEL")
        configure_logging("test")
        assert root.level == logging.INFO
        for bad in ("", "loud"):
            monkeypatch.setenv("LOG_LEVEL", bad)
            with pytest.raises(ValueError):
                configure_logging("test")
    finally:
        root.handlers[:] = handlers
        root.setLevel(level)


LOGIN_ENV = {"KAFKA_SASL_USERNAME": "ledger-consumer", "KAFKA_SASL_PASSWORD": "not-real"}
LOGIN = {
    "security.protocol": "SASL_PLAINTEXT",
    "sasl.mechanism": "PLAIN",
    "sasl.username": "ledger-consumer",
    "sasl.password": "not-real",
}


def test_the_kafka_login_is_both_settings_or_none():
    assert kafka_io.login_from_env({}) == {}
    assert kafka_io.login_from_env(LOGIN_ENV) == LOGIN
    for half in (
        {"KAFKA_SASL_USERNAME": "ledger-consumer"},
        {"KAFKA_SASL_PASSWORD": "not-real"},
        LOGIN_ENV | {"KAFKA_SASL_PASSWORD": ""},
    ):
        with pytest.raises(RuntimeError, match="set both or neither"):
            kafka_io.login_from_env(half)


class FakeMeter:
    def __init__(self):
        self.gauges = []

    def create_observable_gauge(self, name, callbacks, unit, description):
        self.gauges.append(name)


def test_each_kafka_client_logs_in_with_the_login_it_is_given_and_keeps_its_own_settings(monkeypatch):
    monkeypatch.setattr(kafka_io, "Producer", FakeProducer)
    FakeProducer.made.clear()
    publisher = kafka_io.KafkaPublisher("kafka:9095", client_id="test", login=LOGIN | {"acks": "0"})
    try:
        publisher._on_error(FatalError())
        publisher.publish("t", "k", b"v")  # the producer made again after a fatal error
    finally:
        publisher.close()
    assert len(FakeProducer.made) == 2
    for producer in FakeProducer.made:  # each logs in, and a login never changes the producer's own settings
        assert producer.config.items() >= LOGIN.items() and producer.config["acks"] == "all"
    made = {}
    monkeypatch.setattr(kafka_io, "Consumer", lambda config: made.setdefault("consumer", config))
    monkeypatch.setattr(kafka_io, "AdminClient", lambda config: made.setdefault("admin", config))
    meter = FakeMeter()
    monkeypatch.setattr(kafka_io.metrics, "get_meter", lambda name: meter)
    kafka_io.make_consumer("kafka:9095", "ledger", "ledger-1", login=LOGIN | {"enable.auto.commit": True})
    kafka_io.observe_consumer_lag("kafka:9095", login=LOGIN | {"bootstrap.servers": "elsewhere:9092"})
    assert made["consumer"].items() >= LOGIN.items() and made["consumer"]["enable.auto.commit"] is False
    assert made["consumer"]["group.id"] == "ledger"
    assert made["admin"] == LOGIN | {"bootstrap.servers": "kafka:9095"} and meter.gauges == [
        "klaxon.kafka.consumer.lag"
    ]


def test_with_no_login_each_kafka_client_connects_as_before(monkeypatch):
    monkeypatch.setattr(kafka_io, "Producer", FakeProducer)
    FakeProducer.made.clear()
    kafka_io.KafkaPublisher("unused:9092", client_id="test").close()
    made = {}
    monkeypatch.setattr(kafka_io, "Consumer", lambda config: made.setdefault("consumer", config))
    monkeypatch.setattr(kafka_io, "AdminClient", lambda config: made.setdefault("admin", config))
    monkeypatch.setattr(kafka_io.metrics, "get_meter", lambda name: FakeMeter())
    kafka_io.make_consumer("unused:9092", "ledger", "ledger-1")
    kafka_io.observe_consumer_lag("unused:9092")
    for config in (FakeProducer.made[0].config, made["consumer"], made["admin"]):
        assert not {key for key in config if key.startswith(("security.", "sasl."))}
    assert made["admin"] == {"bootstrap.servers": "unused:9092"}
