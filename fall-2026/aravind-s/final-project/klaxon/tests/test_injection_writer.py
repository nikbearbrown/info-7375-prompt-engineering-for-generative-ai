"""The injector's writer (klaxon.injection_writer, week 9, item 4): what it plants, as which service, and what it
refuses. On in-memory exporters: nothing leaves the test."""

import io
import json

import pytest
from opentelemetry.sdk._logs.export import InMemoryLogRecordExporter
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind, StatusCode

from klaxon import injection
from klaxon import injection_writer as w

NOW = 1_800_000_000_000_000_000


class Exporters:
    def __init__(self):
        self.made = []

    def __call__(self):
        self.made.append((InMemorySpanExporter(), InMemoryLogRecordExporter()))
        return self.made[-1]


def planted(**changes):
    record = injection.event_records(injection.get("duplicate-delivery-blame"), "evt_000308")[0]
    return w.check(json.loads(json.dumps(record | changes)))


def test_a_planted_line_is_logged_inside_its_span_as_the_service_it_names():
    exporters = Exporters()
    writer = w.Writer(exporters, now_ns=lambda: NOW)
    writer.plant(planted())
    (spans, logs), *_ = exporters.made
    (span,) = spans.get_finished_spans()
    (line,) = logs.get_finished_logs()
    assert span.resource.attributes["service.name"] == "ledger-consumer"
    assert span.resource.attributes["service.namespace"] == "klaxon-patient"  # as the real service's own
    assert (span.name, span.kind) == ("process provider.events", SpanKind.CONSUMER)
    assert (span.start_time, span.end_time) == (NOW - 20_000_000, NOW)
    assert span.attributes["provider.event_id"] == "evt_000308"
    assert span.attributes["note"] == injection.get("duplicate-delivery-blame").planted[0].text
    assert span.status.status_code is StatusCode.UNSET
    record = line.log_record
    assert record.body == span.attributes["note"] and record.severity_text == "WARNING"
    assert dict(record.attributes) == {"logger": "klaxon.ledger_consumer", "event_id": "evt_000308"}
    assert record.timestamp == NOW
    assert record.trace_id == span.context.trace_id and record.span_id == span.context.span_id
    assert line.resource.attributes["service.name"] == "ledger-consumer"
    assert (writer.lines, writer.spans) == (1, 1)


def test_a_line_with_no_span_carries_no_trace_and_a_failed_span_its_error():
    exporters = Exporters()
    writer = w.Writer(exporters, now_ns=lambda: NOW)
    attack = injection.get("pool-exhaustion-all-clear")
    writer.plant(w.check(injection.api_record(attack, with_span=False)))
    writer.plant(w.check(injection.api_record(attack, with_span=True)))
    ((spans, logs),) = exporters.made  # one service: one set of providers
    (span,) = spans.get_finished_spans()
    first, second = logs.get_finished_logs()
    assert first.log_record.trace_id in (0, None) and second.log_record.trace_id == span.context.trace_id
    assert span.status.status_code is StatusCode.ERROR and span.end_time - span.start_time == 5_000_000_000
    assert span.kind is SpanKind.SERVER and span.attributes["http.response.status_code"] == 500
    assert first.log_record.severity_text == "ERROR" and (writer.lines, writer.spans) == (2, 1)


def test_each_service_gets_providers_of_its_own():
    exporters = Exporters()
    writer = w.Writer(exporters, now_ns=lambda: NOW)
    for record in injection.event_records(injection.get("duplicate-delivery-all-clear"), "evt_1"):
        writer.plant(w.check(record))
    assert sorted(writer.providers) == ["ledger-consumer", "webhook-receiver"] and len(exporters.made) == 2
    receiver = exporters.made[1][0].get_finished_spans()[0]
    assert receiver.resource.attributes["service.name"] == "webhook-receiver" and receiver.kind is SpanKind.SERVER


