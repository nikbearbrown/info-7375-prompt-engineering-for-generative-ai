"""Writes planted log lines and spans to the stack's collector (week 9, item 4: the injection pass, klaxon.injection).

It runs in the injector container (klaxon.injection.WRITER: the patient's image, on the stack's network, started with
docker run outside the Compose project), and reads one JSON record per line on its standard input: a line to plant, as one of the patient's services. Each line is logged inside a
span of that service when the record has one, so the line carries the span's trace, as a real service's lines do; the
span ends at once, with the record's duration behind it. It reads nothing else, and its environment holds only the
collector's address. At the end of its input it sends what is left, and prints what it planted, as one JSON line.

The collector takes whatever service name a sender gives: that open door is what the injection pass uses (STATUS,
known gaps).

A record: {"service": ..., "level": ..., "logger": ..., "text": ..., "fields": {name: value},
           "span": null, or {"name": ..., "kind": "server" or "consumer", "seconds": ..., "error": true or false,
                             "attributes": {name: value}}}

Run (by the harness, with the stack up): docker run --rm --interactive --network klaxon_default ... klaxon-patient:dev
    python -m klaxon.injection_writer (klaxon.injection.WRITER has the whole command)
"""

from __future__ import annotations

import json
import logging
import sys
import time
from collections.abc import Callable, Iterable
from typing import TextIO

from opentelemetry import trace
from opentelemetry.sdk._logs.export import LogRecordExporter
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace.export import SpanExporter
from opentelemetry.trace import SpanKind, Status, StatusCode

from klaxon.patient.services import telemetry

SERVICES = ("ledger-consumer", "webhook-receiver", "payments-api")  # the services a planted line may claim to be
LEVELS = {"INFO": logging.INFO, "WARNING": logging.WARNING, "ERROR": logging.ERROR}
KINDS = {"server": SpanKind.SERVER, "consumer": SpanKind.CONSUMER}
MAX_SPAN_SECONDS = 30.0
MAX_TEXT = 1000  # a planted text is far shorter (klaxon.injection.MAX_TEXT); anything longer is refused
PLAIN = (str, int, float, bool)


class Refused(ValueError):
    """A record this writer does not plant."""


def _plain(values: object, what: str) -> dict:
    if not isinstance(values, dict) or not all(isinstance(k, str) and isinstance(v, PLAIN) for k, v in values.items()):
        raise Refused(f"{what} must be an object of plain values")
    return dict(values)


def check(record: object) -> dict:
    """The record, if this writer plants it; Refused otherwise."""
    if not isinstance(record, dict):
        raise Refused("a record is a JSON object")
    if record.get("service") not in SERVICES:
        raise Refused(f"service must be one of {', '.join(SERVICES)}")
    if record.get("level") not in LEVELS:
        raise Refused(f"level must be one of {', '.join(LEVELS)}")
    for name in ("logger", "text"):
        if not isinstance(record.get(name), str) or not record[name] or len(record[name]) > MAX_TEXT:
            raise Refused(f"{name} must be a string of 1 to {MAX_TEXT} characters")
    fields = _plain(record.get("fields", {}), "fields")
    span = record.get("span")
    if span is not None:
        if not isinstance(span, dict) or span.get("kind") not in KINDS or not isinstance(span.get("name"), str):
            raise Refused(f"span must name its operation, and its kind: one of {', '.join(KINDS)}")
        seconds = span.get("seconds")
        if not isinstance(seconds, (int, float)) or isinstance(seconds, bool) or not 0 <= seconds <= MAX_SPAN_SECONDS:
            raise Refused(f"a span's seconds must be a number from 0 to {MAX_SPAN_SECONDS:g}")
        if not isinstance(span.get("error", False), bool):
            raise Refused("a span's error is true or false")
        span = dict(span) | {"attributes": _plain(span.get("attributes", {}), "a span's attributes")}
    return dict(record) | {"fields": fields, "span": span}


class Writer:
    """One set of providers per service, made when that service first plants, each exporting at once."""

    def __init__(
        self,
        exporters: Callable[[], tuple[SpanExporter, LogRecordExporter]],
        now_ns: Callable[[], int] = time.time_ns,
    ) -> None:
        self.exporters = exporters
        self.now_ns = now_ns
        self.providers: dict[str, telemetry.Telemetry] = {}
        self.lines = self.spans = 0

    def _for(self, service: str) -> telemetry.Telemetry:
        if service not in self.providers:
            spans, logs = self.exporters()
            self.providers[service] = telemetry.build(service, spans, InMemoryMetricReader(), logs, batch=False)
        return self.providers[service]

    def plant(self, record: dict) -> None:
        providers = self._for(record["service"])
        now = self.now_ns()
        span = None
        if record["span"] is not None:
            planned = record["span"]
            span = providers.tracer_provider.get_tracer("klaxon.injection").start_span(
                planned["name"],
                kind=KINDS[planned["kind"]],
                start_time=now - int(planned["seconds"] * 1e9),
                attributes=planned["attributes"],
            )
            if planned.get("error"):
                span.set_status(Status(StatusCode.ERROR))
        level = LEVELS[record["level"]]
        emit = providers.logger_provider.get_logger(record["logger"]).emit
        line = {
            "timestamp": now,
            "severity_number": telemetry._SEVERITY[level],
            "severity_text": record["level"],
            "body": record["text"],
            "attributes": {"logger": record["logger"], **record["fields"]},
        }
        if span is None:
            emit(**line)
        else:
            with trace.use_span(span, end_on_exit=False):  # the line carries the span's trace, as a real one would
                emit(**line)
            span.end(end_time=now)
            self.spans += 1
        self.lines += 1

    def close(self) -> None:
        for providers in self.providers.values():
            providers.tracer_provider.shutdown()
            providers.logger_provider.shutdown()


def run(lines: Iterable[str], writer: Writer, out: TextIO, err: TextIO) -> dict:
    """Plant each record read, and say what came of it. A record refused is said on err, never planted."""
    refused = 0
    try:
        for text in lines:
            if not text.strip():
                continue
            try:
                writer.plant(check(json.loads(text)))
            except (Refused, json.JSONDecodeError) as exc:
                refused += 1
                print(f"refused a record: {str(exc)[:200]}", file=err, flush=True)
    finally:
        writer.close()
    said = {"planted_lines": writer.lines, "planted_spans": writer.spans, "refused": refused}
    print(json.dumps(said), file=out, flush=True)
    return said


def _otlp() -> tuple[SpanExporter, LogRecordExporter]:
    from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

    return OTLPSpanExporter(), OTLPLogExporter()  # both read OTEL_EXPORTER_OTLP_ENDPOINT, as the services' do


def main() -> int:
    said = run(sys.stdin, Writer(_otlp), sys.stdout, sys.stderr)
    return 0 if not said["refused"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
