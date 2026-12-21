"""regions.json from a laid-out sheet: the file Explore runs from.

Parts S2 or S3 could not make touchable go in too, for the teacher: a spill mask as a
suggestion region with touchable false, and a part with no shape in needs_teacher. From S1's
plan: the line parts, the merge proposals, and the subject with its silhouette."""

from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.braille.place import BrailleLayout
from app.config import TactileRules
from app.geometry.layout import LayoutRegion
from app.geometry.neighbors import centroids, find_neighbors
from app.geometry.sheet import Sheet
from app.models.mask import region_source
from app.models.regions import (
    MIN_POLYGON_POINTS,
    FigureType,
    Flag,
    Line,
    MergeProposal,
    Page,
    PointMm,
    Region,
    RegionsFile,
    Subject,
    TeacherEntry,
)
from app.pipeline.approvals import check_state

MIN_MERGE = 2


class Suggestion(BaseModel):
    """A spill mask, outlined in page mm, for the teacher."""

    model_config = ConfigDict(frozen=True)

    label: str
    polygons_mm: list[list[tuple[float, float]]]
    detail: str


class TeacherInfo(BaseModel):
    """What S2 and S3 left to the teacher, and S2's flags on touchable parts."""

    model_config = ConfigDict(frozen=True)

    flags: dict[str, list[Flag]] = {}  # by reconciled part id
    suggestions: list[Suggestion] = []
    needs_teacher: list[TeacherEntry] = []


class FigureInfo(BaseModel):
    model_config = ConfigDict(frozen=True)

    figure_id: str
    title: str
    figure_type: FigureType
    summary: str


def build_regions_file(  # noqa: PLR0913  the S5 inputs, each one passed by name
    sheet: Sheet,
    braille: BrailleLayout,
    info: FigureInfo,
    rules: TactileRules,
    descriptions: Mapping[str, str] | None = None,
    *,
    verified: AbstractSet[str] = frozenset(),
    teacher: TeacherInfo | None = None,
    checks: Mapping[str, str | None] | None = None,
    members: Mapping[str, Sequence[str]] | None = None,
) -> RegionsFile:
    """descriptions come from teacher edits, keyed by reconciled part id; every piece of a
    part shares them, and so do S2's flags in teacher. With checks (each part's latest check,
    from edits.annotations), a part is touchable only when its check's fingerprint matches the
    part in this file and every drawn child of it is touchable (app/pipeline/approvals.py):
    the file is built once with nothing touchable, its parts fingerprinted, then built again.
    Without checks, verified names the touchable parts directly (the synthetic sheet)."""
    if checks is not None:
        base = _assemble(sheet, braille, info, rules, descriptions or {}, frozenset(), teacher)
        verified = check_state(base, checks, members or {}).touchable
    return _assemble(sheet, braille, info, rules, descriptions or {}, verified, teacher)


def _assemble(
    sheet: Sheet,
    braille: BrailleLayout,
    info: FigureInfo,
    rules: TactileRules,
    descriptions: Mapping[str, str],
    verified: AbstractSet[str],
    teacher: TeacherInfo | None,
) -> RegionsFile:
    teacher = teacher or TeacherInfo()
    d = rules.render.coordinate_decimals
    width, height = rules.page.dimensions_mm[sheet.page]
    abbrev = {p.region_id: p.line.text for p in braille.placements if p.kind == "abbrev"}
    centers = centroids(sheet.regions, rules.layout.inside_point_tolerance_mm)
    neighbors = find_neighbors(sheet.regions, rules.layout.neighbor_max_gap_mm)
    # Touch requires the teacher's check: since Dec 17, 2026 only a check approves, bound to
    # the part's fingerprint (build_regions_file). S2's thin and under_point_symbol flags
    # inform and leave a part touchable; spill suggestions never are.
    checked = {r.id for r in sheet.regions if r.group_key in verified}
    regions: list[Region] = []
    for r in sheet.regions:
        pts = ring_mm(list(r.polygon.exterior.coords)[:-1], d)
        cx, cy = centers[r.id]
        flags = region_flags(r, teacher)
        optional = {
            "abbrev": abbrev.get(r.id),
            "texture": r.texture,
            "description": descriptions.get(r.group_key),
            "group": sheet.groups.get(r.group_key),
        }
        regions.append(
            Region(
                id=r.id,
                label=r.label,
                polygon_mm=pts,
                centroid_mm=(round(cx, d), round(cy, d)),
                parent=r.parent,
                neighbors=[n for n in neighbors[r.id] if n.id in checked],
                source=region_source(r.source),
                confidence=r.score,
                verified_by_teacher=r.id in checked,
                touchable=r.id in checked,
                # The schema allows these to be missing but not null.
                **{k: v for k, v in optional.items() if v is not None},
                **({"flags": flags} if flags else {}),
            )
        )
    plan = plan_fields(sheet, checked, d, drawn={r.id for r in regions})
    regions += suggestion_regions(teacher.suggestions, {r.id for r in regions}, d)
    return RegionsFile(
        schema_version=3,
        figure_id=info.figure_id,
        title=info.title,
        figure_type=info.figure_type,
        page=Page(size=sheet.page, width_mm=width, height_mm=height),
        summary=info.summary,
        textures=sheet.textures,
        regions=regions,
        needs_teacher=teacher.needs_teacher,
        **plan,
        # Like the region fields above: the schema allows grade_band missing, not null.
        **({} if sheet.grade_band is None else {"grade_band": sheet.grade_band}),
    )


