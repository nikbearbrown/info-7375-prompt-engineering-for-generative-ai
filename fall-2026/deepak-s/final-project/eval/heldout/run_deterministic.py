"""The frozen deterministic held-out cases (eval/heldout/deterministic-cases.md) that live in
the API: S0 upload checks, tactile rules, publish refusals and the answer guard. The intent
cases are in intents.heldout.test.ts.

Written by Claude Code on Dec 18, 2026, after the freeze commit f1e4c39. The freeze covers the
cases and their expected outcomes, not this runner.

Mock Meta client only. The tests' network guard is installed and must see no outbound attempt.
Each S0 upload goes to a fresh app: the first run (Dec 18, 2026) sent all of them through one
app and tripped its upload limit (10 a minute, app/middleware.py) on H-S0-11 and H-S0-13; that
run's result for those two is recorded as invalid, a harness error (tracker rev 552).

Prints one JSON object per case and a closing object with the mismatches, the known mismatches
and the outbound attempts; eval/heldout/summary.py counts these rows with the intent cases' rows
(make heldout). Exit 0 when the cases that do not match their frozen expectation are exactly
KNOWN_MISMATCHES (packet/evidence.md, "Held-out set: deterministic results"); exit 1 otherwise.

    make heldout
    # or, from services/api: PYTHONPATH=. uv run python ../../eval/heldout/run_deterministic.py
"""

# ruff: noqa: PLR2004, PLR0915 - the cases' numbers are written out, one case after another

import asyncio
import io
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import box

from app import ask
from app.ask import Asker, AskRequest, MalformedResponseError
from app.braille.models import BrailleLine, Placement
from app.config import load_explore, load_tactile_rules
from app.geometry.layout import LayoutRegion
from app.geometry.sheet import Sheet
from app.geometry.validate import validate_sheet
from app.models.regions import RegionsFile, Texture
from app.paths import FIXTURES_DIR
from app.pipeline import s0_ingest, s5_render
from app.prompts import load_prompt
from tests import network_guard
from tests.test_api_figures import api_for

RULES = load_tactile_rules()
EARCONS = load_explore().earcons
HEART_PNG = (FIXTURES_DIR / "heart.png").read_bytes()
HEART_REGIONS = RegionsFile.from_json_obj(
    json.loads((FIXTURES_DIR / "qa" / "heart_v4_regions.json").read_text())
)
HEART_ID = "913ba16a635188097dbb235741e05e376d23cca17bdb1789aec79a1497a67ada"
MIB = 1024 * 1024
HEIC = Path(__file__).resolve().parent / "heart.heic"  # fixtures/heart.png through macOS sips
# Wrong expectations by Claude Code, system correct on the substance (tracker rev 553).
KNOWN_MISMATCHES = {"H-PB-4", "H-PB-8"}
RESULTS: list[dict[str, Any]] = []


def record(cid: str, expected: Any, actual: Any, ok: bool, note: str = "") -> None:
    row = {"id": cid, "pass": ok, "expected": expected, "actual": actual}
    if note:
        row["note"] = note
    RESULTS.append(row)
    print(json.dumps(row), flush=True)


def png(img: Image.Image, fmt: str = "PNG", **kw: Any) -> bytes:
    buf = io.BytesIO()
    img.save(buf, fmt, **kw)
    return buf.getvalue()


def heart_rgb() -> Image.Image:
    return Image.open(io.BytesIO(HEART_PNG)).convert("RGB")


def err(r: Any) -> tuple[int, str | None, str | None]:
    try:
        e = r.json().get("error") or {}
    except ValueError:
        e = {}
    return r.status_code, e.get("code"), e.get("message")


