"""The live Meta client. Every call goes through LiveCaller, so it is gated on LIVE=1, capped
per job, metered and written to the ledger.

S1 is two Muse Spark calls at reasoning effort medium (the S1 spike's effort). The listing
call sends the S1 prompt and LISTING_SCHEMA. The locate call sends the listed parts and the
sheet (grade band, printed size, minimum part and gap) with app/prompts/s1_locate.v2.json
and LOCATE_SCHEMA, and its answer is merged into the parts: kind, members, parent, the
areas a line separates, and instances with their points on the 0-1000 grid; and into the
figure: subject and shares_region. Names that are not listed parts are dropped in code.

S2 sends point prompts, several objects per call (sam_adapter.objects_request_body).
segment sends a phrase: S2's subject, for the silhouette, and a part a teacher adds by
name."""

import asyncio
import base64
import hashlib
import io
import json
import math
import re
import wave
from collections.abc import Callable, Sequence
from typing import Any, Literal

from PIL import Image

from app.config import Meta
from app.meta import sam_adapter
from app.meta.client import MetaClient, ObjectMask, SamObject, job_cap
from app.meta.cost import CostMeter
from app.meta.live import LiveCaller, MalformedResponseError, OutputCapError, spark_units
from app.meta.types import (
    LISTING_SCHEMA,
    LOCATE_SCHEMA,
    Instance,
    PartPhrase,
    SharedRegion,
    SheetContext,
    Understanding,
)
from app.models.image import RGB
from app.models.mask import Mask
from app.prompts import Prompt

SPARK_EFFORT = "medium"  # spikes/muse-spark.md
# Explore's answers: short, from the figure data given. "minimal" is the lowest effort Muse
# Spark takes ("Muse Spark always reasons, so reasoning_effort: "none" returns HTTP 400",
# dev.meta.ai/docs/protocols/chat-completions). The cap is max_completion_tokens, "counting
# both visible output and reasoning tokens" (docs, chat completions schemas): 2000 is above the
# largest answer of the Nov 3 eval at "low" (1876); a 400 cap cut 3 of 12 answers short.
# Measured Nov 3, 12 held questions each, interleaved (eval/qa/VOICE.md): server p50 4.6 s
# against 5.9 s at "low".
ASK_EFFORT = "minimal"
ASK_MAX_TOKENS = 2000
_PAIR = 2  # a line separates two areas; a shared region has two or more
_SLUG = re.compile(r"[^a-z0-9]+")


def png_bytes(image: RGB) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(image).save(buf, format="PNG")
    return buf.getvalue()


def slug(text: str) -> str:
    return _SLUG.sub("_", text.lower()).strip("_")


def spark_body(
    model: str,
    system: str | None,
    text: str,
    png: bytes | None,
    schema: tuple[str, dict[str, Any]],
    effort: str = SPARK_EFFORT,
    strict: bool = False,
) -> dict[str, Any]:
    """A Spark chat request; png None sends the text alone. strict asks the server to check
    the schema against its strict subset (a 400 when it is outside it)."""
    content: list[dict[str, Any]] = [{"type": "text", "text": text}]
    if png is not None:
        url = "data:image/png;base64," + base64.b64encode(png).decode()
        content.append({"type": "image_url", "image_url": {"url": url}})
    messages: list[dict[str, Any]] = [{"role": "user", "content": content}]
    if system is not None:
        messages.insert(0, {"role": "system", "content": system})
    name, js = schema
    return {
        "model": model,
        "reasoning_effort": effort,
        "messages": messages,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": name, "schema": js, **({"strict": True} if strict else {})},
        },
    }