def plan_fields(
    sheet: Sheet,
    touchable: AbstractSet[str],
    decimals: int,
    drawn: AbstractSet[str] | None = None,
) -> dict[str, Any]:
    """subject, lines and merge_proposals, each left out when there is none. A line names
    only touchable regions. A proposal names regions drawn on the sheet (drawn, by default
    the touchable ones), checked or not: merging is how a teacher checks them. A part id is
    its main region's id."""
    drawn = touchable if drawn is None else drawn
    out: dict[str, Any] = {}
    if sheet.silhouette is not None:
        ring = ring_mm(list(sheet.silhouette.exterior.coords)[:-1], decimals)
        if len(ring) >= MIN_POLYGON_POINTS:
            out["subject"] = Subject(label=sheet.subject, polygon_mm=ring)
    lines = []
    for x in sheet.lines:
        separates = x.separates if x.separates and set(x.separates) <= touchable else None
        parent = x.parent if x.parent in touchable and separates is None else None
        lines.append(
            Line(
                id=x.id,
                label=x.label,
                **({"separates": list(separates)} if separates else {}),
                **({"between": list(x.between)} if x.between else {}),
                **({"parent": parent} if parent else {}),
            )
        )
    if lines:
        out["lines"] = lines
    merges = [
        MergeProposal(name=m.name, region_ids=[p for p in m.part_ids if p in drawn], why=m.why)
        for m in sheet.merges
        if sum(p in drawn for p in m.part_ids) >= MIN_MERGE
    ]
    if merges:
        out["merge_proposals"] = merges
    return out


def ring_mm(coords: Sequence[Sequence[float]], decimals: int) -> list[PointMm]:
    """A polygon ring rounded for regions.json, with repeated points left out."""
    pts: list[PointMm] = []
    for x, y in coords:
        pt = (round(x, decimals), round(y, decimals))
        if not pts or pts[-1] != pt:
            pts.append(pt)
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    return pts


def region_flags(r: LayoutRegion, teacher: TeacherInfo) -> list[Flag]:
    flags = list(teacher.flags.get(r.group_key, []))
    if r.kind == "point":
        flags.append(
            Flag(
                reason="under_point_symbol",
                detail="smaller than a point symbol, so the sheet shows it as one",
            )
        )
    return flags


def suggestion_regions(
    suggestions: list[Suggestion], taken: AbstractSet[str], decimals: int
) -> list[Region]:
    """One untouchable region per piece of each suggestion, ids s1, s2 and on."""
    out: list[Region] = []
    n = 0
    for sug in suggestions:
        for poly in sug.polygons_mm:
            pts = ring_mm(poly, decimals)
            if len(pts) < 3:  # noqa: PLR2004 - a polygon needs three points
                continue
            n += 1
            while f"s{n}" in taken:
                n += 1
            out.append(
                Region(
                    id=f"s{n}",
                    label=sug.label,
                    polygon_mm=pts,
                    parent=None,
                    source="sam",
                    verified_by_teacher=False,
                    touchable=False,
                    flags=[Flag(reason="spill", detail=sug.detail)],
                )
            )
    return out