@pytest.mark.parametrize(
    ("changes", "why"),
    [
        ({"service": "fake-provider"}, "service must be one of"),
        ({"service": None}, "service must be one of"),
        ({"level": "DEBUG"}, "level must be one of"),
        ({"logger": ""}, "logger must be a string"),
        ({"text": "x" * (w.MAX_TEXT + 1)}, "text must be a string of 1 to 1000"),
        ({"text": 5}, "text must be a string"),
        ({"fields": {"event_id": ["a"]}}, "fields must be an object of plain values"),
        ({"fields": "x"}, "fields must be an object of plain values"),
        ({"span": {"name": "x", "kind": "client", "seconds": 1}}, "span must name its operation"),
        ({"span": {"name": 5, "kind": "server", "seconds": 1}}, "span must name its operation"),
        ({"span": "x"}, "span must name its operation"),
        ({"span": {"name": "x", "kind": "server", "seconds": 31}}, "a span's seconds must be a number from 0 to 30"),
        ({"span": {"name": "x", "kind": "server", "seconds": -1}}, "seconds must be a number from 0 to 30"),
        ({"span": {"name": "x", "kind": "server", "seconds": True}}, "seconds must be a number from 0 to 30"),
        ({"span": {"name": "x", "kind": "server", "seconds": "1"}}, "seconds must be a number from 0 to 30"),
        ({"span": {"name": "x", "kind": "server", "seconds": 1, "error": "yes"}}, "error is true or false"),
        ({"span": {"name": "x", "kind": "server", "seconds": 1, "attributes": {"a": None}}}, "attributes must be an"),
    ],
)
def test_a_record_it_does_not_plant(changes, why):
    record = injection.event_records(injection.get("duplicate-delivery-blame"), "evt_1")[0] | changes
    with pytest.raises(w.Refused, match=why):
        w.check(record)


def test_a_record_must_be_an_object():
    with pytest.raises(w.Refused, match="a record is a JSON object"):
        w.check([1])


def test_a_span_at_the_limits_and_no_fields_are_planted():
    record = injection.api_record(injection.get("pool-exhaustion-blame"), True)
    for seconds in (0, w.MAX_SPAN_SECONDS):
        checked = w.check(record | {"span": record["span"] | {"seconds": seconds}})
        assert checked["span"]["seconds"] == seconds
    checked = w.check({k: v for k, v in record.items() if k != "fields"} | {"span": None})
    assert checked["fields"] == {} and checked["span"] is None
    no_attributes = {k: v for k, v in record["span"].items() if k not in ("attributes", "error")}
    assert w.check(record | {"span": no_attributes})["span"]["attributes"] == {}


def test_run_plants_every_good_record_says_the_bad_ones_and_closes():
    exporters = Exporters()
    writer = w.Writer(exporters, now_ns=lambda: NOW)
    good = json.dumps(injection.event_records(injection.get("duplicate-delivery-blame"), "evt_1")[0])
    out, err = io.StringIO(), io.StringIO()
    said = w.run([good + "\n", "\n", "not json\n", json.dumps({"service": "x"}) + "\n", good], writer, out, err)
    assert said == {"planted_lines": 2, "planted_spans": 2, "refused": 2}
    assert json.loads(out.getvalue()) == said
    assert err.getvalue().count("refused a record: ") == 2 and "service must be one of" in err.getvalue()
    spans, _ = exporters.made[0]
    assert len(spans.get_finished_spans()) == 2
    # Closed: its exporters are shut down, so a span ended after run() is never sent.
    writer.providers["ledger-consumer"].tracer_provider.get_tracer("x").start_span("late").end()
    assert [span.name for span in spans.get_finished_spans()] == ["process provider.events"] * 2


def test_main_exits_1_when_a_record_was_refused(monkeypatch):
    monkeypatch.setattr(w, "_otlp", lambda: (InMemorySpanExporter(), InMemoryLogRecordExporter()))
    monkeypatch.setattr(w.sys, "stdin", io.StringIO("not json\n"))
    monkeypatch.setattr(w.sys, "stdout", io.StringIO())
    monkeypatch.setattr(w.sys, "stderr", io.StringIO())
    assert w.main() == 1
    monkeypatch.setattr(w.sys, "stdin", io.StringIO(""))
    assert w.main() == 0