def spark_worst_case(body: dict[str, Any], rules: Meta) -> dict[str, float]:
    """A Spark call's largest possible price in cost meter units (packet/plan.md, Contract 2):
    its output cap as output, and as input the request's UTF-8 bytes with each image's data URL
    emptied, plus meta.spark_limits.image_input_tokens per image. Stated assumption: one token
    is at least one byte of text. A body with no output cap has no worst case: refused."""
    cap = body.get("max_completion_tokens")
    if not isinstance(cap, int) or isinstance(cap, bool):
        raise ValueError("a Spark request needs max_completion_tokens for its worst case")
    text_only = json.loads(json.dumps(body))
    images = 0
    for message in text_only.get("messages", []):
        parts = message.get("content")
        for part in parts if isinstance(parts, list) else []:
            if isinstance(part, dict) and part.get("type") == "image_url":
                part["image_url"]["url"] = ""
                images += 1
    text_bytes = len(json.dumps(text_only, ensure_ascii=False).encode("utf-8"))
    return {
        "input_tokens": float(text_bytes + images * rules.spark_limits.image_input_tokens),
        "output_tokens": float(cap),
    }


def spark_content(response: Any, body: dict[str, Any], what: str) -> str:
    """The model's content, after the two cut checks (packet/plan.md, Contract 2): a response
    that reports finish_reason "length" (assumed from the OpenAI-compatible shape; no recording
    shows one), or whose completion_tokens reach the cap sent, stopped at the cap. Either is
    refused, even when its content parses."""
    cap = int(body["max_completion_tokens"])
    try:
        choice = response["choices"][0]
        usage = response.get("usage") or {}
        used = usage.get("completion_tokens") if isinstance(usage, dict) else None
        if choice.get("finish_reason") == "length" or (isinstance(used, int) and used >= cap):
            raise OutputCapError(str(body.get("model", "Spark")), what, cap)
        return str(choice["message"]["content"])
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise MalformedResponseError(f"{what}: the response has no content") from exc


def object_masks(parsed: Any, size: tuple[int, int]) -> list[ObjectMask]:
    """Each numbered object's mask, full size."""
    return [
        ObjectMask(int(d.object_id), d.confidence, sam_adapter.full_mask(d, size))
        for d in sam_adapter.decoded(parsed)
        if d.object_id.isdigit()
    ]


def locate_text(locate: Prompt, parts: Sequence[PartPhrase], sheet: SheetContext) -> str:
    listed = "; ".join(
        f'"{p.phrase}" (printed label "{p.print_label}")' if p.print_label else f'"{p.phrase}"'
        for p in parts
    )
    return str(locate.template["user"]).format(
        listed=listed,
        reader=sheet.reader,
        width_mm=round(sheet.width_mm),
        height_mm=round(sheet.height_mm),
        min_part_mm=sheet.min_part_mm,
        gap_mm=sheet.gap_mm,
    )


def _plan(item: dict[str, Any], kinds: dict[str, str], listed: set[str]) -> dict[str, Any]:
    """One part's plan, with names checked against the listing: a line separates two areas
    the answer planned or nothing, and has no instances; a parent is a listed part other
    than itself."""
    name, kind = item["part"], item["kind"]
    parent = item.get("parent", "")
    parent = parent if parent in listed and parent != name else ""
    separates = tuple(dict.fromkeys(q for q in item.get("separates", []) if q != name))
    two_areas = len(separates) == _PAIR and all(kinds.get(q) == "area" for q in separates)
    line = kind == "line"
    return {
        "kind": kind,
        "members": tuple(m for m in item["members"] if m in listed and m != name),
        "parent": parent,
        "separates": separates if line and two_areas else (),
        "instances": ()
        if line or kind == "group"
        else tuple(Instance.model_validate(i) for i in item["instances"]),
    }


def merge_located(u: Understanding, answer: dict[str, Any]) -> Understanding:
    """The listed parts with what the locate call said about each, by exact name. A part
    the answer leaves out keeps kind None, so S2 sends it to the teacher. Shared regions
    keep their listed areas, and only those with two or more."""
    found: dict[str, dict[str, Any]] = {}
    listed = {p.phrase for p in u.parts}
    for item in answer["parts"]:
        if item["part"] in listed:
            found.setdefault(item["part"], item)
    kinds = {name: str(item["kind"]) for name, item in found.items()}
    parts = [
        p if p.phrase not in found else p.model_copy(update=_plan(found[p.phrase], kinds, listed))
        for p in u.parts
    ]
    shared = []
    for s in answer.get("shares_region", []):
        names = tuple(dict.fromkeys(q for q in s["parts"] if kinds.get(q) == "area"))
        if len(names) >= _PAIR:
            name = str(s["name"]).strip() or " and ".join(names)
            shared.append(SharedRegion(parts=names, name=name))
    return u.model_copy(
        update={
            "parts": parts,
            "located": True,
            "subject": str(answer.get("subject", "")).strip(),
            "shares_region": shared,
        }
    )


