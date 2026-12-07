"""Phase 1 (PLAN.md Step 1): load the passed postings and join them to JS2 raw data by id.

Read only: this module makes no network requests and writes no files.

Run problems stop the load with an InputError (PLAN.md Section 4):
  missing_input       a required file does not exist or cannot be read
  unsupported_format  a file is not JSON, or does not have the expected shape
  duplicate_id        an id appears twice in one company's list, so the join is ambiguous

Problems with a single posting exclude only that posting (PLAN.md Section 1a):
  url_missing         id not in the raw file, or the raw record has no https URL
  title_mismatch      id found, but the raw title differs from the filter title
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlparse

# Inputs are read from the bundled copies in inputs/ (built by js4/bundle_inputs.py from the
# JS2/JS3 originals, which are listed with their sha256 in inputs/MANIFEST.json). The project
# therefore runs from a clean extraction without the sibling eng_job_3 / "eng_job 2" folders.
REPO = Path(__file__).resolve().parents[1]
INPUTS = REPO / "inputs"
FILTER_RESULTS = INPUTS / "js3" / "filter_results_passed.json"
RAW_DIR = INPUTS / "js2_raw"

# company -> (ats, raw file). Explicit, so the demo files in RAW_DIR are never picked up.
SOURCES: dict[str, tuple[str, Path]] = {
    "databricks": ("greenhouse", RAW_DIR / "20261106T191045895303Z-greenhouse-databricks.json"),
    "stripe": ("greenhouse", RAW_DIR / "20261106T191046089299Z-greenhouse-stripe.json"),
    "spotify": ("lever", RAW_DIR / "20261106T191046946413Z-lever-spotify.json"),
}

URL_FIELD = {"greenhouse": "absolute_url", "lever": "hostedUrl"}
TITLE_FIELD = {"greenhouse": "title", "lever": "text"}


class InputError(Exception):
    def __init__(self, code: str, detail: str):
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}")


@dataclass(frozen=True)
class Posting:
    company: str
    ats: str
    id: str
    title: str
    url: str


@dataclass(frozen=True)
class Excluded:
    company: str
    id: str
    title: str
    reason: str
    detail: str


@dataclass
class LoadResult:
    postings: list[Posting] = field(default_factory=list)
    excluded: list[Excluded] = field(default_factory=list)


def _read_json(path: Path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise InputError("missing_input", f"{path} does not exist")
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError("missing_input", f"{path} is unreadable: {exc}")
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise InputError("unsupported_format", f"{path} is not valid JSON: {exc}")


def _id_key(value, where: str) -> str:
    # bool is a subclass of int, so reject it explicitly.
    if isinstance(value, bool) or not isinstance(value, (int, str)) or value == "":
        raise InputError("unsupported_format", f"{where}: id must be a non-empty int or string, got {value!r}")
    return str(value)


def load_filter_results(path: Path) -> dict[str, list[dict]]:
    """Return company -> passed records, in file order."""
    data = _read_json(path)
    if not isinstance(data, dict):
        raise InputError("unsupported_format", f"{path}: expected an object of company -> list")
    passed: dict[str, list[dict]] = {}
    for company, rows in data.items():
        if not isinstance(rows, list):
            raise InputError("unsupported_format", f"{path}: {company} is not a list")
        seen: set[str] = set()
        keep = []
        for i, row in enumerate(rows):
            where = f"{path}: {company}[{i}]"
            if not isinstance(row, dict):
                raise InputError("unsupported_format", f"{where} is not an object")
            if "id" not in row or "title" not in row or "passed" not in row:
                raise InputError("unsupported_format", f"{where} lacks id, title or passed")
            key = _id_key(row["id"], where)
            if not isinstance(row["passed"], bool):
                raise InputError("unsupported_format", f"{where}: passed must be true or false")
            if not isinstance(row["title"], str):
                raise InputError("unsupported_format", f"{where}: title must be a string")
            if key in seen:
                raise InputError("duplicate_id", f"{path}: {company} id {key} appears more than once")
            seen.add(key)
            if row["passed"]:
                keep.append({"id": key, "title": row["title"]})
        passed[company] = keep
    return passed


def load_raw(path: Path, ats: str) -> dict[str, dict]:
    """Return id -> raw job record for one JS2 raw file."""
    if ats not in URL_FIELD:
        raise InputError("unsupported_format", f"unknown ATS {ats!r}")
    data = _read_json(path)
    if ats == "greenhouse":
        if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
            raise InputError("unsupported_format", f"{path}: Greenhouse file must be an object with a jobs list")
        jobs = data["jobs"]
    else:
        if not isinstance(data, list):
            raise InputError("unsupported_format", f"{path}: Lever file must be a list")
        jobs = data
    by_id: dict[str, dict] = {}
    for i, job in enumerate(jobs):
        where = f"{path}: job[{i}]"
        if not isinstance(job, dict) or "id" not in job:
            raise InputError("unsupported_format", f"{where} is not an object with an id")
        key = _id_key(job["id"], where)
        if key in by_id:
            raise InputError("duplicate_id", f"{path}: id {key} appears more than once")
        by_id[key] = job
    return by_id


def _https_url(value) -> str | None:
    if not isinstance(value, str):
        return None
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        return None
    return value


def load(filter_path: Path = FILTER_RESULTS,
         sources: dict[str, tuple[str, Path]] = SOURCES) -> LoadResult:
    passed = load_filter_results(filter_path)
    unknown = sorted(set(passed) - set(sources))
    if unknown:
        raise InputError("unsupported_format", f"no raw source configured for {', '.join(unknown)}")

    result = LoadResult()
    for company, rows in passed.items():
        ats, raw_path = sources[company]
        raw = load_raw(raw_path, ats)
        for row in rows:
            job = raw.get(row["id"])
            if job is None:
                result.excluded.append(Excluded(company, row["id"], row["title"], "url_missing",
                                                f"id not found in {Path(raw_path).name}"))
                continue
            raw_title = job.get(TITLE_FIELD[ats])
            if raw_title != row["title"]:
                result.excluded.append(Excluded(company, row["id"], row["title"], "title_mismatch",
                                                f"raw {TITLE_FIELD[ats]} is {raw_title!r}"))
                continue
            url = _https_url(job.get(URL_FIELD[ats]))
            if url is None:
                result.excluded.append(Excluded(company, row["id"], row["title"], "url_missing",
                                                f"{URL_FIELD[ats]} is missing or not an https URL: "
                                                f"{job.get(URL_FIELD[ats])!r}"))
                continue
            result.postings.append(Posting(company, ats, row["id"], row["title"], url))
    return result


def main() -> int:
    try:
        result = load()
    except InputError as exc:
        print(json.dumps({"status": "stopped", "code": exc.code, "detail": exc.detail}, indent=2))
        return 1
    counts: dict[str, int] = {}
    for p in result.postings:
        counts[p.company] = counts.get(p.company, 0) + 1
    print(json.dumps({
        "status": "ok",
        "loaded": len(result.postings),
        "loaded_by_company": counts,
        "excluded": [asdict(e) for e in result.excluded],
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
