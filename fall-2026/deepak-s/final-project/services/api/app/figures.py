"""What the figure routes call: submitting uploads, teacher edits, publishing, and finding
the files to serve.

Every figure has one admission lock. Submit, edit and publish decide under it, so two
requests for the same figure cannot both start a pipeline run or both take the same
version number. Runs of one figure also queue behind each other on a second lock, which
admission never waits on, so a request is not held up by a running pipeline.

Publishing copies regions.json, tactile.svg and print.pdf into
data/published/<figure_id>/<n>/, read-only and never overwritten, with approvals.json: each
touchable part's check, its fingerprint and the view it was made on. Explore loads these. A
version is published only when the tactile rules report written with those exact files has
no violation and no check has gone stale; there is no override.

A check is bound to what the teacher saw (packet/plan.md, contract 1): it names the draft's
edit version and the sha256 of the regions.json and rules report the page rendered, and the
server stores each named part's fingerprint from that same regions.json."""

import asyncio
import base64
import hashlib
import json
import shutil
import stat
import time
import uuid
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field

from app import ask
from app.errors import ApiError
from app.geometry import points as gp
from app.geometry.layout import part_id_of
from app.geometry.validate import Violation
from app.meta.client import MetaClient
from app.meta.cost import BudgetExceededError
from app.meta.live import LiveCallCapError, LiveCallError
from app.meta.mock import MockFixtureMissingError
from app.models.regions import RegionsFile
from app.pipeline import db
from app.pipeline.approvals import check_state, fingerprints, part_views
from app.pipeline.edits import (
    MAX_POINTS,
    CheckEdit,
    Edit,
    EditError,
    EditStore,
    OutlineEdit,
    SeenView,
    annotations,
)
from app.pipeline.jobs import JobOptions, JobRecord, JobStore
from app.pipeline.outlines import OutlineError, check_points, old_outline, spill_of
from app.pipeline.runner import NotReadyError, Runner
from app.pipeline.s5_render import (
    PDF_FILE,
    REGIONS_FILE,
    REPAIRS_FILE,
    REPORT_FILE,
    SVG_FILE,
    WARNINGS_FILE,
)
from app.prompts import load_prompt
from app.render.preview import preview

MEDIA_TYPES = {
    REGIONS_FILE: "application/json",
    SVG_FILE: "image/svg+xml",
    PDF_FILE: "application/pdf",
}
SOURCE_FILE = "source.png"
# For the teacher's review only: never copied into a published version.
DRAFT_ONLY_TYPES = {
    REPORT_FILE: "application/json",
    WARNINGS_FILE: "application/json",
    REPAIRS_FILE: "application/json",
    SOURCE_FILE: "image/png",
}
APPROVALS_FILE = "approvals.json"
# Written at publish, so only a published version has it.
PUBLISHED_ONLY_TYPES = {APPROVALS_FILE: "application/json"}
_RETRYABLE_JOB_ERRORS = {"stage_failed", "meta_busy", "meta_unreachable", "meta_malformed"}
_READ_ONLY = stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Publication(BaseModel):
    model_config = ConfigDict(frozen=True)

    figure_id: str
    version: int
    job_id: str
    edit_version: int
    files: dict[str, str]  # file name -> sha256
    created_at: str


