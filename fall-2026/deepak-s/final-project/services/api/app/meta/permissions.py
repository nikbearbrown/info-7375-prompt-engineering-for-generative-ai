"""The permission allowlist (packet/plan.md, Contract 3). One table of the live Meta calls this
build makes: a caller name, a model role, an endpoint relative to the API base, and whether the
row is the product's or a dev tool's. LiveCaller checks every call against it first, before the
recorder, LIVE=1, the call cap and the budget, and before anything is sent.

A call not in the table raises PermissionRefusedError and writes one log line naming the caller,
the model id and the endpoint. The line holds no key, no headers and no request body. A refusal
is a code error, so no route maps it: a job fails as stage_failed with the same detail in its
error message, and a request gets the server's 500, whose body names none of the three."""

import logging
from dataclasses import dataclass
from typing import Literal

from app.config import MetaModels

log = logging.getLogger(__name__)

CHAT = "/chat/completions"
RESPONSES = "/responses"
TRANSCRIBE = "/asr/transcribe"

Role = Literal["spark", "sam", "voice"]
Kind = Literal["product", "dev"]


class PermissionRefusedError(Exception):
    """A live call whose (caller, model id, endpoint) is not in ALLOWED. Not a Meta call error,
    so no route answers it as one."""


@dataclass(frozen=True)
class Row:
    caller: str
    role: Role  # resolved to its model id from meta.models in config/tactile_rules.yaml
    endpoint: str
    kind: Kind
    use: str


ALLOWED: tuple[Row, ...] = (
    Row("s1", "spark", CHAT, "product", "S1 list and locate"),
    Row("s2", "sam", RESPONSES, "product", "S2 parts, the subject, a part added by name"),
    Row("fix", "sam", RESPONSES, "product", "Fix outline"),
    Row("ask", "spark", CHAT, "product", "an answer"),
    Row("ask", "voice", TRANSCRIBE, "product", "a spoken question"),
    Row("smoke", "spark", CHAT, "dev", "app/meta/smoke.py"),
    Row("smoke", "sam", RESPONSES, "dev", "app/meta/smoke.py"),
    Row("smoke", "voice", TRANSCRIBE, "dev", "app/meta/smoke.py"),
    Row("latency_spike", "spark", CHAT, "dev", "app/meta/latency_spike.py"),
    Row("latency_spike", "voice", TRANSCRIBE, "dev", "app/meta/latency_spike.py"),
    Row("s2_bakeoff", "spark", CHAT, "dev", "app/meta/s2_bakeoff.py"),
    Row("s2_bakeoff", "sam", RESPONSES, "dev", "app/meta/s2_bakeoff.py"),
    Row("sam_diagnostic", "sam", RESPONSES, "dev", "app/meta/sam_diagnostic.py"),
)


def allowed(models: MetaModels) -> set[tuple[str, str, str]]:
    """The table as (caller, model id, endpoint), with each role's id from models."""
    return {(row.caller, getattr(models, row.role), row.endpoint) for row in ALLOWED}


def check(caller: str, model: str, endpoint: str, models: MetaModels) -> None:
    """Returns when the call is a row of the table; otherwise logs one line and refuses it."""
    contributor = "contributor" in model.lower()
    if not contributor and (caller, model, endpoint) in allowed(models):
        return
    log.warning(
        "Meta call refused by the allowlist: caller=%s model=%s endpoint=%s",
        caller,
        model,
        endpoint,
    )
    why = (
        " It is a Contributor model, whose content Meta may use to train its models."
        if contributor
        else ""
    )
    raise PermissionRefusedError(
        f"The allowlist refuses a {model} call to {endpoint} from caller {caller}.{why}"
    )