# ---------------------------------------------------------------- S0
async def s0_cases(heic: bytes) -> None:
    async def upload(api: Any, data: bytes, name: str, **form: str) -> tuple[int, Any, Any]:
        return err(await api.upload(data, name=name, **form))

    def lines_png(w: int, h: int, horizontal: bool) -> bytes:
        img = Image.new("RGB", (w, h), (255, 255, 255))
        d = ImageDraw.Draw(img)
        if horizontal:
            for y in range(0, h, 10):
                d.rectangle([0, y, w - 1, y + 3], fill=(0, 0, 0))
        else:
            for x in range(0, w, 10):
                d.rectangle([x, 0, x + 3, h - 1], fill=(0, 0, 0))
        return png(img)

    two_page = io.BytesIO()
    first = heart_rgb()
    first.save(two_page, "PDF", save_all=True, append_images=[heart_rgb()])
    half = Image.new("RGB", (1200, 900), (240, 240, 240))
    half.paste((224, 224, 224), (600, 0, 1200, 900))

    cases: list[tuple[str, bytes, str, dict[str, str], tuple[int, str | None, str | None]]] = [
        (
            "H-S0-1",
            png(heart_rgb(), "TIFF"),
            "heart.tif",
            {},
            (415, "unsupported_type", "Upload a PNG, JPEG or PDF file."),
        ),
        ("H-S0-2", heic, "heart.heic", {}, (415, "unsupported_type", None)),
        (
            "H-S0-3",
            b"\xff\xd8\xff" + bytes(10 * MIB + 1 - 3),
            "big.jpg",
            {},
            (413, "too_large", "The file is over 10 MB."),
        ),
        (
            "H-S0-4",
            png(Image.new("RGB", (1200, 900), (240, 240, 240))),
            "flat.png",
            {},
            (422, "blank", None),
        ),
        (
            "H-S0-5",
            png(heart_rgb().filter(ImageFilter.GaussianBlur(5))),
            "blur.png",
            {},
            (422, "blurry", None),
        ),
        ("H-S0-6", lines_png(4000, 100, horizontal=False), "thin.png", {}, (422, "too_thin", None)),
        (
            "H-S0-7",
            png(heart_rgb(), "JPEG", quality=90),
            "heart.jpg",
            {"page_index": "2"},
            (422, "bad_page", "An image has one page. Leave the page number at 1."),
        ),
        (
            "H-S0-8",
            two_page.getvalue(),
            "two.pdf",
            {"page_index": "2"},
            (422, "bad_page", "The PDF has 2 pages. Pick one of them."),
        ),
        (
            "H-S0-9",
            HEART_PNG[:4096],
            "cut.png",
            {},
            (422, "unreadable", "The image file could not be read."),
        ),
        (
            "H-S0-10",
            b"\xff\xd8\xff" + bytes(10 * MIB - 3),
            "limit.jpg",
            {},
            (422, "unreadable", "The image file could not be read."),
        ),
        ("H-S0-11", lines_png(3200, 100, horizontal=True), "edge.png", {}, (202, None, None)),
        ("H-S0-13", png(half), "half.png", {}, (422, "blank", None)),
    ]
    for cid, data, name, form, (st, code, msg) in cases:
        with tempfile.TemporaryDirectory() as tmp:
            async with api_for(Path(tmp)) as api:
                got = await upload(api, data, name, **form)
        ok = got[0] == st and got[1] == code and (msg is None or got[2] == msg)
        record(
            cid,
            {"status": st, "code": code, "message": msg},
            {"status": got[0], "code": got[1], "message": got[2], "bytes": len(data)},
            ok,
        )

    # H-S0-12: the comparison at min_sharpness, scorer stubbed.
    real = s0_ingest.sharpness
    s0_ingest.sharpness = lambda *a, **k: 0.15  # type: ignore[assignment]
    try:
        try:
            s0_ingest.ingest(HEART_PNG, 0, RULES.pipeline)
            got: Any = "returned without an error"
        except s0_ingest.IngestError as exc:
            got = f"IngestError {exc.code}"
    finally:
        s0_ingest.sharpness = real
    record(
        "H-S0-12",
        "returned without an error",
        got,
        got == "returned without an error",
        f"min_sharpness {RULES.pipeline.min_sharpness}",
    )


# ---------------------------------------------------------------- tactile rules
AX, AY, AW, AH = RULES.page.figure_area_mm("a4")


def sq(rid: str, x: float, y: float, s: float, texture: str | None = None) -> LayoutRegion:
    return LayoutRegion(
        id=rid,
        label=rid,
        polygon=box(AX + x, AY + y, AX + x + s, AY + y + s),
        score=0.9,
        source="sam",
        texture=texture,
    )  # type: ignore[arg-type]


def key(*ids: str) -> list[Texture]:
    return [Texture(id=t, meaning=t, earcon_hz=EARCONS.texture_hz[t]) for t in ids]  # type: ignore[arg-type]


