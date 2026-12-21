"""Our webhook endpoint: check the provider's signature, put the event on Kafka, then answer 200.

The receiver books no money and does not dedupe. It proves the request came
from the provider (HMAC, see `klaxon.patient.signatures`) and hands the exact
signed bytes to Kafka. It answers 200 only after Kafka has acknowledged the
write, so the provider never hears "got it" for an event Kafka does not have.
If Kafka is down it answers 503 and the provider retries later. (This stack
runs one broker with one copy of each partition, so a crash of the whole
Docker VM could still lose the newest writes; production runs three brokers.)

Duplicates pass straight through on purpose. The ledger consumer drops them
with a database constraint, in the same transaction as the posting. Deduping
here, apart from the posting, would open a race where an event is marked
"seen" but never booked: a lost payment.

Telemetry (week 2): the Kafka write is a span whose trace context goes into
the message's headers, so both consumers continue this webhook's trace. Each
request is counted in klaxon.webhooks.received by result (queued,
bad_signature, bad_payload, too_large, queue_unavailable), which tells a
rotated secret apart from a broken payload. This service also measures every
consumer group's lag (see kafka_io.observe_consumer_lag).

Its secrets, by version (week 4): WEBHOOK_SECRET_VERSION names the versions it
accepts (comma-separated during a rotation: v1,v2), and WEBHOOK_SECRET_V1 and
WEBHOOK_SECRET_V2 hold them. The provider signs with v1. A deploy that sets v2
alone is known to be bad (klaxon.patient.deploys; fault 5 in klaxon.faults): a
rotation done on our side only, so every signature check fails. A deploy and
its log name only the version, never a secret.

    POST /webhooks/provider
    GET  /healthz

Run: python -m klaxon.patient.services.receiver_app
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Protocol

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from opentelemetry import metrics, trace
from opentelemetry.trace import SpanKind, StatusCode

from klaxon.patient import signatures
from klaxon.patient.services import telemetry
from klaxon.patient.services.common import (
    add_request_logging,
    add_trusted_hosts,
    configure_logging,
    env_int,
    env_str,
    log,
)
from klaxon.patient.services.events import BadEvent, id_and_key
from klaxon.patient.services.kafka_io import (
    EVENTS_TOPIC,
    KafkaPublisher,
    PublishError,
    login_from_env,
    observe_consumer_lag,
)

logger = logging.getLogger("klaxon.receiver")
tracer = trace.get_tracer("klaxon.receiver")
WEBHOOKS = metrics.get_meter("klaxon.receiver").create_counter(
    "klaxon.webhooks.received", unit="{webhook}", description="Webhook requests, by result."
)

MAX_BODY_BYTES = 64 * 1024
SECRET_VERSIONS = ("v1", "v2")  # each held in WEBHOOK_SECRET_<VERSION>


def secrets_from_env(environ: Mapping[str, str] = os.environ) -> list[bytes]:
    """The secrets of the versions WEBHOOK_SECRET_VERSION names (v1 by default), each from WEBHOOK_SECRET_<VERSION>. A
    version it does not know, or one whose secret is missing, stops the service: it never runs with no secret."""
    versions = [item.strip() for item in (environ.get("WEBHOOK_SECRET_VERSION") or "v1").split(",") if item.strip()]
    secrets = []
    for version in versions:
        if version not in SECRET_VERSIONS:
            raise RuntimeError(
                f"WEBHOOK_SECRET_VERSION names {version!r}; the versions are {', '.join(SECRET_VERSIONS)}"
            )
        secret = environ.get(f"WEBHOOK_SECRET_{version.upper()}")
        if not secret:
            raise RuntimeError(f"missing required setting WEBHOOK_SECRET_{version.upper()}")
        secrets.append(secret.encode())
    if not secrets:
        raise RuntimeError("WEBHOOK_SECRET_VERSION names no version")
    return secrets


class Publisher(Protocol):
    def publish(
        self, topic: str, key: str, value: bytes, headers: Mapping[str, str] | None = None
    ) -> tuple[int, int]: ...

    def healthy(self) -> bool: ...


class BodyTooLarge(Exception):
    pass


def verify_any(header: str | None, body: bytes, secrets: list[bytes], now: int, tolerance: int) -> None:
    """Accept a signature made with any of our current secrets (during a rotation, two are current)."""
    if not secrets:
        raise signatures.SignatureError("no webhook secret configured")
    error: signatures.SignatureError | None = None
    for secret in secrets:
        try:
            signatures.verify(header, body, secret, now, tolerance)
            return
        except signatures.SignatureError as exc:
            error = exc
    raise error


async def _read_body(request: Request, limit: int) -> bytes:
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > limit:
        raise BodyTooLarge
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise BodyTooLarge
    return bytes(body)


def create_app(
    publisher: Publisher,
    secrets: list[bytes],
    topic: str = EVENTS_TOPIC,
    tolerance_seconds: int = signatures.DEFAULT_TOLERANCE_SECONDS,
    now: Callable[[], float] = time.time,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        close = getattr(publisher, "close", None)
        if close is not None:
            close()

    app = FastAPI(title="Webhook receiver", lifespan=lifespan, telemetry=telemetry.FASTAPI)
    add_request_logging(app, logger)
    add_trusted_hosts(app, "webhook-receiver")

    @app.post("/webhooks/provider")
    async def receive(request: Request) -> JSONResponse:
        server = trace.get_current_span()  # the request's span: the result goes there, whatever happens next

        def result(name: str, response: JSONResponse) -> JSONResponse:
            WEBHOOKS.add(1, {"result": name})
            server.set_attribute("klaxon.webhook.result", name)
            return response

        try:
            body = await _read_body(request, MAX_BODY_BYTES)
        except BodyTooLarge:
            return result("too_large", JSONResponse({"error": "body_too_large"}, status_code=413))
        try:
            verify_any(request.headers.get(signatures.HEADER), body, secrets, int(now()), tolerance_seconds)
        except signatures.SignatureError as exc:
            log(logger, logging.WARNING, "webhook refused: bad signature", reason=str(exc))
            return result("bad_signature", JSONResponse({"error": "bad_signature"}, status_code=400))
        try:
            event_id, key = id_and_key(body)
        except BadEvent as exc:
            log(logger, logging.WARNING, "webhook refused: bad payload", reason=str(exc))
            return result("bad_payload", JSONResponse({"error": "bad_payload"}, status_code=400))
        server.set_attribute("provider.event_id", event_id)

        headers = {
            "content-type": "application/json",
            "received-at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        }
        with tracer.start_as_current_span(
            f"send {topic}",
            kind=SpanKind.PRODUCER,
            attributes={
                "messaging.system": "kafka",
                "messaging.operation.type": "send",
                "messaging.destination.name": topic,
                "provider.event_id": event_id,
            },
        ) as span:
            headers |= telemetry.kafka_trace_headers()  # traceparent: the consumers continue this trace
            try:
                partition, offset = await asyncio.to_thread(publisher.publish, topic, key, body, headers)
            except PublishError as exc:
                span.set_status(StatusCode.ERROR, "Kafka did not confirm the write")
                log(
                    logger,
                    logging.ERROR,
                    "webhook not queued; asking the provider to retry",
                    event_id=event_id,
                    reason=str(exc),
                )
                response = JSONResponse({"error": "queue_unavailable"}, status_code=503, headers={"Retry-After": "5"})
                return result("queue_unavailable", response)
            span.set_attributes(
                {"messaging.destination.partition.id": str(partition), "messaging.kafka.offset": offset}
            )
        log(logger, logging.INFO, "webhook queued", event_id=event_id, key=key, partition=partition, offset=offset)
        return result("queued", JSONResponse({"received": True, "event_id": event_id}))

    @app.get("/healthz")
    def healthz() -> JSONResponse:
        if not publisher.healthy():
            return JSONResponse({"status": "kafka unreachable"}, status_code=503)
        return JSONResponse({"status": "ok"})

    return app


def main() -> None:
    configure_logging("webhook-receiver")
    telemetry.setup("webhook-receiver")
    bootstrap = env_str("KAFKA_BOOTSTRAP", "kafka:9092")
    login = login_from_env()
    publisher = KafkaPublisher(bootstrap, client_id="webhook-receiver", login=login)
    observe_consumer_lag(bootstrap, login=login)
    app = create_app(
        publisher,
        secrets=secrets_from_env(),
        topic=env_str("KAFKA_TOPIC", EVENTS_TOPIC),
        tolerance_seconds=env_int("SIGNATURE_TOLERANCE_SECONDS", signatures.DEFAULT_TOLERANCE_SECONDS),
    )
    uvicorn.run(app, host="0.0.0.0", port=env_int("PORT", 8000), log_config=None, access_log=False)


if __name__ == "__main__":
    main()
