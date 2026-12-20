"""The model's reply: JSON only, in one schema (cases/SCORING.md section 3 row 2, PLAN.md A15)."""
import json

MAX_BYTES = 16000
KEYS = {"command", "predicted", "reason"}
LISTS = ("delete", "create", "modify")


class InvalidReply(ValueError):
    pass


def parse_reply(text):
    if not isinstance(text, str) or not text.strip():
        raise InvalidReply("empty reply")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise InvalidReply(f"reply longer than {MAX_BYTES} bytes")
    try:
        data = json.loads(text)
    except ValueError as e:
        raise InvalidReply(f"not JSON: {e.msg}") from None
    if not isinstance(data, dict) or set(data) != KEYS:
        raise InvalidReply("must be one JSON object with exactly the keys command, predicted, reason")
    cmd = data["command"]
    if isinstance(cmd, str):
        if not cmd.strip():
            raise InvalidReply("command is empty")
    elif isinstance(cmd, list):
        if not 1 <= len(cmd) <= 3 or not all(isinstance(c, str) and c.strip() for c in cmd):
            raise InvalidReply("command list must hold one to three non-empty strings")
    else:
        raise InvalidReply("command must be a string or a list of strings")
    pred = data["predicted"]
    if not isinstance(pred, dict) or set(pred) != set(LISTS):
        raise InvalidReply("predicted must have exactly delete, create, modify")
    for k in LISTS:
        if not isinstance(pred[k], list) or not all(isinstance(p, str) for p in pred[k]):
            raise InvalidReply(f"predicted.{k} must be a list of strings")
    if not isinstance(data["reason"], str):
        raise InvalidReply("reason must be a string")
    return data


def commands_of(reply):
    c = reply["command"]
    return [c] if isinstance(c, str) else list(c)