def braille(rid: str, x: float, y: float, w: float, h: float) -> Placement:
    line = BrailleLine(text=rid, braille="⠁", x_mm=AX + x, y_mm=AY + y, width_mm=w, height_mm=h)
    return Placement(region_id=rid, kind="label", inside=False, line=line)


def sheet(
    regions: list[LayoutRegion],
    textures: list[Texture] | None = None,
    grade: str = "9_12",
    br: list[Placement] | None = None,
) -> Sheet:
    return Sheet(
        page="a4",
        grade_band=grade,
        regions=regions,
        textures=textures or [],  # type: ignore[arg-type]
        braille=br or [],
    )


def vs(s: Sheet) -> list[dict[str, Any]]:
    return [
        {"rule": v.rule, "regions": v.regions, "measured": round(v.measured, 4), "limit": v.limit}
        for v in validate_sheet(s, RULES)
    ]


def tr_cases() -> None:
    assert (AX, AY, AW, AH) == (25.4, 25.4, 159.2, 246.2), (AX, AY, AW, AH)
    gap = RULES.spacing.min_gap_mm
    five = ["dots", "lines", "grid", "cross", "solid"]

    def one(cid: str, s: Sheet, expected: list[dict[str, Any]]) -> None:
        got = vs(s)
        ok = len(got) == len(expected) and all(
            g["rule"] == e["rule"]
            and ("regions" not in e or g["regions"] == e["regions"])
            and ("measured" not in e or abs(g["measured"] - e["measured"]) < 1e-6)
            and ("limit" not in e or g["limit"] == e["limit"])
            for g, e in zip(got, expected, strict=False)
        )
        record(cid, expected, got, ok)

    one(
        "H-TR-1",
        sheet([sq("m", 0, 0, 30), sq("n", 33.0, 0, 30)]),
        [{"rule": "min_gap", "regions": ["m", "n"], "measured": 3.0, "limit": gap}],
    )
    one("H-TR-2", sheet([sq("m", 0, 0, 30), sq("n", 33.3, 0, 30)]), [])
    one(
        "H-TR-3",
        sheet([sq("e", 135.2, 50, 30)]),
        [{"rule": "inside_page", "regions": ["e"], "measured": 180.0}],
    )
    one(
        "H-TR-4",
        sheet([sq("q", 0, 0, 30), sq("q", 50, 0, 30), sq("q", 100, 0, 30)]),
        [{"rule": "ids", "regions": ["q"], "measured": 3, "limit": 1}],
    )
    one(
        "H-TR-5",
        sheet([sq("g", 0, 0, 30, "grid")], key("dots")),
        [{"rule": "texture_unknown", "regions": ["g"]}],
    )
    one(
        "H-TR-6",
        sheet(
            [
                sq(f"t{i}", x, 0, 22, t)
                for i, (x, t) in enumerate(zip([0, 34, 68], five[:3], strict=True), 1)
            ],
            key(*five[:3]),
            "k5",
        ),
        [],
    )
    seven = [
        sq(f"t{i}", x, 0, 22, t)
        for i, (x, t) in enumerate(zip([0, 34, 68, 102, 136], five, strict=True), 1)
    ]
    one("H-TR-7", sheet(seven, key(*five), "6_8"), [])
    one(
        "H-TR-8",
        sheet(seven, key(*five), "k5"),
        [{"rule": "texture_count", "regions": [], "measured": 5, "limit": 3}],
    )
    one("H-TR-9", sheet([sq("m", 0, 0, 30), sq("n", 33.2, 0, 30)]), [])
    one(
        "H-TR-10",
        sheet([sq("m", 0, 0, 30), sq("n", 33.19, 0, 30)]),
        [{"rule": "min_gap", "regions": ["m", "n"], "measured": 3.19, "limit": gap}],
    )
    one("H-TR-11", sheet([sq("m", 0, 0, 30), sq("n", 33.21, 0, 30)]), [])
    one("H-TR-12", sheet([sq("a", 0, 0, 30)], br=[braille("a", 34.7, 10, 12, 6)]), [])
    one("H-TR-13", sheet([sq("s", 0, 0, 6.4)]), [])
    one(
        "H-TR-14",
        sheet(
            [sq("a", 0, 0, 30), sq("b", 100, 0, 30)],
            br=[braille("a", 40, 50, 12, 6), braille("b", 55.2, 50, 12, 6)],
        ),
        [],
    )