class PublishStore:
    def __init__(self, db_path: Path, root: Path) -> None:
        self.db_path = db_path
        self.root = root
        db.init(db_path)

    def list(self, figure_id: str) -> list[Publication]:
        with db.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM publications WHERE figure_id = ? ORDER BY version", (figure_id,)
            ).fetchall()
        return [Publication(**{**dict(r), "files": json.loads(r["files"])}) for r in rows]

    def get(self, figure_id: str, version: int | None) -> Publication | None:
        """One version, or the newest when version is None."""
        pubs = self.list(figure_id)
        if version is None:
            return pubs[-1] if pubs else None
        return next((p for p in pubs if p.version == version), None)

    def path(self, pub: Publication, name: str) -> Path:
        return self.root / pub.figure_id / str(pub.version) / name

    def publish(
        self, job: JobRecord, source: Path, approvals: Sequence[dict[str, Any]] = ()
    ) -> Publication:
        """Copies the job's outputs into the next numbered version, read-only, with the
        approval records of its touchable parts."""
        latest = self.get(job.figure_id, None)
        version = 1 if latest is None else latest.version + 1
        final = self.root / job.figure_id / str(version)
        if final.exists():
            raise FileExistsError(f"published version {version} already exists")
        tmp = final.parent / f".tmp-{uuid.uuid4().hex}"
        tmp.mkdir(parents=True)
        try:
            for name in MEDIA_TYPES:
                shutil.copyfile(source / name, tmp / name)
            record = {
                "figure_id": job.figure_id,
                "version": version,
                "edit_version": job.edit_version,
                "approvals": list(approvals),
            }
            (tmp / APPROVALS_FILE).write_text(json.dumps(record, indent=1) + "\n", "utf-8")
            names = [*MEDIA_TYPES, APPROVALS_FILE]
            for name in names:
                (tmp / name).chmod(_READ_ONLY)
            files = {name: file_digest(tmp / name) for name in names}
            tmp.rename(final)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp, ignore_errors=True)
        pub = Publication(
            figure_id=job.figure_id,
            version=version,
            job_id=job.id,
            edit_version=job.edit_version,
            files=files,
            created_at=db.now(),
        )
        with db.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO publications (figure_id, version, job_id, edit_version, files, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    pub.figure_id,
                    pub.version,
                    pub.job_id,
                    pub.edit_version,
                    json.dumps(pub.files),
                    pub.created_at,
                ),
            )
        return pub


def job_json(job: JobRecord) -> dict[str, object]:
    error = None
    if job.error_code is not None:
        error = {
            "code": job.error_code,
            "message": job.error_message,
            "retryable": job.error_code in _RETRYABLE_JOB_ERRORS,
        }
    return {
        "id": job.id,
        "status": job.status,
        "stage": job.stage,
        "options": job.options.model_dump(mode="json"),
        "edit_version": job.edit_version,
        "stages": [s.model_dump() for s in job.stages],
        "error": error,
    }


VIEW_STALE = (
    "The figure changed after this page loaded it. Look at the parts again, then check them."
)
NOTHING_TOUCHABLE = (
    "No part is checked yet, so a student could touch nothing on this sheet. "
    "Check the parts you have looked at, then publish."
)


def check_touchable(out: Path) -> None:
    """Raises a 409 when no region of these outputs is touchable: a part is touchable only
    once the teacher checks it, and a sheet with nothing to touch is no use to a student."""
    regions = RegionsFile.from_json_obj(json.loads((out / "regions.json").read_text("utf-8")))
    if not any(r.touchable for r in regions.regions):
        raise ApiError(409, "nothing_touchable", NOTHING_TOUCHABLE)


def check_report(out: Path, edit_version: int) -> None:
    """Raises a 409 unless the rules report next to these outputs is present and empty."""
    try:
        raw = json.loads((out / REPORT_FILE).read_text("utf-8"))
        report = [Violation.model_validate(v) for v in raw]
    except (OSError, ValueError) as exc:
        raise ApiError(
            409,
            "rules_unchecked",
            "This version has no tactile rules report, so it cannot be published.",
        ) from exc
    if not report:
        return
    n = len(report)
    raise ApiError(
        409,
        "rules_violated",
        f"This version breaks {n} tactile rule{'s' if n > 1 else ''}. Fix "
        f"{'them' if n > 1 else 'it'} with an edit, then publish again.",
        extra={
            "edit_version": edit_version,
            "violations": [
                {"regions": v.regions, "rule": v.rule, "measured": v.measured, "limit": v.limit}
                for v in report
            ],
        },
    )