class LiveMetaClient:
    mode: Literal["live"] = "live"

    def __init__(
        self,
        rules: Meta,
        caller: Callable[[], LiveCaller],
        record_prefix: str | None = None,
    ) -> None:
        self._rules = rules
        self._models = rules.models
        self._make_caller = caller
        self._caller = caller()
        self._record_prefix = record_prefix

    @property
    def meter(self) -> CostMeter:
        return self._caller.meter

    @property
    def calls(self) -> int:
        return self._caller.calls

    @property
    def live_calls(self) -> int | None:
        return self._caller.calls

    @property
    def cache_tag(self) -> str:
        """Live answers depend on the model ids, so a model change re-runs S1 and S2."""
        return f"live:{self._models.spark}:{self._models.sam}"

    def cap_calls(self, cap: int) -> None:
        self._caller.cap = cap

    def for_job(self) -> MetaClient:
        return LiveMetaClient(self._rules, self._make_caller, self._record_prefix)

    def _sam_name(self, kind: str, part: str, retry: bool) -> str:
        """S2's names are one per part; a fix part gets a call count, since recordings are
        never overwritten and a teacher clicks several times."""
        if kind == "s2":
            return f"s2_{slug(part)}{'_retry' if retry else ''}"
        return f"{kind}_{slug(part)}_{self._caller.calls + 1:02d}"

    def _name(self, what: str) -> str | None:
        return None if self._record_prefix is None else f"{self._record_prefix}_{what}"

    async def _spark(self, what: str, figure_id: str, body: dict[str, Any]) -> dict[str, Any]:
        res = await self._caller.post_json(
            "/chat/completions",
            body,
            caller="s1",
            model=self._models.spark,
            describe=f"figure {figure_id[:12]}, {what}",
            units=spark_units,
            record_as=self._name(f"s1_{what}"),
            worst_case=spark_worst_case(body, self._rules),
        )
        return dict(json.loads(spark_content(res.body, body, f"S1 {what}")))

    async def understand(
        self, image: RGB, figure_id: str, prompt: Prompt, locate: Prompt, sheet: SheetContext
    ) -> Understanding:
        png = png_bytes(image)
        t = prompt.template
        cap = {"max_completion_tokens": self._rules.spark_limits.s1_max_completion_tokens}
        listing = await self._spark(
            "list",
            figure_id,
            spark_body(
                self._models.spark,
                t["system"],
                t["user"],
                png,
                ("FigureUnderstanding", LISTING_SCHEMA),
            )
            | cap,
        )
        u = Understanding.model_validate(listing)
        u = u.model_copy(update={"parts": u.parts[: self._rules.max_parts]})
        self.cap_calls(job_cap(len(u.parts), self._rules))
        if not u.parts or u.verdict == "describe_only":
            return u
        body = (
            spark_body(
                self._models.spark,
                None,
                locate_text(locate, u.parts, sheet),
                png,
                ("PartPoints", LOCATE_SCHEMA),
            )
            | cap
        )
        return merge_located(u, await self._spark("locate", figure_id, body))

    async def segment(
        self, image: RGB, figure_id: str, phrase: str, prompt: Prompt, what: str = ""
    ) -> list[Mask]:
        h, w = image.shape[:2]
        res = await self._caller.post_sse(
            "/responses",
            sam_adapter.request_body(self._models.sam, png_bytes(image), prompt.template, phrase),
            caller="s2",
            model=self._models.sam,
            describe=f"figure {figure_id[:12]} {w}x{h}, {what or 'phrase'}: {phrase}",
            units=lambda _usage: {"images": 1},
            record_as=self._name(f"{what}_{slug(phrase)}" if what else slug(phrase)),
            worst_case={"images": 1},
        )
        parsed = await sam_adapter.parse_events(res.body)
        return await asyncio.to_thread(sam_adapter.to_masks, parsed, (h, w), phrase)

    async def segment_points(
        self,
        image: RGB,
        figure_id: str,
        part: str,
        objects: Sequence[SamObject],
        prompt: Prompt,
        retry: bool = False,
        kind: str = "s2",
    ) -> list[ObjectMask]:
        h, w = image.shape[:2]
        body = sam_adapter.objects_request_body(
            self._models.sam,
            png_bytes(image),
            (w, h),
            [(list(pos), list(neg)) for pos, neg in objects],
            prompt.template["metadata"],
        )
        what = " retry" if retry else ""
        res = await self._caller.post_sse(
            "/responses",
            body,
            caller=kind,
            model=self._models.sam,
            describe=f"figure {figure_id[:12]} {w}x{h}, {len(objects)} objects for {part}{what}",
            units=lambda _usage: {"images": 1},
            record_as=self._name(self._sam_name(kind, part, retry)),
            worst_case={"images": 1},
        )
        parsed = await sam_adapter.parse_events(res.body)
        # Decoding is pure Python, about 1 s a mask: off the event loop, so the API answers
        # other requests meanwhile.
        return await asyncio.to_thread(object_masks, parsed, (w, h))

    async def transcribe(self, figure_id: str, wav: bytes, keywords: Sequence[str]) -> str:
        """Muse Voice Transcribe, the file endpoint, push to talk, with keyword hints."""
        req: dict[str, Any] = {
            "model": self._models.voice,
            "audioEncoding": "WAV",
            "mode": "PUSH_TO_TALK",
            "languageBias": ["English"],
        }
        if keywords:
            req["keywords"] = list(keywords)
        with wave.open(io.BytesIO(wav)) as w:
            seconds = w.getnframes() / w.getframerate()
        files: dict[str, tuple[str | None, bytes | str, str]] = {
            "request": (None, json.dumps(req), "application/json"),
            "audio": ("question.wav", wav, "audio/wav"),
        }
        digest = hashlib.sha256(wav).hexdigest()[:8]
        res = await self._caller.post_multipart(
            "/asr/transcribe",
            files,
            caller="ask",
            model=self._models.voice,
            describe=f"figure {figure_id[:12]}, question audio, {len(keywords)} keywords",
            units=lambda _usage: {"audio_seconds": float(math.ceil(seconds))},
            record_as=self._name(f"ask_transcribe_{digest}_{'kw' if keywords else 'nokw'}"),
            worst_case={"audio_seconds": float(math.ceil(seconds))},
        )
        if not isinstance(res.body, dict):
            raise MalformedResponseError("the transcribe response is not a JSON object")
        return str(res.body.get("transcript", "")).strip()

    async def answer(
        self,
        figure_id: str,
        png: bytes | None,
        system: str,
        user: str,
        schema: dict[str, Any],
        what: str,
    ) -> dict[str, Any]:
        """Muse Spark answers one question about the figure, at minimal reasoning effort and
        at most ASK_MAX_TOKENS; with png None, from the text alone."""
        body = spark_body(
            self._models.spark, system, user, png, ("FigureAnswer", schema), ASK_EFFORT, strict=True
        )
        body["max_completion_tokens"] = ASK_MAX_TOKENS
        digest = hashlib.sha256(user.encode()).hexdigest()[:8]
        res = await self._caller.post_json(
            "/chat/completions",
            body,
            caller="ask",
            model=self._models.spark,
            # The ledger is kept in git: a student's words never go in it, only their length.
            describe=f"figure {figure_id[:12]}, question of {len(what)} characters",
            units=spark_units,
            record_as=self._name(f"ask_{slug(what)[:40]}_{digest}"),
            worst_case=spark_worst_case(body, self._rules),
        )
        text = spark_content(res.body, body, "an answer")
        try:
            content = json.loads(text)
        except (TypeError, ValueError) as exc:
            raise MalformedResponseError("the answer has no JSON content") from exc
        if not isinstance(content, dict):
            raise MalformedResponseError("the answer is not a JSON object")
        return content