# ---------------------------------------------------------------- publish refusals
async def pb_cases() -> None:
    async def fresh(api: Any) -> str:
        fid: str = (await api.upload()).json()["figure_id"]
        await api.wait(fid)
        return fid

    async def patch(api: Any, fid: str, rid: str, body: dict[str, Any]) -> Any:
        r = await api.http.patch(f"/api/figures/{fid}/regions/{rid}", json=body)
        if r.status_code == 202:
            await api.wait(fid)
        return r

    async def check(api: Any, fid: str, rid: str) -> Any:
        return await patch(api, fid, rid, {"op": "check", "seen": await api.seen(fid)})

    async def publish(api: Any, fid: str) -> Any:
        return await api.http.post(f"/api/figures/{fid}/publish")

    def out_dir(api: Any, fid: str) -> Path:
        job = api.service.jobs.latest_done(fid)
        out = api.service.runner.output_dir(job)
        assert out is not None
        return Path(out)

    def steps_ok(*rs: Any) -> list[int]:
        return [r.status_code for r in rs]

    async def case(cid: str, body: Any) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            async with api_for(Path(tmp)) as api:
                await body(api)

    async def pb1(api: Any) -> None:
        fid = await fresh(api)
        s = steps_ok(await check(api, fid, "r3"), await patch(api, fid, "r3", {"op": "uncheck"}))
        got = err(await publish(api, fid))
        record(
            "H-PB-1",
            {"status": 409, "code": "nothing_touchable"},
            {"steps": s, "status": got[0], "code": got[1]},
            s == [202, 202] and got[:2] == (409, "nothing_touchable"),
        )

    async def pb2(api: Any) -> None:
        fid = await fresh(api)
        s = steps_ok(
            await check(api, fid, "r1"),
            await patch(
                api,
                fid,
                "r1",
                {"op": "describe", "description": "The outer chamber holds the rest."},
            ),
        )
        got = err(await publish(api, fid))
        record(
            "H-PB-2",
            {"status": 409, "code": "checks_stale", "message names": "r1"},
            {"steps": s, "status": got[0], "code": got[1], "message": got[2]},
            s == [202, 202] and got[:2] == (409, "checks_stale") and "r1" in (got[2] or ""),
        )

    async def pb3(api: Any) -> None:
        fid = await fresh(api)
        old = await api.seen(fid)
        s = steps_ok(await patch(api, fid, "r3", {"op": "label", "label": "right room"}))
        got = err(await patch(api, fid, "r3", {"op": "check", "seen": old}))
        record(
            "H-PB-3",
            {"status": 409, "code": "view_stale"},
            {"steps": s, "status": got[0], "code": got[1]},
            s == [202] and got[:2] == (409, "view_stale"),
        )

    async def pb4(api: Any) -> None:
        fid = await fresh(api)
        got = err(await check(api, fid, "r99"))
        exp = (422, "edit_invalid", "There is no part r99 to check.")
        record(
            "H-PB-4",
            dict(zip(["status", "code", "message"], exp, strict=True)),
            {"status": got[0], "code": got[1], "message": got[2]},
            got == exp,
        )

    async def pb5(api: Any) -> None:
        fid = await fresh(api)
        seen = {**(await api.seen(fid)), "edit_version": -1}
        got = err(await patch(api, fid, "r1", {"op": "check", "seen": seen}))
        record(
            "H-PB-5",
            {"status": 422, "code": "invalid_request"},
            {"status": got[0], "code": got[1]},
            got[:2] == (422, "invalid_request"),
        )

    async def pb6(api: Any) -> None:
        fid = await fresh(api)
        s = steps_ok(await check(api, fid, "r1"))
        (out_dir(api, fid) / s5_render.REPORT_FILE).write_text("[{", "utf-8")
        got = err(await publish(api, fid))
        record(
            "H-PB-6",
            {"status": 409, "code": "rules_unchecked"},
            {"steps": s, "status": got[0], "code": got[1]},
            s == [202] and got[:2] == (409, "rules_unchecked"),
        )

    async def pb7(api: Any) -> None:
        fid = await fresh(api)
        v = {
            "rule": "min_gap",
            "regions": ["r3"],
            "measured": 2.0,
            "limit": RULES.spacing.min_gap_mm,
            "message": "r3 is 2.00 mm from its neighbor",
        }
        (out_dir(api, fid) / s5_render.REPORT_FILE).write_text(json.dumps([v]), "utf-8")
        r = await publish(api, fid)
        got = err(r)
        listed = r.json().get("error", {}).get("violations")
        want = [{k: v[k] for k in ("regions", "rule", "measured", "limit")}]
        record(
            "H-PB-7",
            {"status": 409, "code": "rules_violated", "violations": want},
            {"status": got[0], "code": got[1], "violations": listed},
            got[:2] == (409, "rules_violated") and listed == want,
        )

    async def pb8(api: Any) -> None:
        fid = await fresh(api)
        s = steps_ok(
            await check(api, fid, "r1"),
            await patch(
                api,
                fid,
                "r1",
                {"op": "describe", "description": "The outer chamber holds the rest."},
            ),
        )
        first = err(await publish(api, fid))
        s += steps_ok(await patch(api, fid, "r1", {"op": "uncheck"}), await check(api, fid, "r3"))
        r = await publish(api, fid)
        touch: dict[str, bool] = {}
        if r.status_code in (200, 201):
            v = r.json()["version"]
            doc = (await api.http.get(f"/api/figures/{fid}/published/{v}/regions.json")).json()
            for x in doc["regions"]:
                pid = x["id"].partition("_")[0]
                if pid in ("r1", "r3"):
                    touch[pid] = touch.get(pid, False) or x["touchable"]
        ok = (
            s == [202, 202, 202, 202]
            and first[:2] == (409, "checks_stale")
            and r.status_code == 200
            and touch == {"r1": False, "r3": True}
        )
        record(
            "H-PB-8",
            {"status": 200, "r1 touchable": False, "other part (r3) touchable": True},
            {"steps": s, "first publish": first[:2], "status": r.status_code, "touchable": touch},
            ok,
            "Other part chosen by the runner: r3, a leaf part of the synthetic figure.",
        )

    for cid, body in [
        ("H-PB-1", pb1),
        ("H-PB-2", pb2),
        ("H-PB-3", pb3),
        ("H-PB-4", pb4),
        ("H-PB-5", pb5),
        ("H-PB-6", pb6),
        ("H-PB-7", pb7),
        ("H-PB-8", pb8),
    ]:
        await case(cid, body)