def _part_order(pid: str) -> tuple[str, int]:
    return pid[:1], int(pid[1:]) if pid[1:].isdigit() else 0


def stale_message(stale: list[tuple[str, str]]) -> str:
    named = ", ".join(f"{label} ({pid})" for pid, label in stale)
    one = len(stale) == 1
    return (
        f"{'This part has' if one else 'These parts have'} changed since you checked "
        f"{'it' if one else 'them'}: {named}. Check {'it' if one else 'them'} again, or leave "
        f"{'it' if one else 'them'} unchecked, then publish."
    )


def approval_records(out: Path, edits: list[Edit]) -> list[dict[str, Any]]:
    """The approval record of each touchable part of these outputs. Raises a 409 naming
    every part whose latest check no longer matches the part as it is now."""
    regions = RegionsFile.from_json_obj(json.loads((out / REGIONS_FILE).read_text("utf-8")))
    notes = annotations(edits)
    state = check_state(regions, notes.checks, notes.members)
    labels = {r.id: r.label for r in regions.regions}
    if state.stale:
        stale = [(p, labels.get(p, p)) for p in state.stale]
        extra = {"parts": list(state.stale)}
        raise ApiError(409, "checks_stale", stale_message(stale), extra=extra)
    records = []
    for pid in sorted(state.touchable, key=_part_order):
        seen = notes.seen.get(pid)
        records.append(
            {
                "part": pid,
                "label": labels.get(pid, pid),
                "fingerprint": state.fingerprints[pid],
                "seen": None if seen is None else seen.model_dump(),
            }
        )
    return records


# Fix outline: a teacher's points for one part, previewed and then accepted as an edit.