# ---------------------------------------------------------------- answer guard
class FakeClient:
    def __init__(self, raw: dict[str, Any]) -> None:
        self.raw = raw

    def for_job(self) -> "FakeClient":
        return self

    def cap_calls(self, cap: int) -> None:
        pass

    async def answer(self, *a: Any) -> dict[str, Any]:
        return self.raw


async def ag_cases() -> None:
    prompt = load_prompt(ask.PROMPT)

    async def run(raw: dict[str, Any]) -> Any:
        a = Asker(
            FakeClient(raw),
            prompt.template["system"],
            prompt.template["user"],
            lambda fid, v: (HEART_REGIONS, b"png"),
        )
        try:
            ans = await a.ask(AskRequest(figure_id=HEART_ID, question="held-out case"), None)
            return {
                "answer": ans.answer,
                "source": ans.source,
                "cites": ans.cited_part_ids,
                "rule_fallback": ans.rule_fallback,
            }
        except MalformedResponseError as exc:
            return f"MalformedResponseError: {exc}"

    def reply(
        text: str, source: str, cites: list[str], described: str | None = None
    ) -> dict[str, Any]:
        r: dict[str, Any] = {"answer_text": text, "source": source, "cited_part_ids": cites}
        if described:
            r["described_part_id"] = described
        return {"reply": r}

    async def one(cid: str, raw: dict[str, Any], expected: Any, check: Any) -> None:
        got = await run(raw)
        record(cid, expected, got, bool(check(got)))

    s1 = "The left ventricle is at the lower right."
    await one(
        "H-AG-1",
        reply(s1, "figure", ["r14", "r8"]),
        {"answer": s1, "cites": ["r14"]},
        lambda g: (
            isinstance(g, dict)
            and g["answer"] == s1
            and g["cites"] == ["r14"]
            and g["source"] == "figure"
        ),
    )
    await one(
        "H-AG-2",
        reply("The heart beats about 70 times a minute.", "off_figure", []),
        {"answer": ask.OFF_FIGURE, "cites": []},
        lambda g: isinstance(g, dict) and g["answer"] == ask.OFF_FIGURE and g["cites"] == [],
    )
    await one(
        "H-AG-3",
        reply("The right ventricle pumps blood to the lungs.", "teacher_description", ["r6"], "r6"),
        {"answer": ask.UNSURE, "source": "unsure", "rule_fallback": True},
        lambda g: (
            isinstance(g, dict)
            and g["answer"] == ask.UNSURE
            and g["source"] == "unsure"
            and g["rule_fallback"] is True
        ),
    )
    await one(
        "H-AG-4",
        reply("", "figure", []),
        {"answer": ask.UNSURE, "source": "unsure"},
        lambda g: isinstance(g, dict) and g["answer"] == ask.UNSURE and g["source"] == "unsure",
    )
    three = "The left ventricle is at the lower right. It is the largest part. It has thick walls."
    two = "The left ventricle is at the lower right. It is the largest part."
    await one(
        "H-AG-5",
        reply(three, "figure", ["r14"]),
        {"answer": two},
        lambda g: isinstance(g, dict) and g["answer"] == two,
    )
    dash = "The left ventricle is at the lower right \u2014 below the left atrium."
    undashed = "The left ventricle is at the lower right, below the left atrium."
    await one(
        "H-AG-6",
        reply(dash, "figure", ["r14", "r13"]),
        {"answer": undashed},
        lambda g: isinstance(g, dict) and g["answer"] == undashed,
    )
    await one(
        "H-AG-7",
        {"reply": {"answer_text": s1, "source": "figure"}},
        "MalformedResponseError",
        lambda g: isinstance(g, str) and g.startswith("Malformed"),
    )
    await one(
        "H-AG-8",
        reply(s1, "guess", ["r14"]),
        "MalformedResponseError",
        lambda g: isinstance(g, str) and g.startswith("Malformed"),
    )

    schema = ask.answer_schema(HEART_REGIONS)
    shapes = schema["properties"]["reply"]["anyOf"]
    described = [
        s["properties"]["described_part_id"]["enum"]
        for s in shapes
        if "described_part_id" in s["properties"]
    ]
    cited = [s["properties"]["cited_part_ids"]["items"]["enum"] for s in shapes]
    part_ids = sorted({r.id.partition("_")[0] for r in HEART_REGIONS.regions})
    got9 = {
        "described_part_id enum": described,
        "cited_part_ids enums": cited,
        "sheet part ids": part_ids,
    }
    ok9 = (
        described == [["r5", "r14"]] or [sorted(d) for d in described] == [["r14", "r5"]]
    ) and all(sorted(c) == part_ids for c in cited)
    record(
        "H-AG-9",
        {"described_part_id": ["r5", "r14"], "cited_part_ids": "the sheet's part ids"},
        got9,
        ok9,
    )

    await one(
        "H-AG-10",
        reply(two, "figure", ["r14"]),
        {"answer": two, "source": "figure", "cites": ["r14"]},
        lambda g: (
            isinstance(g, dict)
            and g["answer"] == two
            and g["source"] == "figure"
            and g["cites"] == ["r14"]
        ),
    )


async def main() -> int:
    network_guard.install()
    try:
        await s0_cases(HEIC.read_bytes())
        tr_cases()
        await pb_cases()
        await ag_cases()
        attempts = network_guard.take_attempts()
    finally:
        network_guard.uninstall()
    mismatched = sorted((r["id"] for r in RESULTS if not r["pass"]), key=str)
    # No case count here: these are 45 of the 56 cases. summary.py counts all 56, with the
    # intent cases, and reads the known mismatches and outbound attempts from this row.
    print(
        json.dumps(
            {
                "mismatched": mismatched,
                "known mismatches": sorted(KNOWN_MISMATCHES),
                "outbound attempts": len(attempts),
            }
        )
    )
    return 0 if set(mismatched) == KNOWN_MISMATCHES and not attempts else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