class FixPoints(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    positive: list[tuple[int, int]] = Field(max_length=MAX_POINTS)
    negative: list[tuple[int, int]] = Field(default=[], max_length=MAX_POINTS)


class _Fix:
    """What one preview or accept works from."""

    def __init__(self, job: JobRecord, phrase: str, region: str, context: Any) -> None:
        self.job, self.phrase, self.region = job, phrase, region
        self.ing, self.u, self.g, self.rec = context


# Accepting a previewed outline is answered from the cache, with no call
# (Runner.outline_mask), so it still works at the cap.
FIX_CAP = (
    "This figure used its fix calls for this version. "
    "An outline you already previewed can still be accepted: it needs no new call."
)


FIX_BUDGET = (
    "The Meta API budget for this project is used up, so SAM cannot draw an outline now. "
    "An outline you already previewed can still be accepted: it needs no new call."
)


def _fix_errors(exc: Exception) -> ApiError:
    if isinstance(exc, MockFixtureMissingError):
        return ApiError(
            503,
            "fix_unavailable",
            "Fixing an outline needs live mode (LIVE=1), or recorded answers in mock mode.",
        )
    if isinstance(exc, LiveCallCapError):
        return ApiError(429, "fix_cap", FIX_CAP)
    if isinstance(exc, BudgetExceededError):
        return ApiError(429, "budget", FIX_BUDGET)
    return ApiError(502, "sam_failed", "SAM did not answer. Try the click again.", True)


class FixMixin:
    """FigureService's Fix outline methods."""

    runner: Runner
    jobs: JobStore
    edits: EditStore
    _fix_clients: dict[tuple[str, int], MetaClient]
    _scenes: dict[str, gp.Scene]

    async def _fix(self, figure_id: str, region: str) -> _Fix:
        job = self.jobs.latest_done(figure_id, self.edits.version(figure_id))
        out = None if job is None else self.runner.output_dir(job)
        if job is None or out is None:
            raise ApiError(409, "not_ready", "The latest edits are still being applied.", True)
        try:
            context = await self.runner.fix_context(job)
        except NotReadyError as exc:
            raise ApiError(409, "not_ready", str(exc), True) from exc
        regions = json.loads((out / REGIONS_FILE).read_text("utf-8"))
        rec = context[3]
        phrase = None
        for r in regions["regions"]:
            if r["id"] != region:
                continue
            if not r["touchable"]:
                phrase = r["label"]  # a spill suggestion carries the part's own name
            else:
                part = next((p for p in rec.parts if p.id == part_id_of(region)), None)
                phrase = None if part is None else part.mask.label
        for t in regions.get("needs_teacher", []):
            if t["id"] == region:
                phrase = t["label"]
        if phrase is None:
            raise ApiError(
                422,
                "edit_invalid",
                f"There is no part {region} to fix. A part added by name cannot be fixed; "
                "delete it and fix the part it was meant to be.",
            )
        return _Fix(job, phrase, region, context)

    async def _scene(self, figure_id: str, image: Any) -> gp.Scene:
        if figure_id not in self._scenes:
            delta = float(self.runner.rules.layout.color_group_max_delta)
            self._scenes[figure_id] = await asyncio.to_thread(gp.scene_of, image, delta)
        return self._scenes[figure_id]

    def _fix_client(self, figure_id: str) -> MetaClient:
        key = (figure_id, self.edits.version(figure_id))
        if key not in self._fix_clients:
            client = self.runner.client.for_job()
            client.cap_calls(self.runner.rules.meta.fix_call_cap)
            self._fix_clients[key] = client
        return self._fix_clients[key]

    async def _mask(self, fix: _Fix, points: FixPoints) -> tuple[Any, str, float]:
        client = self._fix_client(fix.job.figure_id)
        t0 = time.perf_counter()
        try:
            mask, outcome = await self.runner.outline_mask(
                fix.job.figure_id, fix.phrase, points.positive, points.negative, client
            )
        except (
            MockFixtureMissingError,
            LiveCallCapError,
            LiveCallError,
            BudgetExceededError,
            httpx.HTTPError,
        ) as exc:
            raise _fix_errors(exc) from exc
        return mask, outcome, (time.perf_counter() - t0) * 1000

    async def fix_preview(self, figure_id: str, region: str, points: FixPoints) -> dict[str, Any]:
        """SAM's mask for the teacher's points, drawn over the figure beside the old outline,
        with the warnings and the spill check. No points: the figure and the old outline."""
        fix = await self._fix(figure_id, region)
        scene = await self._scene(figure_id, fix.ing.image)
        try:
            warnings = check_points(scene, points.positive, points.negative)
        except OutlineError as exc:
            raise ApiError(422, "point_refused", str(exc)) from exc
        mask, outcome, ms, spill = None, None, None, []
        if points.positive:
            mask, outcome, ms = await self._mask(fix, points)
            spill = spill_of(fix.phrase, mask, fix.g, fix.u) if mask.any() else []
        old = old_outline(fix.phrase, fix.g)
        png, scale = await asyncio.to_thread(
            preview, fix.ing.image, mask, old, points.positive, points.negative
        )
        h, w = fix.ing.image.shape[:2]
        client = self._fix_client(figure_id)
        return {
            "part": fix.phrase,
            "region": region,
            "width": w,
            "height": h,
            "scale": scale,
            "image": "data:image/png;base64," + base64.b64encode(png).decode(),
            "warnings": warnings,
            "spill": spill,
            "empty": bool(points.positive) and mask is not None and not mask.any(),
            "area_px": 0 if mask is None else int(mask.sum()),
            "outcome": outcome,
            "latency_ms": None if ms is None else round(ms, 1),
            "calls": getattr(client, "live_calls", None),
            "call_cap": self.runner.rules.meta.fix_call_cap,
        }

    async def fix_accept(
        self, figure_id: str, region: str, points: FixPoints
    ) -> tuple[int, JobRecord]:
        """The outline as an edit: the points, the part, and the spill check's answer."""
        if not points.positive:
            raise ApiError(422, "invalid_request", "An outline needs at least one positive point.")
        fix = await self._fix(figure_id, region)
        scene = await self._scene(figure_id, fix.ing.image)
        try:
            check_points(scene, points.positive, points.negative)
        except OutlineError as exc:
            raise ApiError(422, "point_refused", str(exc)) from exc
        mask, _, _ = await self._mask(fix, points)
        if not mask.any():
            raise ApiError(422, "edit_invalid", "SAM found no outline at these points.")
        edit = OutlineEdit(
            op="outline",
            region=region,
            part=fix.phrase,
            positive=points.positive,
            negative=points.negative,
            spill=spill_of(fix.phrase, mask, fix.g, fix.u),
        )
        return await self.edit(figure_id, edit)  # type: ignore[attr-defined, no-any-return]


class FigureService(FixMixin):
    def __init__(self, runner: Runner, publications: PublishStore) -> None:
        self.runner = runner
        self.jobs: JobStore = runner.jobs
        self.edits: EditStore = runner.edits
        self.publications = publications
        self._admit: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._run: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._tasks: set[asyncio.Task[JobRecord]] = set()
        self._fix_clients: dict[tuple[str, int], MetaClient] = {}
        self._scenes: dict[str, gp.Scene] = {}
        self._asker: ask.Asker | None = None

    def asker(self) -> ask.Asker:
        """Explore's questions, on the published figures and the pipeline's Meta client."""
        if self._asker is None:
            prompt = load_prompt(ask.PROMPT)
            self._asker = ask.Asker(
                self.runner.client,
                str(prompt.template["system"]),
                str(prompt.template["user"]),
                self._published_figure,
            )
        return self._asker

    def _published_figure(self, figure_id: str, version: int | None) -> tuple[RegionsFile, bytes]:
        """A published version's regions.json and the figure image it was made from."""
        pub = self.published(figure_id, version)
        obj = json.loads(self.publications.path(pub, REGIONS_FILE).read_text("utf-8"))
        return RegionsFile.from_json_obj(obj), self.runner.source_image(figure_id).read_bytes()

    def _start(self, job: JobRecord) -> None:
        task = asyncio.create_task(self._run_job(job))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _run_job(self, job: JobRecord) -> JobRecord:
        async with self._run[job.figure_id]:
            return await self.runner.run(job.id)

    async def drain(self) -> None:
        """Waits for every pipeline run started so far."""
        while self._tasks:
            await asyncio.gather(*self._tasks)

    async def submit(
        self, data: bytes, page_index: int, options: JobOptions
    ) -> tuple[JobRecord, bool]:
        """The job for this image and options, and whether it is new. The same image again
        gets the job it already has, unless that job failed or ran on another pipeline
        version (Runner.pipeline_version)."""
        ing, s0 = await asyncio.to_thread(self.runner.ingest, data, page_index)
        fid = ing.figure_id
        async with self._admit[fid]:
            edit_version = self.edits.version(fid)
            pipeline = self.runner.pipeline_version(options)
            live = self.jobs.find_live(fid, options, edit_version, pipeline)
            if live is not None:
                return live, False
            job = self.runner.create_job(fid, options, edit_version, s0)
            self._start(job)
            return job, True

    def status(self, figure_id: str) -> dict[str, object]:
        job = self.jobs.latest_for_figure(figure_id)
        if job is None:
            raise ApiError(404, "not_found", "There is no figure with that id.")
        return {
            "figure_id": figure_id,
            "job": job_json(job),
            "edit_version": self.edits.version(figure_id),
            "published": [p.version for p in self.publications.list(figure_id)],
        }

    def draft_file(self, figure_id: str, name: str) -> Path:
        """The newest finished output, for the teacher's review, or the source image."""
        self._known(figure_id)
        if name == SOURCE_FILE:
            return self.runner.source_image(figure_id)
        job = self.jobs.latest_done(figure_id)
        out = None if job is None else self.runner.output_dir(job)
        if out is None:
            raise ApiError(409, "not_ready", "The figure is still being processed.", True)
        return out / name

    def _known(self, figure_id: str) -> None:
        if self.jobs.latest_for_figure(figure_id) is None:
            raise ApiError(404, "not_found", "There is no figure with that id.")

    async def edit(self, figure_id: str, edit: Edit) -> tuple[int, JobRecord]:
        """Checks the edit against the current parts, stores it as the next version and
        starts a run that applies it."""
        self._known(figure_id)
        async with self._admit[figure_id]:
            base = self.jobs.latest_done(figure_id)
            if base is None:
                raise ApiError(409, "not_ready", "The figure is still being processed.", True)
            prior = self.edits.list(figure_id, self.edits.version(figure_id))
            try:
                await self.runner.check_edits(base, [*prior, edit])
            except EditError as exc:
                raise ApiError(422, "edit_invalid", str(exc)) from exc
            except NotReadyError as exc:
                raise ApiError(409, "not_ready", str(exc), True) from exc
            if isinstance(edit, CheckEdit):
                edit = self._bind_check(figure_id, base, prior, edit)
            version = self.edits.append(figure_id, edit)
            job = self.runner.create_job(figure_id, base.options, version)
            self._start(job)
            return version, job

    def _bind_check(
        self, figure_id: str, base: JobRecord, prior: list[Edit], edit: CheckEdit
    ) -> CheckEdit:
        """The check with each named part's fingerprint, taken from the draft the teacher
        saw. Refused unless that draft is the current one, byte for byte."""
        if edit.fingerprints:
            raise ApiError(422, "invalid_request", "check.fingerprints: set by the server.")
        if edit.seen is None:
            raise ApiError(422, "invalid_request", "check.seen: Field required")
        current = self.edits.version(figure_id)
        if edit.seen.edit_version != current:
            raise ApiError(409, "view_stale", VIEW_STALE)
        out = self.runner.output_dir(base)
        if base.edit_version != current or out is None:
            raise ApiError(409, "not_ready", "The latest edits are still being applied.", True)
        now = SeenView(
            edit_version=current,
            regions_sha256=file_digest(out / REGIONS_FILE),
            report_sha256=file_digest(out / REPORT_FILE),
        )
        if edit.seen != now:
            raise ApiError(409, "view_stale", VIEW_STALE)
        regions = RegionsFile.from_json_obj(json.loads((out / REGIONS_FILE).read_text("utf-8")))
        fps = fingerprints(part_views(regions, annotations(prior).members))
        named = [edit.region, *edit.also]
        missing = [p for p in named if p not in fps]
        if missing:
            raise ApiError(422, "edit_invalid", f"There is no part {missing[0]} to check.")
        return edit.model_copy(update={"fingerprints": {p: fps[p] for p in named}})

    async def publish(self, figure_id: str) -> tuple[Publication, bool]:
        """A locked version of the output that has every edit so far, and whether it is
        new. Publishing the same output again returns the version it already has. Refused
        with each violation when that output breaks a tactile rule, and with each part
        whose check went stale."""
        self._known(figure_id)
        async with self._admit[figure_id]:
            job = self.jobs.latest_done(figure_id, self.edits.version(figure_id))
            out = None if job is None else self.runner.output_dir(job)
            if job is None or out is None:
                raise ApiError(409, "not_ready", "The latest edits are still being applied.", True)
            latest = self.publications.get(figure_id, None)
            if latest is not None and latest.job_id == job.id:
                return latest, False
            check_report(out, job.edit_version)
            records = approval_records(out, self.edits.list(figure_id, job.edit_version))
            check_touchable(out)
            pub = await asyncio.to_thread(self.publications.publish, job, out, records)
            return pub, True

    def published(self, figure_id: str, version: int | None) -> Publication:
        pub = self.publications.get(figure_id, version)
        if pub is None:
            what = (
                "This figure has no published version."
                if version is None
                else (f"This figure has no published version {version}.")
            )
            raise ApiError(404, "not_published", what)
        return pub
